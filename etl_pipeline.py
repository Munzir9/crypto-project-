"""
etl_pipeline.py - ETL orchestrator for Crypto Analytics Platform.
Runs extract → transform → load in sequence, then repeats every 5 minutes via APScheduler.
"""

import logging
import sys
from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler

from database import setup_database, get_connection
from extract import extract_coins
from transform import transform_coins
from load import load_records

# Configure logging with timestamps and levels
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stdout,
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# Run interval in minutes
ETL_INTERVAL_MINUTES = 5


def run_etl() -> bool:
    """
    Execute one full ETL cycle: extract from API → transform → load to DB.
    Handles exceptions so the pipeline does not crash; logs success/failure.
    
    Returns:
        True if the run completed successfully, False otherwise.
    """
    start_time = datetime.now()
    logger.info("ETL run started at %s", start_time.isoformat())

    try:
        raw = extract_coins()
        if not raw:
            logger.warning("ETL: No data extracted (API may be down or rate limited).")
            return False

        transformed = transform_coins(raw)
        if not transformed:
            logger.warning("ETL: No records after transform.")
            return False

        inserted = load_records(transformed)
        end_time = datetime.now()
        logger.info(
            "ETL run completed successfully at %s. Inserted %d records. Duration: %s",
            end_time.isoformat(), inserted, end_time - start_time,
        )
        return True
    except Exception as e:
        logger.exception("ETL run failed: %s", e)
        logger.info("Pipeline will retry at next scheduled interval.")
        return False


def get_last_etl_time() -> datetime | None:
    """Return the most recent extracted_at timestamp from the database, or None."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT MAX(extracted_at) FROM crypto_market;"
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
        return row[0] if row and row[0] else None
    except Exception as e:
        logger.debug("Could not fetch last ETL time: %s", e)
        return None


if __name__ == "__main__":
    logger.info("Starting Crypto ETL Pipeline (interval: every %d minutes).", ETL_INTERVAL_MINUTES)

    try:
        setup_database()
    except Exception as e:
        logger.error("Database setup failed. Ensure PostgreSQL is running and crypto_db exists: %s", e)
        sys.exit(1)

    # Run once immediately on startup
    run_etl()

    # Schedule every 5 minutes
    scheduler = BlockingScheduler()
    scheduler.add_job(run_etl, "interval", minutes=ETL_INTERVAL_MINUTES, id="crypto_etl")
    logger.info("Scheduler started. Next run in %d minutes.", ETL_INTERVAL_MINUTES)

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("ETL pipeline stopped by user.")

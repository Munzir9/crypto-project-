"""
database.py - PostgreSQL connection and schema setup for Crypto Analytics Platform.
Handles database connection, table creation, and indexes.
"""

import logging
import psycopg2
from psycopg2 import OperationalError, Error

# Configure logging for this module
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Database configuration (as per project requirements)
DB_CONFIG = {
    "host": "localhost",
    "database": "crypto_db",
    "user": "postgres",
    "password": "postgres123",
    "port": 5432,
}


def get_connection():
    """
    Create and return a connection to the PostgreSQL database.
    Handles connection errors and logs appropriately.
    
    Returns:
        psycopg2.connection: Database connection object, or None on failure.
    """
    try:
        conn = psycopg2.connect(
            host=DB_CONFIG["host"],
            database=DB_CONFIG["database"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            port=DB_CONFIG["port"],
            connect_timeout=10,
        )
        logger.info("Database connection established successfully.")
        return conn
    except OperationalError as e:
        logger.error("Failed to connect to database: %s", e)
        raise
    except Error as e:
        logger.error("Database error during connection: %s", e)
        raise


def setup_database():
    """
    Create the crypto_market table and indexes if they do not exist.
    Uses parameterized-safe DDL (no user input in DDL).
    """
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()

        # Create crypto_market table with all required columns
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS crypto_market (
            id SERIAL PRIMARY KEY,
            coin_id TEXT,
            symbol TEXT,
            name TEXT,
            current_price FLOAT,
            market_cap BIGINT,
            total_volume BIGINT,
            price_change_24h FLOAT,
            market_cap_rank INTEGER,
            volatility_score FLOAT,
            extracted_at TIMESTAMP
        );
        """
        cur.execute(create_table_sql)
        logger.info("Table crypto_market ensured (created if not exists).")

        # Create index on coin_id for fast lookups
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_crypto_market_coin_id ON crypto_market(coin_id);"
        )
        logger.info("Index on coin_id ensured.")

        # Create index on extracted_at for time-based queries
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_crypto_market_extracted_at ON crypto_market(extracted_at DESC);"
        )
        logger.info("Index on extracted_at ensured.")

        conn.commit()
        cur.close()
        logger.info("Database setup completed successfully.")
    except (OperationalError, Error) as e:
        if conn:
            conn.rollback()
        logger.error("Database setup failed: %s", e)
        raise
    finally:
        if conn:
            conn.close()
            logger.info("Database connection closed.")


if __name__ == "__main__":
    try:
        setup_database()
    except Exception as e:
        logger.exception("Setup failed: %s", e)
        raise

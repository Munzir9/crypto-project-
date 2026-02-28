"""
load.py - Load layer for Crypto Analytics Platform.
Inserts transformed records into PostgreSQL using parameterized batch insert.
"""

import logging
from typing import List, Dict, Any

import psycopg2
from psycopg2 import Error, IntegrityError
from psycopg2.extras import execute_values

from database import get_connection

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Table and column order for insert
TABLE_NAME = "crypto_market"
INSERT_COLUMNS = [
    "coin_id", "symbol", "name", "current_price", "market_cap",
    "total_volume", "price_change_24h", "market_cap_rank",
    "volatility_score", "extracted_at",
]


def load_records(records: List[Dict[str, Any]]) -> int:
    """
    Insert transformed records into PostgreSQL using batch parameterized insert.
    Handles duplicate/conflict errors gracefully; commits on success, rollback on error.
    
    Args:
        records: List of transformed coin dictionaries from transform layer.
    
    Returns:
        Number of records successfully inserted.
    """
    if not records:
        logger.info("Load: no records to insert.")
        return 0

    conn = None
    inserted = 0
    try:
        conn = get_connection()
        cur = conn.cursor()

        # Build list of tuples in column order for execute_values
        values = []
        for r in records:
            row = (
                r.get("coin_id"),
                r.get("symbol"),
                r.get("name"),
                r.get("current_price"),
                r.get("market_cap"),
                r.get("total_volume"),
                r.get("price_change_24h"),
                r.get("market_cap_rank"),
                r.get("volatility_score"),
                r.get("extracted_at"),
            )
            values.append(row)

        # Parameterized batch insert (no SQL injection)
        insert_sql = """
            INSERT INTO crypto_market (
                coin_id, symbol, name, current_price, market_cap,
                total_volume, price_change_24h, market_cap_rank,
                volatility_score, extracted_at
            ) VALUES %s
        """
        execute_values(cur, insert_sql, values, page_size=100)
        inserted = cur.rowcount
        conn.commit()
        logger.info("Load: %d records inserted successfully.", inserted)
    except IntegrityError as e:
        if conn:
            conn.rollback()
        logger.warning("Load: constraint/duplicate error (some rows may be skipped): %s", e)
        # Optional: fallback to row-by-row insert with ON CONFLICT DO NOTHING if needed
        inserted = _load_one_by_one(records)
    except Error as e:
        if conn:
            conn.rollback()
        logger.error("Load failed: %s", e)
        raise
    finally:
        if conn:
            cur = conn.cursor()
            cur.close()
            conn.close()

    return inserted


def _load_one_by_one(records: List[Dict[str, Any]]) -> int:
    """
    Fallback: insert records one by one, ignoring duplicate/conflict errors.
    Used when batch insert hits IntegrityError.
    """
    conn = None
    inserted = 0
    try:
        conn = get_connection()
        cur = conn.cursor()
        insert_sql = """
            INSERT INTO crypto_market (
                coin_id, symbol, name, current_price, market_cap,
                total_volume, price_change_24h, market_cap_rank,
                volatility_score, extracted_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        for r in records:
            try:
                cur.execute(insert_sql, (
                    r.get("coin_id"), r.get("symbol"), r.get("name"),
                    r.get("current_price"), r.get("market_cap"),
                    r.get("total_volume"), r.get("price_change_24h"),
                    r.get("market_cap_rank"), r.get("volatility_score"),
                    r.get("extracted_at"),
                ))
                inserted += cur.rowcount
            except IntegrityError:
                pass
        conn.commit()
        logger.info("Load (fallback): %d records inserted.", inserted)
    except Error as e:
        if conn:
            conn.rollback()
        logger.error("Load fallback failed: %s", e)
    finally:
        if conn:
            cur.close()
            conn.close()
    return inserted

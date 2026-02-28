"""
analysis.py - Data analysis module for Crypto Analytics Platform.
Fetches latest data from PostgreSQL and provides aggregations and rankings.
"""

import logging
from typing import Optional

import pandas as pd

from database import get_connection

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# SQL to get latest record per coin (DISTINCT ON coin_id ORDER BY extracted_at DESC)
LATEST_DATA_SQL = """
SELECT *
FROM (
    SELECT DISTINCT ON (coin_id)
        id, coin_id, symbol, name, current_price, market_cap, total_volume,
        price_change_24h, market_cap_rank, volatility_score, extracted_at
    FROM crypto_market
    ORDER BY coin_id, extracted_at DESC
) sub
ORDER BY market_cap_rank NULLS LAST;
"""


def get_latest_data() -> pd.DataFrame:
    """
    Fetch latest price data from the database (one row per coin_id, most recent extracted_at).
    Uses DISTINCT ON (coin_id) ORDER BY extracted_at DESC.
    
    Returns:
        DataFrame with columns from crypto_market; empty DataFrame if no data or on error.
    """
    try:
        conn = get_connection()
        df = pd.read_sql(LATEST_DATA_SQL, conn)
        conn.close()
        if df.empty:
            logger.info("get_latest_data: no data in database.")
        else:
            logger.info("get_latest_data: fetched %d rows.", len(df))
        return df
    except Exception as e:
        logger.error("get_latest_data failed: %s", e)
        return pd.DataFrame()


def top_gainers(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """
    Top n coins by 24h price change (gainers).
    Handles empty DataFrame and missing price_change_24h.
    
    Returns:
        DataFrame with top n rows, or empty DataFrame.
    """
    if df is None or df.empty:
        return pd.DataFrame()
    col = "price_change_24h"
    if col not in df.columns:
        return pd.DataFrame()
    return df.nlargest(n, col)[["name", "symbol", "price_change_24h", "current_price"]].copy()


def top_by_market_cap(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """
    Top n coins by market cap.
    Handles empty DataFrame and missing market_cap.
    """
    if df is None or df.empty:
        return pd.DataFrame()
    if "market_cap" not in df.columns:
        return pd.DataFrame()
    return df.nlargest(n, "market_cap")[["name", "symbol", "market_cap", "current_price"]].copy()


def avg_market_cap(df: pd.DataFrame) -> float:
    """
    Average market cap across all coins.
    Returns 0.0 if DataFrame is empty or market_cap is missing.
    """
    if df is None or df.empty or "market_cap" not in df.columns:
        return 0.0
    return float(df["market_cap"].mean())


def total_market_value(df: pd.DataFrame) -> float:
    """
    Sum of all market caps (total crypto market value).
    Returns 0.0 if DataFrame is empty or market_cap is missing.
    """
    if df is None or df.empty or "market_cap" not in df.columns:
        return 0.0
    return float(df["market_cap"].sum())


def volatility_ranking(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """
    Top n coins by volatility_score.
    Handles empty DataFrame and missing volatility_score.
    """
    if df is None or df.empty:
        return pd.DataFrame()
    if "volatility_score" not in df.columns:
        return pd.DataFrame()
    return df.nlargest(n, "volatility_score")[
        ["name", "symbol", "volatility_score", "price_change_24h"]
    ].copy()


def get_last_etl_time() -> Optional[pd.Timestamp]:
    """
    Return the most recent extracted_at timestamp from the database (last ETL run time).
    Returns None if no data or on error.
    """
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT MAX(extracted_at) AS last_run FROM crypto_market;", conn)
        conn.close()
        if df.empty or df["last_run"].iloc[0] is None:
            return None
        return pd.Timestamp(df["last_run"].iloc[0])
    except Exception as e:
        logger.debug("get_last_etl_time failed: %s", e)
        return None

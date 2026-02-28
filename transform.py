"""
transform.py - Transform layer for Crypto Analytics Platform.
Cleans raw API data, converts types, and adds volatility_score and extracted_at.
"""

import logging
from datetime import datetime
from typing import List, Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def _safe_float(value: Any) -> float | None:
    """Convert value to float; return None if invalid."""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe_int(value: Any) -> int | None:
    """Convert value to int; return None if invalid."""
    if value is None:
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def transform_coins(raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Clean and transform raw coin data from the API.
    - Drops records where current_price or market_cap is null/None.
    - Converts numeric fields to correct Python types.
    - Adds volatility_score = abs(price_change_24h) * total_volume.
    - Adds extracted_at timestamp to each record.
    
    Args:
        raw_data: List of coin dictionaries from extract layer.
    
    Returns:
        Cleaned list of dictionaries ready for load layer.
    """
    if not raw_data:
        logger.info("Transform: no input records.")
        return []

    extracted_at = datetime.now()
    cleaned = []
    skipped = 0

    for record in raw_data:
        if not isinstance(record, dict):
            skipped += 1
            continue

        # Map API field names (CoinGecko uses snake_case)
        current_price = _safe_float(record.get("current_price"))
        market_cap = _safe_int(record.get("market_cap"))

        # Remove records where current_price or market_cap is null/None
        if current_price is None or market_cap is None:
            skipped += 1
            continue

        total_volume = _safe_int(record.get("total_volume")) or 0
        price_change_24h = _safe_float(record.get("price_change_percentage_24h"))
        if price_change_24h is None:
            price_change_24h = 0.0
        market_cap_rank = _safe_int(record.get("market_cap_rank"))

        # Feature: volatility_score = abs(price_change_24h) * total_volume
        volatility_score = abs(price_change_24h) * total_volume

        cleaned.append({
            "coin_id": str(record.get("id", "")),
            "symbol": str(record.get("symbol", "")),
            "name": str(record.get("name", "")),
            "current_price": current_price,
            "market_cap": market_cap,
            "total_volume": total_volume,
            "price_change_24h": price_change_24h,
            "market_cap_rank": market_cap_rank,
            "volatility_score": volatility_score,
            "extracted_at": extracted_at,
        })
    logger.info(
        "Transform: %d records cleaned, %d skipped. Total output: %d.",
        len(cleaned), skipped, len(cleaned)
    )
    return cleaned

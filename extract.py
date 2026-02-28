"""
extract.py - Extract layer for Crypto Analytics Platform.
Fetches live crypto market data from CoinGecko public API.
"""

import json
import logging
import os
from typing import List, Any, Optional

import requests
from requests.exceptions import Timeout, RequestException, ConnectionError as ReqConnectionError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# CoinGecko API endpoint and parameters (no API key required)
COINGECKO_URL = "https://api.coingecko.com/api/v3/coins/markets"
DEFAULT_PARAMS = {
    "vs_currency": "usd",
    "order": "market_cap_desc",
    "per_page": 20,
    "page": 1,
    "sparkline": "false",
}
REQUEST_TIMEOUT = 15
RAW_DATA_FILENAME = "raw_data.json"


def extract_coins(
    url: str = COINGECKO_URL,
    params: Optional[dict] = None,
    timeout: int = REQUEST_TIMEOUT,
    save_raw: bool = True,
) -> List[dict]:
    """
    Fetch top crypto coins from CoinGecko API.
    Validates response, optionally saves raw JSON locally, and returns list of coin dicts.
    
    Args:
        url: API endpoint URL.
        params: Query parameters (default: vs_currency=usd, per_page=20, etc.).
        timeout: Request timeout in seconds.
        save_raw: If True, save raw response to raw_data.json.
    
    Returns:
        List of coin dictionaries from the API.
    
    Raises:
        RequestException: On timeout, connection error, or invalid response.
    """
    if params is None:
        params = DEFAULT_PARAMS.copy()

    try:
        logger.info("Extracting data from CoinGecko API: %s", url)
        response = requests.get(
            url,
            params=params,
            timeout=timeout,
            headers={"Accept": "application/json"},
        )
    except Timeout:
        logger.error("Request to CoinGecko API timed out after %s seconds.", timeout)
        raise
    except ReqConnectionError as e:
        logger.error("Connection error while calling CoinGecko API: %s", e)
        raise
    except RequestException as e:
        logger.error("Request failed: %s", e)
        raise

    # Validate response status
    if response.status_code == 429:
        logger.warning("Rate limit hit (429). Consider retrying later.")
        return []
    if response.status_code != 200:
        logger.error("API returned status %s: %s", response.status_code, response.text[:200])
        return []

    try:
        data = response.json()
    except json.JSONDecodeError as e:
        logger.error("Invalid JSON in API response: %s", e)
        return []

    if not isinstance(data, list):
        logger.error("API response is not a list: %s", type(data))
        return []

    # Save raw response for logging/debugging
    if save_raw:
        try:
            with open(RAW_DATA_FILENAME, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            logger.info("Raw response saved to %s (%d records).", RAW_DATA_FILENAME, len(data))
        except OSError as e:
            logger.warning("Could not save raw_data.json: %s", e)

    logger.info("Extract completed: %d coins fetched.", len(data))
    return data

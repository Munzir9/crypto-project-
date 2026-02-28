# Real-Time Crypto Analytics Platform

A hackathon project that fetches live cryptocurrency data from CoinGecko, runs an ETL pipeline into PostgreSQL, and displays a live Streamlit dashboard.

## Prerequisites

- Python 3.10+
- PostgreSQL installed and running
- A database named `crypto_db` (create it before running)

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Create PostgreSQL database

In PostgreSQL (psql or pgAdmin), create the database:

```sql
CREATE DATABASE crypto_db;
```

Ensure PostgreSQL is running with credentials:

- **Host:** localhost  
- **Port:** 5432  
- **User:** postgres  
- **Password:** postgres123  
- **Database:** crypto_db  

Change these in `database.py` if your setup differs.

### 3. Run the ETL pipeline

Start the pipeline (creates tables, runs ETL once, then every 5 minutes):

```bash
python etl_pipeline.py
```

Leave this running in one terminal.

### 4. Run the dashboard

In a **second** terminal:

```bash
streamlit run dashboard.py
```

Open the URL shown (usually http://localhost:8501). The dashboard auto-refreshes every 60 seconds.

## Project structure

| File            | Purpose                                      |
|-----------------|----------------------------------------------|
| `database.py`   | PostgreSQL connection and table setup        |
| `extract.py`    | Fetch data from CoinGecko API                |
| `transform.py`  | Clean data and add volatility_score          |
| `load.py`       | Batch insert into PostgreSQL                 |
| `etl_pipeline.py` | Orchestrates ETL and runs every 5 minutes  |
| `analysis.py`   | Queries and aggregations for the dashboard   |
| `dashboard.py`  | Streamlit UI with KPIs and charts            |

## Notes

- No API key is required for CoinGecko (public API).
- If the API is down, the pipeline logs a warning and retries at the next 5-minute interval.
- If the database is empty, the dashboard shows a friendly message; run the ETL first.

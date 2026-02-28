"""
dashboard.py - Real-Time Crypto Analytics Platform dashboard.
Streamlit app with KPIs, Plotly charts, data table, and auto-refresh every 60 seconds.
"""

import logging
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analysis import (
    get_latest_data,
    top_gainers,
    top_by_market_cap,
    avg_market_cap,
    total_market_value,
    volatility_ranking,
    get_last_etl_time,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Page config: title, layout wide, page icon
st.set_page_config(
    page_title="Real-Time Crypto Analytics Platform",
    page_icon="₿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Auto-refresh every 60 seconds via meta refresh
st.markdown(
    '<meta http-equiv="refresh" content="60">',
    unsafe_allow_html=True,
)


def format_trillions(value: float) -> str:
    """Format number as $X.XXt (trillions)."""
    if value <= 0 or value != value:
        return "$0.00t"
    t = value / 1e12
    return f"${t:.2f}t"


def format_price(value: float) -> str:
    """Format as $ with commas."""
    if value != value:
        return "$0"
    if value >= 1:
        return f"${value:,.2f}"
    return f"${value:.6f}"


def safe_delta(pct: float) -> str:
    """Format 24h change as delta string."""
    if pct != pct:
        return "0%"
    return f"{pct:+.2f}%"


@st.cache_data(ttl=55)
def cached_latest_data():
    """Cache latest data for ~55s so refresh aligns with 60s meta refresh."""
    return get_latest_data()


@st.cache_data(ttl=55)
def cached_last_etl():
    return get_last_etl_time()


def main():
    st.title("₿ Real-Time Crypto Analytics Platform")
    last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.caption(f"Last updated (this page): {last_updated} — Auto-refresh every 60 seconds")

    # Fetch data (graceful when DB empty)
    try:
        df = cached_latest_data()
    except Exception as e:
        logger.exception("Dashboard failed to load data: %s", e)
        df = pd.DataFrame()

    if df is None or df.empty:
        st.info("No data yet. Start the ETL pipeline: run `python etl_pipeline.py`, then refresh.")
        return

    # Sidebar
    with st.sidebar:
        st.subheader("Pipeline Status")
        st.success("Running ✅")
        st.metric("Coins tracked", len(df))
        last_etl = cached_last_etl()
        if last_etl is not None:
            st.caption(f"Last ETL run: {last_etl.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            st.caption("Last ETL run: —")

    # KPI cards (4 columns)
    total_cap = total_market_value(df)
    gainers = top_gainers(df, 1)
    vol_rank = volatility_ranking(df, 1)
    avg_price = avg_market_cap(df)  # requirement said "Average Price" - using avg of current_price
    if "current_price" in df.columns:
        avg_price_display = df["current_price"].mean()
    else:
        avg_price_display = 0.0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Total Market Cap", format_trillions(total_cap))
    with k2:
        if not gainers.empty:
            name = gainers["name"].iloc[0]
            chg = gainers["price_change_24h"].iloc[0]
            st.metric("Top Gainer", name, delta=safe_delta(chg))
        else:
            st.metric("Top Gainer", "—", delta="—")
    with k3:
        if not vol_rank.empty:
            st.metric("Most Volatile Coin", vol_rank["name"].iloc[0])
        else:
            st.metric("Most Volatile Coin", "—")
    with k4:
        st.metric("Average Price", format_price(avg_price_display))

    # Charts (2x2 grid)
    st.subheader("Charts")
    c1, c2 = st.columns(2)

    with c1:
        # Chart 1: Top 10 by Market Cap (horizontal bar)
        top10_cap = top_by_market_cap(df, 10)
        if not top10_cap.empty:
            fig_cap = px.bar(
                top10_cap, x="market_cap", y="name", orientation="h",
                title="Top 10 by Market Cap",
                labels={"market_cap": "Market Cap (USD)", "name": "Coin"},
            )
            fig_cap.update_layout(height=400, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_cap, use_container_width=True)
        else:
            st.write("No data for Market Cap chart.")

    with c2:
        # Chart 2: Price Change 24h (green/red)
        if "price_change_24h" in df.columns and "name" in df.columns:
            df_chg = df.copy()
            df_chg["color"] = df_chg["price_change_24h"].apply(
                lambda x: "green" if x >= 0 else "red"
            )
            fig_chg = go.Figure(
                data=[
                    go.Bar(
                        x=df_chg["name"],
                        y=df_chg["price_change_24h"],
                        marker_color=df_chg["color"],
                        name="24h %",
                    )
                ],
            )
            fig_chg.update_layout(
                title="Price Change 24h (%)", height=400,
                margin=dict(l=20, r=20, t=40, b=20),
            )
            st.plotly_chart(fig_chg, use_container_width=True)
        else:
            st.write("No data for Price Change chart.")

    c3, c4 = st.columns(2)
    with c3:
        # Chart 3: Top 10 by Trading Volume
        if "total_volume" in df.columns:
            top10_vol = df.nlargest(10, "total_volume")[["name", "total_volume"]]
            if not top10_vol.empty:
                fig_vol = px.bar(
                    top10_vol, x="name", y="total_volume",
                    title="Top 10 by Trading Volume",
                    labels={"total_volume": "Volume (USD)", "name": "Coin"},
                )
                fig_vol.update_layout(height=400, margin=dict(l=20, r=20, t=40, b=20))
                st.plotly_chart(fig_vol, use_container_width=True)
            else:
                st.write("No data for Volume chart.")
        else:
            st.write("No data for Volume chart.")

    with c4:
        # Chart 4: Top 10 by Volatility Score
        top10_volatility = volatility_ranking(df, 10)
        if not top10_volatility.empty:
            fig_volatility = px.bar(
                top10_volatility, x="name", y="volatility_score",
                title="Top 10 by Volatility Score",
                labels={"volatility_score": "Volatility Score", "name": "Coin"},
            )
            fig_volatility.update_layout(height=400, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_volatility, use_container_width=True)
        else:
            st.write("No data for Volatility chart.")

    # Data table
    st.subheader("Market Data")
    display_cols = ["name", "symbol", "current_price", "market_cap", "price_change_24h", "total_volume"]
    existing = [c for c in display_cols if c in df.columns]
    if existing:
        st.dataframe(df[existing], use_container_width=True)
    else:
        st.dataframe(df, use_container_width=True)


if __name__ == "__main__":
    main()

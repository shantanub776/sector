import time
import pandas as pd
import streamlit as st
import plotly.express as px
import yfinance as yf
from nsepython import nsefetch

# --------------------------------------------------
# STREAMLIT PAGE CONFIG
# --------------------------------------------------
st.set_page_config(page_title="NSE Sector Heatmap", layout="wide")
st.title("🇮🇳 Live NSE Sector Heatmap – Top 100 Gainers")

st.markdown(
    """
    <style>
    [data-testid="stPlotlyChart"] {
        height: 75vh;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# --------------------------------------------------
# FETCH NSE TOP 100 GAINERS
# --------------------------------------------------
def get_nse_top_100_gainers():
    url = "https://www.nseindia.com/api/equity-stockIndices?index=NIFTY%20500"
    data = nsefetch(url)

    df = pd.DataFrame(data["data"])

    df["pChange"] = pd.to_numeric(df["pChange"], errors="coerce")
    df = df.dropna(subset=["pChange"])

    df = df.sort_values("pChange", ascending=False).head(100)
    df["YahooSymbol"] = df["symbol"] + ".NS"

    return df[["symbol", "YahooSymbol", "pChange"]]

# --------------------------------------------------
# FETCH SECTOR FROM YAHOO (CACHED)
# --------------------------------------------------
@st.cache_data(ttl=3600)
def get_sector(symbol):
    try:
        return yf.Ticker(symbol).info.get("sector", "Unknown")
    except:
        return "Unknown"

# --------------------------------------------------
# BUILD FINAL DATASET
# --------------------------------------------------
def build_dataset(top_df):
    rows = []

    for _, row in top_df.iterrows():
        sector = get_sector(row["YahooSymbol"])
        rows.append([
            row["symbol"],
            round(row["pChange"], 2),
            sector
        ])

    return pd.DataFrame(rows, columns=["Stock", "Change %", "Sector"])

# --------------------------------------------------
# MAIN LOOP (AUTO REFRESH)
# --------------------------------------------------
while True:
    try:
        top_df = get_nse_top_100_gainers()
        st.success(f"Fetched {len(top_df)} NSE gainers")

        final_df = build_dataset(top_df)

        if final_df.empty:
            st.warning("No data available. Retrying...")
        else:
            sector_df = (
                final_df.groupby("Sector")["Change %"]
                .mean()
                .reset_index()
                .sort_values("Change %", ascending=False)
            )

            # TREEMAP HEATMAP
            fig = px.treemap(
                sector_df,
                path=["Sector"],
                values="Change %",
                color="Change %",
                color_continuous_scale="RdYlGn"
            )

            fig.update_traces(
                texttemplate="<b>%{label}</b><br>%{value:.2f}%",
                textfont_size=18,
                marker=dict(line=dict(color="black", width=1))
            )

            fig.update_layout(
                margin=dict(t=40, l=10, r=10, b=10),
                coloraxis_showscale=True
            )

            st.plotly_chart(fig, use_container_width=True)

            st.subheader("📈 Top 100 NSE Gainers (Live)")
            st.dataframe(
                final_df.sort_values("Change %", ascending=False),
                use_container_width=True
            )

    except Exception as e:
        st.error(f"Error: {e}")

    time.sleep(60)
    st.rerun()

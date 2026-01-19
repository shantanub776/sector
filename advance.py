import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# -------------------------
# APP CONFIG
# -------------------------
st.set_page_config(page_title="NSE Sector Heatmap", layout="wide")
st.title("📊 NSE Top 100 Sectoral Heatmap")

TOP_N = 100  # <<< CHANGE HERE IF NEEDED

# -------------------------
# LOAD SECTOR MAPPING
# -------------------------
@st.cache_data
def load_sector_mapping():
    sheet_url = (
        "https://docs.google.com/spreadsheets/d/"
        "1-6bWxEV_cE-nwFlfkxf9Uv4HaNLr69ql0-gpXyLwovQ"
        "/export?format=csv"
    )
    df = pd.read_csv(sheet_url)
    df.columns = df.columns.str.strip()

    # Auto-detect Symbol column
    possible_symbol_cols = ["symbol", "stock", "ticker", "nse symbol"]
    symbol_col = next(
        (c for c in df.columns if c.lower() in possible_symbol_cols),
        None,
    )

    if symbol_col is None:
        raise ValueError(
            f"Symbol column not found. Available columns: {list(df.columns)}"
        )

    df = df.rename(columns={symbol_col: "Symbol"})

    # Auto-detect Sector column
    possible_sector_cols = ["sector", "industry"]
    sector_col = next(
        (c for c in df.columns if c.lower() in possible_sector_cols),
        None,
    )

    if sector_col is None:
        raise ValueError(
            f"Sector column not found. Available columns: {list(df.columns)}"
        )

    df = df.rename(columns={sector_col: "Sector"})

    return df[["Symbol", "Sector"]]


sector_df = load_sector_mapping()
st.success("✅ Sector mapping loaded")

# -------------------------
# CSV UPLOAD
# -------------------------
uploaded_file = st.file_uploader(
    "📁 Drag & Drop NSE CSV file",
    type=["csv"]
)

if uploaded_file:

    # -------------------------
    # LOAD NSE CSV
    # -------------------------
    nse_df = pd.read_csv(uploaded_file)

    st.subheader("📄 NSE Raw Data")
    st.dataframe(nse_df.head(), use_container_width=True)

    # -------------------------
    # EXTRACT SYMBOL & % CHANGE
    # -------------------------
    try:
        # Column A = Symbol, Column D = % Change
        nse_df = nse_df.iloc[:, [0, 3]]
        nse_df.columns = ["Symbol", "PctChange"]

        nse_df["PctChange"] = (
            nse_df["PctChange"]
            .astype(str)
            .str.replace("%", "", regex=False)
        )

        nse_df["PctChange"] = pd.to_numeric(
            nse_df["PctChange"], errors="coerce"
        )

        nse_df = nse_df.dropna()

    except Exception:
        st.error("❌ Error extracting Symbol / % Change from CSV")
        st.stop()

    # -------------------------
    # TOP 100 GAINERS
    # -------------------------
    topN = (
        nse_df.sort_values("PctChange", ascending=False)
        .head(TOP_N)
        .reset_index(drop=True)
    )

    st.subheader(f"🚀 Top {TOP_N} Gainers")
    st.dataframe(topN, use_container_width=True)

    # -------------------------
    # MAP TO SECTOR
    # -------------------------
    merged = topN.merge(sector_df, on="Symbol", how="left")

    missing = merged["Sector"].isna().sum()
    if missing:
        st.warning(f"⚠️ {missing} stocks not found in sector mapping")

    merged = merged.dropna(subset=["Sector"])

    st.subheader("🏭 Sector Mapped Stocks")
    st.dataframe(merged, use_container_width=True)

    # -------------------------
    # SECTOR AGGREGATION
    # -------------------------
    sector_perf = (
        merged.groupby("Sector")
        .agg(
            StockCount=("Symbol", "count"),
            AvgGainPct=("PctChange", "mean"),
        )
        .sort_values("AvgGainPct", ascending=False)
    )

    st.subheader("📈 Sector Performance")
    st.dataframe(sector_perf, use_container_width=True)

    # -------------------------
    # HEATMAP
    # -------------------------
    st.subheader("🔥 Sectoral Heatmap")

    fig, ax = plt.subplots(figsize=(10, 6))
    sns.heatmap(
        sector_perf[["AvgGainPct"]],
        annot=True,
        fmt=".2f",
        cmap="RdYlGn",
        linewidths=0.6,
        cbar_kws={"label": "Average % Gain"},
        ax=ax,
    )

    ax.set_xlabel("")
    ax.set_ylabel("Sector")
    ax.set_title(f"NSE Top {TOP_N} Gainers – Sectoral Heatmap")

    st.pyplot(fig)

else:
    st.info("⬆️ Upload NSE CSV to begin")

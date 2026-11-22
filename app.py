from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

#NOTES
#REMOVE HEAVY RAIL AND TRACKLESS TROLLEY
#APC IS automatic passenger counter and
#Revenue is calculating the customer ridership based on fares
#Fix the line underneath

# PAGE CONFIGURATION
st.set_page_config(
    page_title="The Hidden Racial Demographics of Transit",
    page_icon="🚌",
    layout="wide",
)

# HEADER & PROJECT DESCRIPTION
st.title("The Hidden Racial Demographics of Transit")

st.markdown("""
PROJECT DESCRIPTION TO GO HERE
""")

st.divider()


# ---------------------------------------------------------
# DATA CLEANING & LOADING
# ---------------------------------------------------------
def clean_ridership_df(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """
    Cleans SEPTA Average_Daily_Ridership_By_Mode data and returns
    (cleaned_df, audit_summary).
    """
    df = raw_df.copy()
    initial_rows = len(df)

    df.columns = [str(c).strip() for c in df.columns]

    # Standardize year/month column names if needed
    rename_map = {}
    for c in df.columns:
        low = c.lower()
        if low in {"calendar_year", "year"} and "Calendar_Year" not in df.columns:
            rename_map[c] = "Calendar_Year"
        elif low in {"calendar_month", "month"} and "Calendar_Month" not in df.columns:
            rename_map[c] = "Calendar_Month"
    if rename_map:
        df = df.rename(columns=rename_map)

    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype(str).str.strip()
        df.loc[df[col].isin(["", "nan", "None", "null"]), col] = np.nan

    if "Mode" in df.columns:
        df["Mode"] = df["Mode"].str.replace(r"\s+", " ", regex=True).str.title()
        df["Mode"] = df["Mode"].replace({"Cct": "CCT"})

    for num_col in ["Calendar_Year", "Calendar_Month", "Average_Daily_Ridership", "ObjectId"]:
        if num_col in df.columns:
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    df = df.dropna(subset=["Calendar_Year", "Calendar_Month", "Mode", "Average_Daily_Ridership"])
    df["Calendar_Year"] = df["Calendar_Year"].astype(int)
    df["Calendar_Month"] = df["Calendar_Month"].astype(int)
    if "ObjectId" in df.columns:
        df["ObjectId"] = df["ObjectId"].astype("Int64")

    df = df[df["Average_Daily_Ridership"] >= 0]

    before_dedup = len(df)
    df = df.drop_duplicates(subset=["Calendar_Year", "Calendar_Month", "Mode"], keep="first")
    duplicates_removed = before_dedup - len(df)

    df = df.sort_values(["Calendar_Year", "Calendar_Month", "Mode"]).reset_index(drop=True)

    mixed_source_modes = []
    if "Source" in df.columns:
        src_counts = df.dropna(subset=["Source"]).groupby("Mode")["Source"].nunique()
        mixed_source_modes = src_counts[src_counts > 1].index.tolist()

    months_per_year = df.groupby("Calendar_Year")["Calendar_Month"].nunique().to_dict()

    audit = {
        "initial_rows": initial_rows,
        "cleaned_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "mixed_source_modes": mixed_source_modes,
        "months_per_year": months_per_year,
    }
    return df, audit


@st.cache_data
def load_ridership_data() -> tuple[pd.DataFrame, dict, str]:
    excel_path = Path("Average_Daily_Ridership_By_Mode.csv.xlsx")
    csv_path = Path("Average_Daily_Ridership_By_Mode.csv")

    if excel_path.exists():
        raw = pd.read_excel(excel_path, sheet_name="Average_Daily_Ridership_By_Mode")
        cleaned, audit = clean_ridership_df(raw)
        return cleaned, audit, f"Loaded & cleaned `{excel_path.name}` (2019–2026)"
    if csv_path.exists():
        raw = pd.read_csv(csv_path)
        cleaned, audit = clean_ridership_df(raw)
        return cleaned, audit, f"Loaded & cleaned `{csv_path.name}`"

    st.error("Could not find `Average_Daily_Ridership_By_Mode.csv.xlsx` in the app folder.")
    st.stop()


df, audit, data_status = load_ridership_data()

# ---------------------------------------------------------
# MAP & TIME SLIDER SECTION
# ---------------------------------------------------------
min_year = int(df["Calendar_Year"].min())  # 2019
max_year = int(df["Calendar_Year"].max())  # 2026

selected_year = st.session_state.get("selected_year", min_year)
st.subheader(f"Map of SEPTA Networks ({selected_year})")

# =========================================================
# ARCGIS MAP PLACEHOLDER
# =========================================================
# arcgis_url = f"https://www.arcgis.com/apps/Embed/index.html?webmap=YOUR_WEBMAP_ID&year={selected_year}"
# components.iframe(arcgis_url, height=450, scrolling=False)

st.markdown(
    """
    <div style="height: 320px; border: 2px dashed #888; border-radius: 8px; 
                display: flex; align-items: center; justify-content: center; 
                background-color: #f8f9fa; color: #555; text-align: center; padding: 20px;">
        <div>
            <h4>Map will go here</h4>
            <p>Embed ArcGIS iframe here.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.write("")

# Time Scale Slider underneath map placeholder (2019 - 2026)
selected_year = st.slider(
    "Select Year",
    min_value=min_year,
    max_value=max_year,
    value=min_year,
    step=1,
    key="selected_year",
)

st.divider()

# ---------------------------------------------------------
# GRAPHS SECTION: AVERAGE DAILY RIDERSHIP ACROSS MODES
# ---------------------------------------------------------
st.header("graphs will go here")
st.caption(data_status)

months_in_selected = audit["months_per_year"].get(selected_year, 12)
if months_in_selected < 12:
    st.warning(f"Note: {selected_year} currently has {months_in_selected} months of data (Jan–Sep).")

year_df = df[df["Calendar_Year"] == selected_year]

mode_summary = (
    year_df.groupby("Mode", as_index=False)
    .agg(
        Mean_Daily_Ridership=("Average_Daily_Ridership", "mean"),
        Median_Daily_Ridership=("Average_Daily_Ridership", "median"),
        Min_Daily_Ridership=("Average_Daily_Ridership", "min"),
        Max_Daily_Ridership=("Average_Daily_Ridership", "max"),
        Months_Count=("Calendar_Month", "count"),
        Sources=("Source", lambda s: ", ".join(sorted(s.dropna().unique()))),
    )
    .sort_values("Mean_Daily_Ridership", ascending=False)
)

total_mean = mode_summary["Mean_Daily_Ridership"].sum()
mode_summary["Share_of_Total_%"] = (
    (mode_summary["Mean_Daily_Ridership"] / total_mean * 100).round(1) if total_mean > 0 else 0.0
)

top_mode = mode_summary.iloc[0]
m1, m2, m3 = st.columns(3)
m1.metric("Combined Avg. Daily Ridership", f"{total_mean:,.0f}")
m2.metric("Highest-Ridership Mode", top_mode["Mode"], f"{top_mode['Mean_Daily_Ridership']:,.0f} / day")
m3.metric("Months Included", f"{months_in_selected} of 12")

c1, c2 = st.columns(2)

with c1:
    st.subheader(f"Average Daily Ridership by Mode ({selected_year})")
    fig_bar = px.bar(
        mode_summary,
        x="Mode",
        y="Mean_Daily_Ridership",
        color="Sources",
        text_auto=",.0f",
        labels={"Mean_Daily_Ridership": "Mean Avg. Daily Ridership"},
    )
    fig_bar.update_layout(xaxis={"categoryorder": "total descending"}, height=380)
    st.plotly_chart(fig_bar, use_container_width=True)

with c2:
    st.subheader(f"Monthly Trend by Mode ({selected_year})")
    fig_line = px.line(
        year_df,
        x="Calendar_Month",
        y="Average_Daily_Ridership",
        color="Mode",
        markers=True,
        labels={"Average_Daily_Ridership": "Avg. Daily Ridership", "Calendar_Month": "Month"},
    )
    fig_line.update_layout(height=380)
    st.plotly_chart(fig_line, use_container_width=True)

st.subheader(f"Mode Summary ({selected_year})")
st.dataframe(
    mode_summary.style.format(
        {
            "Mean_Daily_Ridership": "{:,.0f}",
            "Median_Daily_Ridership": "{:,.0f}",
            "Min_Daily_Ridership": "{:,.0f}",
            "Max_Daily_Ridership": "{:,.0f}",
            "Share_of_Total_%": "{:.1f}%",
        }
    ),
    use_container_width=True,
    hide_index=True,
)

with st.expander("Data Cleaning Audit & Source Notes"):
    st.write(
        f"- **Rows before cleaning:** {audit['initial_rows']} → **Rows after cleaning:** {audit['cleaned_rows']}\n"
        f"- **Duplicate rows removed:** {audit['duplicates_removed']}\n"
        f"- **Modes with multiple data sources (`APC`, `Revenue`, `Revenue_Estimate`):** "
        f"{', '.join(audit['mixed_source_modes']) if audit['mixed_source_modes'] else 'None'}"
    )
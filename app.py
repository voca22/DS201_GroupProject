import pandas as pd
import plotly.express as px
import streamlit as st

from cleaning import load_ridership_data, load_p8_data

#NOTES
#REMOVE HEAVY RAIL AND TRACKLESS TROLLEY
#Fix the revenue_estimate thing

# PAGE CONFIGURATION
st.set_page_config(
    page_title="Philadelphia Mapping Mobility",
    page_icon="🚌",
    layout="wide",
)


# HEADER & PROJECT DESCRIPTION
st.title("Philadelphia Mapping Mobility")

#st.markdown("""
#PROJECT DESCRIPTION TO GO HERE
#""")

st.divider()


@st.cache_data
def get_ridership():
    return load_ridership_data()

@st.cache_data
def get_p8():
    return load_p8_data()


df_ridership, ridership_audit, _ = get_ridership()
df_p8, p8_audit, _ = get_p8()

if df_ridership is None or df_ridership.empty:
    st.error("Could not load ridership data.")
    st.stop()

# ---------------------------------------------------------
# SECTION 1: MAP & HALF-PAGE YEAR SLIDER
# ---------------------------------------------------------
map_min_year = int(df_ridership["Calendar_Year"].min())
map_max_year = int(df_ridership["Calendar_Year"].max())
map_year = st.session_state.get("map_year_slider", map_min_year)

st.subheader(f"Map of SEPTA Networks ({map_year})")

# =========================================================
# ARCGIS MAP PLACEHOLDER
# =========================================================
# arcgis_url = f"https://www.arcgis.com/apps/Embed/index.html?webmap=YOUR_WEBMAP_ID&year={map_year}"
# components.iframe(arcgis_url, height=450, scrolling=False)

st.markdown(
    """
    <div style="height: 320px; border: 2px dashed #888; border-radius: 8px; 
                display: flex; align-items: center; justify-content: center; 
                background-color: #f8f9fa; color: #555; text-align: center; padding: 20px;">
        <div>
            <h4>Map will go here</h4>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.write("")
map_slider_col, _ = st.columns([1, 1])
with map_slider_col:
    map_year = st.slider(
        "Map Year",
        min_value=map_min_year,
        max_value=map_max_year,
        value=map_min_year,
        step=1,
        key="map_year_slider",
    )

st.divider()

# ---------------------------------------------------------
# SECTION 2: RIDERSHIP GRAPHS & HALF-PAGE YEAR SLIDER
# ---------------------------------------------------------
st.header("Graphs and Tables")
st.subheader("Average Daily Ridership by Mode")

r_min_year = int(df_ridership["Calendar_Year"].min())
r_max_year = int(df_ridership["Calendar_Year"].max())
r_slider_col, _ = st.columns([1, 1])
with r_slider_col:
    r_year = st.slider(
        "Ridership Year",
        min_value=r_min_year,
        max_value=r_max_year,
        value=r_min_year,
        step=1,
        key="ridership_year_slider",
    )

months_in_r_year = ridership_audit["months_per_year"].get(r_year, 12)
if months_in_r_year < 12:
    st.warning(f"Note: {r_year} currently has {months_in_r_year} months of data.")

r_year_df = df_ridership[df_ridership["Calendar_Year"] == r_year]

mode_summary = (
    r_year_df.groupby("Mode", as_index=False)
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

total_r_mean = mode_summary["Mean_Daily_Ridership"].sum()
mode_summary["Share_of_Total_%"] = (
    (mode_summary["Mean_Daily_Ridership"] / total_r_mean * 100).round(1) if total_r_mean > 0 else 0.0
)

top_r_mode = mode_summary.iloc[0]
rm1, rm2 = st.columns(2)
rm1.metric("Combined Avg. Daily Ridership", f"{total_r_mean:,.0f}")
rm2.metric("Highest-Ridership Mode", top_r_mode["Mode"], f"{top_r_mode['Mean_Daily_Ridership']:,.0f} / day")

rc1, rc2 = st.columns(2)

with rc1:
    st.markdown(f"**Mean Average Daily Ridership by Mode ({r_year})**")
    fig_r_bar = px.bar(
        mode_summary,
        x="Mode",
        y="Mean_Daily_Ridership",
        color="Sources",
        text_auto=",.0f",
        labels={"Mean_Daily_Ridership": "Mean Avg. Daily Ridership"},
    )
    fig_r_bar.update_layout(xaxis={"categoryorder": "total descending"}, height=360)
    st.plotly_chart(fig_r_bar, use_container_width=True)

with rc2:
    st.markdown(f"**Monthly Average Daily Ridership Trend ({r_year})**")
    plot_r_df = r_year_df.sort_values("Calendar_Month").copy()
    fig_r_line = px.line(
        plot_r_df,
        x="Month_Name",
        y="Average_Daily_Ridership",
        color="Mode",
        markers=True,
        category_orders={
            "Month_Name": [
                "Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
            ]
        },
        labels={"Average_Daily_Ridership": "Avg. Daily Ridership", "Month_Name": "Month"},
    )
    fig_r_line.update_layout(height=360)
    st.plotly_chart(fig_r_line, use_container_width=True)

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

st.divider()

# SECTION 3: 2020 DECENNIAL CENSUS RACE DEMOGRAPHICS (TABLE P8)
st.subheader("2020 Census Race Demographics (Philadelphia)")

if df_p8 is not None and not df_p8.empty:
    total_pop = p8_audit["total_population"]

    p1 = st.columns(1)[0]
    p1.metric("Total Population (2020 DHC)", f"{total_pop:,}")

    pc1, _ = st.columns([1, 1])

    with pc1:
        st.markdown(f"**2020 Census Race Shares — Philadelphia (Total Pop: {total_pop:,})**")

        short_labels = {
            "Black or African American alone": "Black or African American",
            "White alone": "White",
            "Some Other Race alone": "Some Other Race",
            "Asian alone": "Asian",
            # American Indian or Alaska Native
            "American Indian and Alaska Native alone": "AIAN",
            # NHPI 
            "Native Hawaiian and Other Pacific Islander alone": "NHPI",
            "Population of two or more races:": "Two or More Races",
        }
        ordered_cats = list(short_labels.keys())

        vertical_race_df = df_p8[df_p8["Category"].isin(ordered_cats)].copy()
        vertical_race_df["Race_Group"] = vertical_race_df["Category"].map(short_labels)
        vertical_race_df["Order_Idx"] = vertical_race_df["Category"].apply(
            lambda c: ordered_cats.index(c)
        )
        vertical_race_df = vertical_race_df.sort_values("Order_Idx")

        fig_p_one = px.bar(
            vertical_race_df,
            x="Race_Group",
            y="Share_Pct",
            text="Share_Pct",
            labels={"Race_Group": "Race Category", "Share_Pct": "Share of Total Pop. (%)"},
        )
        fig_p_one.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        fig_p_one.update_layout(
            height=420,
            xaxis_tickangle=-28,
            yaxis={"range": [0, max(vertical_race_df["Share_Pct"].max() * 1.15, 45)]},
        )
        st.plotly_chart(fig_p_one, use_container_width=True)
else:
    st.warning("Could not load `DECENNIALDHC2020.P8-2026-11-22T233355.xlsx`.")
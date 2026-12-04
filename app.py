import plotly.graph_objects as go
import pandas as pd
import plotly.express as px
import streamlit as st

from cleaning import load_ridership_data
from census_map_creation import create_census_map


# PAGE CONFIGURATION
st.set_page_config(
    page_title="Philadelphia: Mapping Mobility",
    page_icon="🚌",
    layout="wide",
)

# HEADER & PROJECT DESCRIPTION
st.title("Philadelphia: Mapping Mobility")
st.caption("Abby Cooley and Nicole Cihakova")
st.markdown(
    """
    State funding for public transportation in Pennsylvania has been limited or stagnant in recent years, leading to less access, higher transporation costs, and disruptive service cuts. 
    For urban centers and areas of high economic inequality such as Philadelphia and its surrounding suburbs, 
    these financial choices significantly impact the lives of residents. 
    Not all who live within the Southeastern Pennsylvania Transit Authority (SEPTA) service area 
    are served equitably by the system or impacted the same by these budgetary decisions. 
    This project examines how the current system is being used and which communities require more public transportation support. 
    """
)

st.divider()

# loading data 
@st.cache_data
def get_ridership():
    return load_ridership_data()

df_ridership, ridership_audit, _ = get_ridership()

if df_ridership is None or df_ridership.empty:
    st.error("Could not load ridership data.")
    st.stop()

# RIDERSHIP GRAPHS
st.subheader("Average Daily Ridership by Mode")
st.markdown(
    """
    How many people use the bus? Which routes are they using? The 2020 Census reports that 1,603,797 individuals live in Philadelphia.
    With an average daily ridership of 514,623 in 2026 from January to November, 32% of Philadelphia residents use the public transit system daily.
    Most commonly used is the bus system, which accounts for 73.8% of all ridership in the SEPTA transit systems. With such a large share of the city relying on system, it is an essential asset for the state to invest in in the coming years. 
    """
)

# find the valid years for the slider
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

# check for data completeness and extra data per month 
months_in_r_year = ridership_audit["months_per_year"].get(r_year, 12)
if months_in_r_year < 12:
    st.warning(f"Note: {r_year} currently has {months_in_r_year} months of data.")

r_year_df = df_ridership[df_ridership["Calendar_Year"] == r_year]

# collect data from the average daily ridership (mean median min max)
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
# calculate total combined daily ridership and each mode's percentage share
total_r_mean = mode_summary["Mean_Daily_Ridership"].sum()
mode_summary["Share_of_Total_%"] = (
    (mode_summary["Mean_Daily_Ridership"] / total_r_mean * 100).round(1) if total_r_mean > 0 else 0.0
)

# extract the most used transit mode
top_r_mode = mode_summary.iloc[0]
rm1, rm2 = st.columns(2)
rm1.metric("Combined Avg. Daily Ridership", f"{total_r_mean:,.0f}")
rm2.metric("Highest-Ridership Mode", top_r_mode["Mode"], f"{top_r_mode['Mean_Daily_Ridership']:,.0f} / day")

rc1, rc2 = st.columns(2)

# bar chart comparing average daily ridership across modes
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

# line chart showing monthly ridership trends throughout the year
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

# PERCENTAGE OF HOUSEHOLDS WITHOUT A VEHICLE
st.subheader(
    "Households Without a Vehicle by Census Tract "
)
st.markdown(
    """
    Roughly 23% of households in Philadelphia do not have a car; well above the national
    8% of households that are carless. Funding public transit in a city like Philadelphia is essential for the mobility of its residents. Failing to do so perpetuates inequality. The map below shows the percentage
    of households per census tract that do not own a car. 
    """
)
#display the map of the household vehicles 
create_census_map()

st.divider()

# bus ridership maps 
st.subheader("Bus Ridership Map")
st.markdown(
    """
    The map splits Philadelphia into hexagons to display how many people get on and off the bus in that region. It shows that while SEPTA bus routes reach almost every neighborhood in Philadelphia, ridership is heavily concentrated in a few busy areas. These are in North Philadelphia, West Philadelphia, and Center City.
    Center City is especially busy as many people travel there for work, school, or transfer to other transit systems.
    Comparing this to the "Households without a Vehicle" map shows that while high ridership and low car ownership correspond in many neighborhoods, pockets of North and Southwest Philadelphia stand out with low ridership and low car ownership. This suggests that limited service to the area may be to blame. 
    In  order to come to a conclusion, it is essential that route frequency data is released by SEPTA.
    The histogram demonstrates the uneven distribution of on and off-boardings per hexagon. The data is heavily skewed right,
    with the median ridership being 100 among 200 hexagons, and a high daily ridership outlier of 20,000 in 1 hexagon.
    """
)

show_bus_routes = st.toggle(
    "Show Bus Routes",
    value=False,
    key="show_bus_routes_toggle",
)

# file names to toggle between
map_image_path = (
    "SEPTA_Ridership_Map_Bus_Routes.png" if show_bus_routes
    else "SEPTA_Ridership_Map.png" )


# Create columns to display map and histogram next to each other
col1, col2 = st.columns(2, vertical_alignment="bottom")

with col1:
    st.image(
        map_image_path,
        caption="SEPTA Bus Ridership",
        use_container_width=True, 
    )

with col2:
    st.image(
        "SEPTA_Ridership_Histogram.png",
        caption="SEPTA Ridership Histogram",
        use_container_width=True,
    )

st.divider()

st.caption("""
Sources and Information:
- [ACS 2024 Table B08201: Household Size by Vehicles Available](https://censusreporter.org/data/map/?table=B08201&geo_ids=16000US4260000,140|16000US4260000&primary_geo_id=16000US4260000)  
Published by the U.S. Census Bureau, providing vehicle ownership by household counts at the tract level across Philadelphia
- [SEPTA: Average Daily Ridership By Mode](https://data-septa.opendata.arcgis.com/maps/6a90b08258ba42359bffaded8d6494d4)  
Published by SEPTA, reporting daily passenger counts per each month and by mode ranging from 2019-2026
- [SEPTA: Summer 2025 Stop Summary (Bus)](https://data-septa.opendata.arcgis.com/maps/82ba2e478c6c4ce2a9e24659f48ec437)  
 Published by SEPTA, displays boarding information along bus routes
- [SEPTA: Transit Routes, Fall 2026 (Bus)](https://gis-septa.hub.arcgis.com/datasets/4f827cdbf84d4a53983cf43b8d9fd4df/explore?location=40.069233%2C-75.293591%2C9)
 Published by SEPTA, displays spatial layout of bus routes
 
Limitations: 
- Missing Tracts & Possible Sampling Bias: The ACS data is a 5-year estimates. The data is sample-based which is a data collection method that has the potential for bias and carries significant margins of error for tracts with less data. Additionally, there are census tracts with zero reported households which have no calculable vehicle ownership percentage.  
- 2026 Data: The 2026 data is not fully complete as the year is not over which could lead to some skewing in the data for that year.
- Seasonal Data: The Summer 2025 bus stop summary only shows data for the season and not the entire year. This means that it may not reflect travel patterns from all year round.  

Ethical Considerations:
- All datasets are publicly available and hold no personally identifiable information. The only possible concern may be with the 
ACS data which has a smaller sampling size in certain tracts. This could possibly make it easier to figure out who someone is, but the data
itself holds no personally identifiable information.  
""")
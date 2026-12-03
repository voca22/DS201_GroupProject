import plotly.graph_objects as go
import pandas as pd
import plotly.express as px
import streamlit as st

from cleaning import load_ridership_data
from census_map_creation import create_census_map


# PAGE CONFIGURATION
st.set_page_config(
    page_title="Philadelphia Mapping Mobility",
    page_icon="🚌",
    layout="wide",
)

# HEADER & PROJECT DESCRIPTION
st.title("Philadelphia Mapping Mobility")
st.markdown(
    """
    State funding for public transportation in Pennsylvania is inconsistent and frequently cut. 
    For urban centers and areas of high economic inequality such as Philadelphia and its surrounding suburbs, 
    these financial choices impact its residents heavily. 
    Not all residents within the Southeastern Pennsylvania Transit Authority (SEPTA) service area 
    are served equally by the system or impacted the same by budget cuts. 
    This project aims to show that the current system does not equally service all people 
    by looking at ridership data."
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
    In order to understand how important it is to ensure that SEPTA bus routes are equally serving everyone it is important
    to look at how many people are using these bus routes. The 2020 census of Philadelphia reports a population of 1,603,797.
    With an average daily rider so far of 514,623 in 2026, this means that 32% of Philadelphia citizens use the transit system daily.
    Cheif among those is the bus system, which accounts for 73.8% of all ridership in the SEPTA transit systems. This means that
    it is important for all citizens to have equal access to the bus routes. 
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
    Roughly 23% of Philadelphia households do not have a car. This is well above the national
    8% of households that do not own a car. This means that it is extra important for the citizens of
    Philadelphia who do not have access to a car to have access to public transit. The map below shows the percentage
    of households in a census tract that do not own a car. 
    """
)
#display the map of the household vehicles 
create_census_map()

st.divider()

# bus ridership maps 
st.subheader("Bus Ridership Map")
st.markdown(
    """
    The map splits Philadelphia into hexagons to display ridership data. It shows that while SEPTA bus routes reach almost every neighborhood in Philadelphia, 
    passenger ridership is heavily concentrated in a few busy areas. These are in North Philadelphia, West Philadelphia, and Center City.
    Center City is especially busy as many people travel there for work, school, or transfer to other transit systems.
    Comparing this to the Households without a Vehicle Map also shows some interesting conclusions.
    While there is an overlap between ridership and lack of car ownership in 
    Center City, North Philadelphia, West Philadelphia, and parts of South Philadelphia, there is still 
    The histogram shows even more how uneven this distribution is. The data is heavily skewed right,
    with the median ridership being 100 among 200 hexagons, and a high outlier with a ridership of 20,000 among 1 hexagon.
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
    else "Septa_Ridership_Map.png" )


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
           Sources: 
           ACS 2024 5-Year Estimates — Table B08201
           """)
import json
from pathlib import Path
import plotly.graph_objects as go
import pandas as pd
import plotly.express as px
import streamlit as st

from cleaning import load_ridership_data, load_p8_data

# NOTES
# REMOVE HEAVY RAIL AND TRACKLESS TROLLEY
# Fix the revenue_estimate thing

# PAGE CONFIGURATION
st.set_page_config(
    page_title="Philadelphia Mapping Mobility",
    page_icon="🚌",
    layout="wide",
)

# Update this path if your GeoJSON file has a longer filename or lives in a subfolder (e.g., Path("data/..."))
GEOJSON_PATH = Path("acs2024_5yr_B08201_14000US42101014900.geojson")

# HEADER & PROJECT DESCRIPTION
st.title("Philadelphia Mapping Mobility")

# st.markdown("""
# PROJECT DESCRIPTION TO GO HERE
# """)

st.divider()


@st.cache_data
def get_ridership():
    return load_ridership_data()


@st.cache_data
def get_p8():
    return load_p8_data()


@st.cache_data
def load_vehicle_geojson(path: Path):
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


df_ridership, ridership_audit, _ = get_ridership()
df_p8, p8_audit, _ = get_p8()

if df_ridership is None or df_ridership.empty:
    st.error("Could not load ridership data.")
    st.stop()

# MAP & HALF-PAGE YEAR SLIDER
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


# PERCENTAGE OF HOUSEHOLDS WITHOUT A VEHICLE
# ACS 2024 5-Year Estimates — Table B08201

st.subheader(
    "Households Without a Vehicle by Census Tract "
    "(ACS 2024 5-Year)"
)

vehicles_geojson = load_vehicle_geojson(GEOJSON_PATH)

if vehicles_geojson and vehicles_geojson.get("features"):

    rows = []
    tract_features = []

    for feat in vehicles_geojson["features"]:

        props = feat.get("properties", {}) or {}
        geoid = str(props.get("geoid", ""))

        # Keep Philadelphia census tracts only
        if not geoid.startswith("14000US42101"):
            continue

        # show census tracts with no households as gray
        map_feature = {**feat, "id": geoid}
        tract_features.append(map_feature)

        total_households = pd.to_numeric(
            props.get("B08201001"),
            errors="coerce"
        )

        no_vehicle = pd.to_numeric(
            props.get("B08201002"),
            errors="coerce"
        )

        # Calculate percentage
        if (
            pd.notna(total_households)
            and pd.notna(no_vehicle)
            and total_households > 0
        ):

            no_vehicle_pct = (
                no_vehicle / total_households
            ) * 100

            data_status = "Percentage available"

        else:

            no_vehicle_pct = None

            if pd.notna(total_households) and total_households == 0:
                data_status = "No households reported"
            else:
                data_status = "ACS estimate unavailable"

        # Keep every tract in the dataframe.
        rows.append({
            "_feature_id": geoid,
            "Census Tract": props.get("name", geoid),
            "Total Households": total_households,
            "Households Without Vehicle": no_vehicle,
            "No Vehicle (%)": no_vehicle_pct,
            "Data Status": data_status
        })

    map_df = pd.DataFrame(rows)

    map_geojson = {
        **vehicles_geojson,
        "features": tract_features
    }

    # Separate tracts with valid percentages from those where the percentage cannot be calculated.
    valid_df = map_df[
        map_df["No Vehicle (%)"].notna()
    ].copy()

    no_data_df = map_df[
        map_df["No Vehicle (%)"].isna()
    ].copy()

    if valid_df.empty:

        st.warning("No valid census tract estimates found.")

    else:

        # main map: household percents

        fig_tract = px.choropleth_map(
            valid_df,
            geojson=map_geojson,
            locations="_feature_id",
            featureidkey="id",

            color="No Vehicle (%)",

            hover_name="Census Tract",

            hover_data={
                "No Vehicle (%)": ":.1f",
                "Households Without Vehicle": ":,.0f",
                "Total Households": ":,.0f",
                "_feature_id": False
            },

            color_continuous_scale=[
                "#bc5656",
                "#eddd53"
            ],

            range_color=(0, 88.4),

            map_style="carto-positron",

            center={
                "lat": 39.9526,
                "lon": -75.1652
            },

            zoom=10.3,
            opacity=0.9,

            labels={
                "No Vehicle (%)":
                    "Households without a vehicle (%)"
            }
        )

        # census tract boundries
        fig_tract.update_traces(
            marker_line_width=0.8,
            marker_line_color="white"
        )

        # Display empty tracts in gray instead of leaving holes.

        if not no_data_df.empty:

            fig_tract.add_trace(
                go.Choroplethmap(
                    geojson=map_geojson,

                    locations=no_data_df["_feature_id"],
                    featureidkey="id",

                    z=[0] * len(no_data_df),

                    zmin=0,
                    zmax=1,

                    colorscale=[
                        [0, "#b8b8b8"],
                        [1, "#b8b8b8"]
                    ],

                    showscale=False,

                    marker={
                        "line": {
                            "color": "white",
                            "width": 0.8
                        }
                    },

                    customdata=no_data_df[
                        ["Census Tract", "Data Status"]
                    ].to_numpy(),

                    hovertemplate=(
                        "%{customdata[0]}<br>"
                        "%{customdata[1]}"
                        "<extra></extra>"
                    ),

                    name="No household data",
                    showlegend=False
                )
            )

        # map layout

        fig_tract.update_layout(
            height=620,

            margin={
                "r": 0,
                "t": 10,
                "l": 0,
                "b": 0
            },

            coloraxis_colorbar={
                "title": "No Vehicle (%)",

                "tickmode": "array",

                "tickvals": [
                    0, 17.7, 35.4, 53.0, 70.7, 88.4
                ],

                "ticktext": [
                    "0%",
                    "17.7%",
                    "35.4%",
                    "53%",
                    "70.7%",
                    "88.4%"
                ]
            }
        )

        st.plotly_chart(
            fig_tract,
            use_container_width=True
        )

        st.caption(
            "Source: ACS 2024 5-Year Estimates, Table B08201. "
            "Gray areas indicate tracts with no valid household "
            "percentage available. These are not counted as 0%."
        )

        st.caption(
            f"Census tracts displayed: {len(map_df)} | "
            f"Percentage available: {len(valid_df)} | "
            f"No data: {len(no_data_df)}"
        )

else:

    st.info(
        f"GeoJSON file not found at `{GEOJSON_PATH}`."
    )


# RIDERSHIP GRAPHS & HALF-PAGE YEAR SLIDER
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

# 2020 DECENNIAL CENSUS RACE DEMOGRAPHICS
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
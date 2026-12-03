import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# path GeoJSON
GEOJSON_PATH = Path("acs2024_5yr_B08201_14000US42101014900.geojson")


# streamlit cache
@st.cache_data  
def load_vehicle_geojson(path: Path):
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

# function to create a map using census data on households without vehicles
def create_census_map():
    vehicles_geojson = load_vehicle_geojson(GEOJSON_PATH)

    if vehicles_geojson and vehicles_geojson.get("features"):
        rows = []
        tract_features = []

        for feat in vehicles_geojson["features"]:
            props = feat.get("properties", {}) or {}
            geoid = str(props.get("geoid", ""))

            # filter to Philadelphia census tracts only
            if not geoid.startswith("14000US42101"):
                continue

            map_feature = {**feat, "id": geoid}
            tract_features.append(map_feature)

            # ACS B08201001 = total households and B08201002 = households with no vehicle available
            total_households = pd.to_numeric(props.get("B08201001"), errors="coerce")
            no_vehicle = pd.to_numeric(props.get("B08201002"), errors="coerce")

            # find percentage of households with no vehicle when both values exist and there is at least one household
            if pd.notna(total_households) and pd.notna(no_vehicle) and total_households > 0:
                no_vehicle_pct = (no_vehicle / total_households) * 100
                data_status = "Percentage available"
            else:
                no_vehicle_pct = None
                if pd.notna(total_households) and total_households == 0:
                    data_status = "No households reported"
                else:
                    data_status = "ACS estimate unavailable"

            rows.append(
                {
                    "_feature_id": geoid,
                    "Census Tract": props.get("name", geoid),
                    "Total Households": total_households,
                    "Households Without Vehicle": no_vehicle,
                    "No Vehicle (%)": no_vehicle_pct,
                    "Data Status": data_status,
                }
            )

        map_df = pd.DataFrame(rows)
        map_geojson = {**vehicles_geojson, "features": tract_features}

        # Split tracts with valid percentages from those missing data
        valid_df = map_df[map_df["No Vehicle (%)"].notna()].copy()
        no_data_df = map_df[map_df["No Vehicle (%)"].isna()].copy()

        if valid_df.empty:
            st.warning("No valid census tract estimates found.")
        else:
            # base layer for tracts with valid percentages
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
                    "_feature_id": False, 
                },
                color_continuous_scale=["#bc5656", "#eddd53"],
                range_color=(0, 88.4),
                map_style="carto-positron",
                center={"lat": 39.9526, "lon": -75.1652},
                zoom=10.3,
                opacity=0.9,
                labels={"No Vehicle (%)": "Households without a vehicle (%)"},
            )

            # add white borders around each tract polygon
            fig_tract.update_traces(marker_line_width=0.8, marker_line_color="white")

            # put tracts with missing data in gray
            if not no_data_df.empty:
                fig_tract.add_trace(
                    go.Choroplethmap(
                        geojson=map_geojson,
                        locations=no_data_df["_feature_id"],
                        featureidkey="id",
                        z=[0] * len(no_data_df),
                        zmin=0,
                        zmax=1,
                        colorscale=[[0, "#b8b8b8"], [1, "#b8b8b8"]],
                        showscale=False,
                        marker={"line": {"color": "white", "width": 0.8}},
                        customdata=no_data_df[["Census Tract", "Data Status"]].to_numpy(),
                        hovertemplate="%{customdata[0]}<br>%{customdata[1]}<extra></extra>",
                        name="No household data",
                        showlegend=False,
                    )
                )

            # configure map dimensions
            fig_tract.update_layout(
                height=620,
                margin={"r": 0, "t": 10, "l": 0, "b": 0},
                coloraxis_colorbar={
                    "title": "No Vehicle (%)",
                    "tickmode": "array",
                    "tickvals": [0, 17.7, 35.4, 53.0, 70.7, 88.4],
                    "ticktext": ["0%", "17.7%", "35.4%", "53%", "70.7%", "88.4%"],
                },
            )
            # render the map
            st.plotly_chart(fig_tract, use_container_width=True)
    else:
        st.info(f"GeoJSON file not found at `{GEOJSON_PATH}`.")
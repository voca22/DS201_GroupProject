import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import streamlit.components.v1 as components


# PAGE CONFIGURATION

st.set_page_config(
    page_title="The Hidden Racial Demographics of Transit",
    page_icon="🚌",
    layout="wide"
)

# HEADER & PROJECT DESCRIPTION
st.title("The Hidden Racial Demographics of Transit")

st.markdown("""
PROJECT DESCRIPTION TO GO HERE
""")

st.divider()

# PLACEHOLDER DATA LOADER
@st.cache_data
def load_placeholder_data():

    years = list(range(2014, 2027))
    
# MAP & TIME SLIDER SECTION
selected_year = st.session_state.get("selected_year", 2014)
st.subheader(f"Map of SEPTA Networks ({selected_year})")

# ARCGIS MAP PLACEHOLDER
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
    unsafe_allow_html=True
)

st.write("")

# Time Scale Slider placeholder
selected_year = st.slider(
    "Select Year",
    min_value=2014,
    max_value=2026,
    value=2014,
    step=1,
    key="selected_year"
)

st.divider()

# GRAPHS SECTION
st.header("GRAPHS WILL GO HERE")
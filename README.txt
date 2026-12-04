 Web Application Features

Graph, Table, and Chart for SEPTA Ridership Data 
- Includes a slider for the years 2019-2026
- A bar chart showing mean daily ridership across different modes of transit as well as the source of the data 
- Shows the most used mode of transportation as well as the total average daily ridership
- A line graph showing the trend of daily ridership across different modes of ridership for all months of the year (with an exception for 2026) with an ability to filter for mode
- Shows a table with a summary of the information, giving mean, median, min, max, and month count, and the percent of ridership for each mode of transit

Zero Vehicle Household Map 
- Shows a map of Philadelphia census tracts and the percentage of households without a vehicle with more specific details upon hovering a tract

Bus Ridership Map and Histogram
- Shows a hexagonal SEPTA bus ridership map including a toggle to show bus routes
- A histogram is next to the bus ridership map showing the distribution of ridership across the hexagons 

Sources
- Documentation of sources and disclaimers

Project Structure
DS201_GroupProject
├── app.py                                                # Main Streamlit web application
├── cleaning.py                                           # Data cleaning and loading functions for ridership data
├── MappingMobility_Philly.qmd                            # Quartile Markdown file containing R code for Hexagonal ridership map and ridership histogram
├── census_map_creation.py                                # GeoJSON loader and map builder for zero-vehicle households
├── requirements.txt                                      # Python package dependencies for Streamlit application
├── .gitignore                                            # Git ignore rules
├── Average_Daily_Ridership_By_Mode.csv.xlsx              # SEPTA's average daily ridership dataset 
├── acs2024_5yr_B08201_14000US42101014900.geojson         # ACS 2024 5-year vehicle ownership by household GeoJSON data
├── Septa_Ridership_Map.png                               # SEPTA bus ridership map image
├── SEPTA_Ridership_Map_Bus_Routes.png                    # SEPTA bus ridership map image with bus routes overlay
├── SEPTA_Ridership_Histogram.png                         # Histogram of hexagonal bus ridership
└── README.md                                             # ReadME
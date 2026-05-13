import streamlit as st
import folium
from streamlit_folium import st_folium
from engine import process_route

st.set_page_config(page_title="Motorcycle Route Planner", layout="wide")

st.title("🏍️ Weather-Aware Motorcycle Route Planner")

# --- Sidebar Configuration ---
st.sidebar.header("Route & Weather Configuration")

granularity = st.sidebar.number_input(
    "Waypoint Granularity (km)", 
    min_value=0.1, 
    value=1.0, 
    step=0.1,
    help="Distance between points where weather is checked."
)

precip_threshold = st.sidebar.number_input(
    "Precipitation Threshold (mm)", 
    min_value=0.0, 
    value=0.0, 
    step=0.1,
    help="If rain exceeds this amount, a warning is triggered."
)

temp_threshold = st.sidebar.number_input(
    "Temperature Threshold (°C)", 
    min_value=0.0, 
    value=35.0, 
    step=1.0,
    help="If temperature exceeds this amount, a warning is triggered."
)

if st.sidebar.button("Clear Map Points"):
    st.session_state.start_point = None
    st.session_state.end_point = None
    st.session_state.calculated_route = None
    st.rerun()

# --- State Management ---
if "start_point" not in st.session_state:
    st.session_state.start_point = None
if "end_point" not in st.session_state:
    st.session_state.end_point = None
if "calculated_route" not in st.session_state:
    st.session_state.calculated_route = None

# --- Main Layout ---
# Status Panel (Show only if route exists)
if st.session_state.calculated_route:
    route = st.session_state.calculated_route
    if route.status == "clear":
        st.success("### ✅ Route is Clear!\nNo extreme weather detected along the path.")
    elif route.status == "rain_warning":
        st.warning("### ⚠️ Rain Warning!\nPrecipitation detected above threshold at one or more waypoints.")
    elif route.status == "heat_warning":
        st.warning("### 🔥 Heat Warning!\nTemperature detected above threshold at one or more waypoints.")
    elif route.status == "rain_and_heat_warning":
        st.error("### 🚨 Critical Warning: Rain & Extreme Heat!\nBoth precipitation and high temperatures detected along the route.")

    if route.warning_reasons:
        with st.expander("View Warning Details"):
            for reason in sorted(route.warning_reasons):
                st.write(f"- {reason}")

# Map Section
st.write("Click on the map to set your **Start** (green) and **End** (red) points.")

# Initialize map centered on Karawang
m = folium.Map(location=[-6.3, 107.3], zoom_start=11)

# Plot markers
if st.session_state.start_point:
    folium.Marker(
        st.session_state.start_point,
        popup="Start",
        icon=folium.Icon(color="green", icon="play")
    ).add_to(m)

if st.session_state.end_point:
    folium.Marker(
        st.session_state.end_point,
        popup="End",
        icon=folium.Icon(color="red", icon="stop")
    ).add_to(m)

# Plot High-Resolution Route Polyline
if st.session_state.calculated_route:
    # OSRM returns [Lon, Lat], Folium needs [Lat, Lon]
    raw_coords = st.session_state.calculated_route.geometry["coordinates"]
    folium_coords = [[c[1], c[0]] for c in raw_coords]
    
    folium.PolyLine(
        folium_coords, 
        color="blue" if route.status == "clear" else "orange", 
        weight=5, 
        opacity=0.8
    ).add_to(m)
    
    # Fit map to route bounds
    m.fit_bounds(folium_coords)

# Render map
map_data = st_folium(m, height=500, width=1100, key="route_map")

# Handle map clicks
if map_data and map_data.get("last_clicked"):
    clicked_lat = map_data["last_clicked"]["lat"]
    clicked_lon = map_data["last_clicked"]["lng"]
    
    if st.session_state.start_point is None:
        st.session_state.start_point = (clicked_lat, clicked_lon)
        st.rerun()
    elif st.session_state.end_point is None:
        st.session_state.end_point = (clicked_lat, clicked_lon)
        st.rerun()
    else:
        # Reset and start new selection
        st.session_state.start_point = (clicked_lat, clicked_lon)
        st.session_state.end_point = None
        st.session_state.calculated_route = None
        st.rerun()

# Selection Info
col1, col2 = st.columns(2)
with col1:
    st.info(f"📍 **Start:** {st.session_state.start_point if st.session_state.start_point else 'Click map to select'}")
with col2:
    st.info(f"📍 **End:** {st.session_state.end_point if st.session_state.end_point else 'Click map to select'}")

# Route Calculation
if st.button("Calculate Route", type="primary"):
    if st.session_state.start_point and st.session_state.end_point:
        with st.spinner("Fetching route and weather data..."):
            try:
                route = process_route(
                    origin=st.session_state.start_point,
                    destination=st.session_state.end_point,
                    granularity_km=granularity,
                    precip_threshold=precip_threshold,
                    temp_threshold=temp_threshold
                )
                st.session_state.calculated_route = route
                st.rerun()
            except Exception as e:
                st.error(f"Failed to calculate route: {e}")
    else:
        st.warning("Please select both a start and an end point on the map.")

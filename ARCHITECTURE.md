# Project Architecture: Weather-Aware Motorcycle Route Planner

## Technology Stack
- **Frontend/UI**: [Streamlit](https://streamlit.io/) - Used for rapid development of the web interface, state management, and seamless integration with Folium maps.
- **Routing Engine**: [OSRM (Open Source Routing Machine)](https://project-osrm.org/) - Accessed via the `routing.openstreetmap.de` public instance to provide high-resolution motorcycle-compatible routing.
- **Weather Data**: [Open-Meteo](https://open-meteo.com/) - A free, high-performance API used to retrieve real-time precipitation and temperature data for specific geographic waypoints.
- **Mapping**: [Folium](https://python-visualization.github.io/folium/) & `streamlit-folium` - Used for rendering interactive maps and plotting OSRM polylines.

## Key Architectural Decisions

### Batched API Requests vs. Sequential Looping
**Decision**: Weather data is fetched in batches (up to 50 locations per request) using Open-Meteo's `current` API and explicit chunking logic in `engine.py`.

**Rationale**:
- **Performance**: A typical route can have 50-200 waypoints. Fetching weather sequentially would result in dozens of separate HTTP requests, leading to multi-second delays and a poor user experience.
- **Rate Limiting**: Batching reduces the number of requests sent to Open-Meteo, significantly lowering the risk of hitting API rate limits.
- **Reliability**: Chunking ensures that the request URLs stay within standard character limits and allows for granular error handling (if one chunk fails, others may still succeed).

### Strict Precipitation Threshold (>0mm)
**Decision**: The system defaults to a "zero-tolerance" precipitation threshold of 0.0mm.

**Business Rationale**:
- **Safety**: This system is designed specifically for **motorcycle commuters**. Unlike car drivers, motorcyclists are exposed to the elements and face immediate safety risks from even light rain, which can rapidly decrease road traction and visibility.
- **User Comfort**: For a motorcyclist, "any rain is rain." By flagging the entire route if even a trace of precipitation is detected at a single waypoint, we ensure the user can make an informed decision about their safety and gear (e.g., putting on a rain suit or delaying the trip).

## Data Flow
1. **User Input**: Start and end points are selected on the Folium map in `app.py`.
2. **Route Extraction**: `engine.py` calls OSRM to get the high-resolution geometry.
3. **Waypoint Filtering**: The geometry is filtered into discrete waypoints based on the user-defined granularity (default 1km).
4. **Weather Fetching**: `engine.py` sends coordinates to Open-Meteo in optimized batches.
5. **Evaluation**: The system compares weather data against thresholds and flags the `Route` status.
6. **Visualization**: `app.py` renders the status panels and plots the OSRM polyline.

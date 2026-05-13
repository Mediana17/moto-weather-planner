import requests
from datetime import datetime
from typing import List, Tuple, Dict, Any
from math import radians, cos, sin, asin, sqrt
from models import Waypoint, Route

OSRM_BASE_URL = "https://routing.openstreetmap.de/routed-bike/route/v1/driving"
METEO_BASE_URL = "https://api.open-meteo.com/v1/forecast"

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 6371 # Radius of earth in kilometers
    return c * r

def get_osrm_route(origin: Tuple[float, float], destination: Tuple[float, float]) -> Dict[str, Any]:
    """
    Calls the OSRM API to get a route between origin and destination.
    Origin and destination are (lat, lon) tuples.
    """
    # OSRM expects {lon},{lat}
    coords = f"{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
    url = f"{OSRM_BASE_URL}/{coords}?overview=full&geometries=geojson"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if not data.get("routes") or len(data["routes"]) == 0:
            raise ValueError("No route found between the specified points. They may be on disconnected islands or too far from a road.")
            
        return data["routes"][0]
    except requests.exceptions.Timeout:
        raise Exception("The routing server (OSRM) took too long to respond. Please try again later.")
    except requests.exceptions.ConnectionError:
        raise Exception("Failed to connect to the routing server. Please check your internet connection or try again later.")
    except requests.exceptions.RequestException as e:
        raise Exception(f"An error occurred while fetching the route: {str(e)}")

def extract_waypoints(route_geometry: Dict[str, Any], granularity_km: float = 1.0) -> List[Tuple[float, float]]:
    """
    Extracts coordinates from the route geometry at roughly the specified granularity.
    """
    if not route_geometry or "coordinates" not in route_geometry:
        return []
        
    coords = route_geometry["coordinates"] # List of [lon, lat]
    if not coords:
        return []
        
    waypoints = []
    # Always include the first point
    waypoints.append((coords[0][1], coords[0][0])) # (lat, lon)
    
    last_lat, last_lon = coords[0][1], coords[0][0]
    accumulated_dist = 0
    
    for i in range(1, len(coords)):
        curr_lon, curr_lat = coords[i]
        dist = haversine(last_lat, last_lon, curr_lat, curr_lon)
        accumulated_dist += dist
        
        if accumulated_dist >= granularity_km:
            waypoints.append((curr_lat, curr_lon))
            accumulated_dist = 0
            
        last_lat, last_lon = curr_lat, curr_lon
        
    # Always include the last point if it hasn't been added yet
    last_coord = (coords[-1][1], coords[-1][0])
    if waypoints[-1] != last_coord:
        waypoints.append(last_coord)
        
    return waypoints

def get_weather_for_waypoints(waypoint_coords: List[Tuple[float, float]]) -> List[Dict[str, Any]]:
    """
    Fetches weather data for multiple waypoints using Open-Meteo's batch API.
    Sends all coordinates in chunks of 50 to optimize speed and handle URL length limits.
    """
    if not waypoint_coords:
        return []
        
    results = []
    chunk_size = 50
    
    for i in range(0, len(waypoint_coords), chunk_size):
        chunk = waypoint_coords[i:i + chunk_size]
        lats = [str(p[0]) for p in chunk]
        lons = [str(p[1]) for p in chunk]
        
        params = {
            "latitude": ",".join(lats),
            "longitude": ",".join(lons),
            "current": "temperature_2m,precipitation",
        }
        
        try:
            response = requests.get(METEO_BASE_URL, params=params, timeout=10)
            response.raise_for_status()
            weather_data = response.json()
            
            if isinstance(weather_data, list):
                for data in weather_data:
                    results.append({
                        "temp": data.get("current", {}).get("temperature_2m", 0.0),
                        "precip": data.get("current", {}).get("precipitation", 0.0),
                        "time": data.get("current", {}).get("time", datetime.now().isoformat())
                    })
            else:
                results.append({
                    "temp": weather_data.get("current", {}).get("temperature_2m", 0.0),
                    "precip": weather_data.get("current", {}).get("precipitation", 0.0),
                    "time": weather_data.get("current", {}).get("time", datetime.now().isoformat())
                })
        except Exception:
            # If weather fails for this chunk, provide fallback data so the route can still be drawn
            for _ in chunk:
                results.append({
                    "temp": 0.0,
                    "precip": 0.0,
                    "time": datetime.now().isoformat(),
                    "unavailable": True
                })
            
    return results

def process_route(origin: Tuple[float, float], 
                  destination: Tuple[float, float], 
                  granularity_km: float = 1.0, 
                  precip_threshold: float = 0.0, 
                  temp_threshold: float = 35.0) -> Route:
    """
    Orchestrates the route calculation and weather evaluation.
    """
    # 1. Get OSRM Route (Raises exceptions if fails)
    route_data = get_osrm_route(origin, destination)
    
    # 2. Extract waypoints based on granularity
    coords_list = extract_waypoints(route_data["geometry"], granularity_km)
    
    # 3. Get weather for all waypoints (Graceful fallback if fails)
    weather_results = get_weather_for_waypoints(coords_list)
    
    # 4. Apply domain logic and create Waypoint objects
    final_waypoints = []
    warning_reasons = []
    status = "clear"
    
    rain_triggered = False
    heat_triggered = False
    weather_error = False
    
    for (lat, lon), weather in zip(coords_list, weather_results):
        temp = weather["temp"]
        precip = weather["precip"]
        timestamp = datetime.fromisoformat(weather["time"])
        
        wp = Waypoint(lat=lat, lon=lon, timestamp=timestamp, precipitation=precip, temperature=temp)
        final_waypoints.append(wp)
        
        if weather.get("unavailable"):
            weather_error = True
            continue

        if precip > precip_threshold:
            rain_triggered = True
            warning_reasons.append(f"Precipitation of {precip}mm at ({lat:.4f}, {lon:.4f})")
            
        if temp > temp_threshold:
            heat_triggered = True
            warning_reasons.append(f"Temperature of {temp}°C at ({lat:.4f}, {lon:.4f})")
            
    if weather_error:
        warning_reasons.append("Some weather data could not be retrieved and was defaulted to 0.")

    # Determine status
    if rain_triggered and heat_triggered:
        status = "rain_and_heat_warning"
    elif rain_triggered:
        status = "rain_warning"
    elif heat_triggered:
        status = "heat_warning"
        
    return Route(
        waypoints=final_waypoints,
        geometry=route_data["geometry"],
        status=status,
        warning_reasons=list(set(warning_reasons))
    )

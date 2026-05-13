from dataclasses import dataclass, field
from typing import List, Dict, Any
from datetime import datetime

@dataclass
class Waypoint:
    """
    Represents a single geographic point along a route with associated weather data.
    """
    lat: float
    lon: float
    timestamp: datetime
    precipitation: float = 0.0  # mm
    temperature: float = 0.0    # °C

@dataclass
class Route:
    """
    Represents a complete motorcycle route with waypoints and weather-based warnings.
    """
    waypoints: List[Waypoint]
    geometry: Dict[str, Any]  # GeoJSON LineString
    status: str = "clear"     # rain_warning, heat_warning, or clear
    warning_reasons: List[str] = field(default_factory=list)

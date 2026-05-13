# pyrefly: ignore [missing-import]
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime
from engine import process_route
from models import Route, Waypoint

@pytest.fixture
def mock_route_geometry():
    return {
        "type": "LineString",
        "coordinates": [[107.3, -6.3], [107.31, -6.31]]
    }

@patch('engine.get_osrm_route')
@patch('engine.extract_waypoints')
@patch('engine.get_weather_for_waypoints')
def test_weather_evaluation_clear(mock_weather, mock_extract, mock_osrm, mock_route_geometry):
    """Test that 0mm rain and normal temperature result in a clear status."""
    mock_osrm.return_value = {"geometry": mock_route_geometry}
    mock_extract.return_value = [(-6.3, 107.3), (-6.31, 107.31)]
    mock_weather.return_value = [
        {"temp": 25.0, "precip": 0.0, "time": datetime.now().isoformat()},
        {"temp": 25.0, "precip": 0.0, "time": datetime.now().isoformat()}
    ]
    
    route = process_route((-6.3, 107.3), (-6.31, 107.31), precip_threshold=0.0, temp_threshold=35.0)
    
    assert route.status == "clear"
    assert len(route.warning_reasons) == 0

@patch('engine.get_osrm_route')
@patch('engine.extract_waypoints')
@patch('engine.get_weather_for_waypoints')
def test_weather_evaluation_rain(mock_weather, mock_extract, mock_osrm, mock_route_geometry):
    """Test that 5mm rain triggers a rain warning."""
    mock_osrm.return_value = {"geometry": mock_route_geometry}
    mock_extract.return_value = [(-6.3, 107.3)]
    mock_weather.return_value = [
        {"temp": 25.0, "precip": 5.0, "time": datetime.now().isoformat()}
    ]
    
    route = process_route((-6.3, 107.3), (-6.31, 107.31), precip_threshold=0.0)
    
    assert route.status == "rain_warning"
    assert any("Precipitation of 5.0mm" in reason for reason in route.warning_reasons)

@patch('engine.get_osrm_route')
@patch('engine.extract_waypoints')
@patch('engine.get_weather_for_waypoints')
def test_weather_evaluation_heat(mock_weather, mock_extract, mock_osrm, mock_route_geometry):
    """Test that 38C temperature triggers a heat warning."""
    mock_osrm.return_value = {"geometry": mock_route_geometry}
    mock_extract.return_value = [(-6.3, 107.3)]
    mock_weather.return_value = [
        {"temp": 38.0, "precip": 0.0, "time": datetime.now().isoformat()}
    ]
    
    route = process_route((-6.3, 107.3), (-6.31, 107.31), temp_threshold=35.0)
    
    assert route.status == "heat_warning"
    assert any("Temperature of 38.0°C" in reason for reason in route.warning_reasons)

@patch('engine.get_osrm_route')
@patch('engine.extract_waypoints')
@patch('engine.get_weather_for_waypoints')
def test_weather_evaluation_combined(mock_weather, mock_extract, mock_osrm, mock_route_geometry):
    """Test that both high rain and high heat trigger a combined warning."""
    mock_osrm.return_value = {"geometry": mock_route_geometry}
    mock_extract.return_value = [(-6.3, 107.3)]
    mock_weather.return_value = [
        {"temp": 40.0, "precip": 10.0, "time": datetime.now().isoformat()}
    ]
    
    route = process_route((-6.3, 107.3), (-6.31, 107.31), precip_threshold=0.0, temp_threshold=35.0)
    
    assert route.status == "rain_and_heat_warning"
    assert len(route.warning_reasons) >= 2

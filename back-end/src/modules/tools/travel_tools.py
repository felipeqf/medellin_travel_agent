from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool

from src.modules.tools.geocoding import GeocodingService
from src.modules.tools.routing import RoutingService
from src.modules.tools.weather import WeatherService
from src.modules.tools.planner import TravelPlanner

# Initialize services
geocoding_service = GeocodingService()
routing_service = RoutingService()
weather_service = WeatherService()
planner = TravelPlanner()

def _resolve_location(place_name: str, city: str = "Medellin") -> Optional[Dict[str, Any]]:
    """
    Helper to resolve a place name to coordinates using Fuzzy Search (Cache) + GraphHopper API.
    """
    key_for_cache = place_name.strip()
    # Clean up potential city suffix for better cache matching
    if key_for_cache.endswith(f", {city}, Colombia"):
        key_for_cache = key_for_cache.replace(f", {city}, Colombia", "")
    elif key_for_cache.endswith(f", {city}"):
        key_for_cache = key_for_cache.replace(f", {city}", "")

    # 1. Try Fuzzy Search in Cache
    match = geocoding_service.fuzzy_search(key_for_cache)
    if match:
        matched_key = match[0]
        return geocoding_service.get_from_cache(matched_key)
    
    # 2. Fallback to API
    full_address = f"{place_name}, {city}, Colombia"
    result = geocoding_service.geocode_address(full_address)
    
    if "error" in result:
        return None
        
    return result

class GetWeatherForecast(BaseModel):
    """Gets the weather forecast (temperature and description) for a specific city."""
    city_name: str = Field(..., description="Name of the city (e.g., 'Medellin').")

@tool(args_schema=GetWeatherForecast)
def get_weather_forecast_tool(city_name: str) -> Dict[str, Any]:
    """
    Gets the weather forecast (temperature and description) for a specific city.
    """
    return weather_service.get_forecast(city_name)

class GetTravelTime(BaseModel):
    """Gets the estimated travel time and distance between two locations."""
    origin: str = Field(..., description="Starting point (e.g., 'Provenza').")
    destination: str = Field(..., description="Arrival point (e.g., 'Jardin Botanico').")
    travel_mode: str = Field(..., description="Travel mode: 'car', 'bike', or 'foot'.")

@tool(args_schema=GetTravelTime)
def get_travel_time_tool(origin: str, destination: str, travel_mode: str) -> Dict[str, Any]:
    """
    Gets the estimated travel time and distance between two points.
    automatically resolves place names to coordinates.
    """
    # Resolve Origin
    origin_data = _resolve_location(origin)
    if not origin_data:
        return {"error": f"Could not find location: {origin}"}
    
    # Resolve Destination
    dest_data = _resolve_location(destination)
    if not dest_data:
        return {"error": f"Could not find location: {destination}"}
        
    return routing_service.get_travel_time(origin_data['coords'], dest_data['coords'], travel_mode)

class GetGoogleMapsURL(BaseModel):
    """Generates a Google Maps URL for a route with multiple stops."""
    places: List[str] = Field(..., description="List of places in order (Origin -> Stop 1 -> ... -> Destination).")
    travel_mode: str = Field(..., description="Travel mode: 'car', 'bike', or 'foot'.")

@tool(args_schema=GetGoogleMapsURL)
def get_google_maps_url_tool(places: List[str], travel_mode: str) -> Dict[str, str]:
    """
    Generates a Google Maps URL for a route with multiple stops.
    Automatically resolves place names to coordinates.
    """
    coords_list = []
    resolved_names = []
    
    for place in places:
        data = _resolve_location(place)
        if not data:
            return {"error": f"Could not find location: {place}"}
        coords_list.append(data['coords'])
        resolved_names.append(data['location_name'])
        
    url = planner.generate_google_maps_url(coords_list, travel_mode)

    # Convert coords_list (strings) to list of [lat, lon] floats for the UI map
    parsed_coordinates = []
    for c_str in coords_list:
        try:
            parts = c_str.split(',')
            if len(parts) == 2:
                parsed_coordinates.append([float(parts[0].strip()), float(parts[1].strip())])
        except (ValueError, AttributeError):
            continue
    
    return {
        "url": url,
        "resolved_route": " -> ".join(resolved_names),
        "coordinates": parsed_coordinates,
        "travel_mode": travel_mode
    }
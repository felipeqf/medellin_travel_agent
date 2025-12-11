import json
import urllib.parse
from typing import List
from pydantic import BaseModel, Field
from src.modules.tools.geocoding import GeocodingService
from src.modules.tools.routing import RoutingService
from src.modules.tools.weather import WeatherService

class ItineraryPlannerInput(BaseModel):
    """
    Input schema for the main travel planning function.
    The agent must break down the user's request into this structure.
    """
    places: List[str] = Field(description="**(LIST OF PLACES): Contains all the points of interest provided by the user. If the user only mentions one place (e.g., 'Comuna 13') and does not provide an explicit starting point, the list must contain only that place and the agent MUST NOT infer an origin. If the user provides an origin and one or more destinations, the list must follow the order: [Origin, Destination 1, Destination 2, ...].", min_length=1)
    travel_mode: str = Field(..., description="Travel mode for all routes: 'car', 'bike', or 'foot'.")
    city: str = Field(default="Medellin", description="Main city for the weather query.")

class TravelPlanner:
    def __init__(self):
        self.geocoding_service = GeocodingService()
        self.routing_service = RoutingService()
        self.weather_service = WeatherService()

    def generate_google_maps_url(self, coords: List[str], travel_mode: str) -> str:
        """
        Generates a Google Maps URL for a route with multiple stops using COORDINATES.
        """
        if not coords or len(coords) < 2:
            return ""

        google_mode = {
            'car': 'driving',
            'bike': 'bicycling',
            'foot': 'walking'
        }.get(travel_mode, 'driving')
        
        origin = coords[0]
        destination = coords[-1]
        waypoints = coords[1:-1]
        
        waypoints_param = ""
        if waypoints:
            waypoints_str = "|".join(waypoints)
            waypoints_encoded = urllib.parse.quote(waypoints_str) 
            waypoints_param = f"&waypoints={waypoints_encoded}"

        origin_encoded = urllib.parse.quote(origin)
        destination_encoded = urllib.parse.quote(destination)

        url = (
            f"https://www.google.com/maps/dir/?api=1"
            f"&origin={origin_encoded}"
            f"&destination={destination_encoded}"
            f"{waypoints_param}"
            f"&travelmode={google_mode}"
        )

        return url

    def plan_itinerary(self, places: List[str], travel_mode: str, city: str = "Medellin") -> str:
        """
        High-level function that orchestrates the travel plan.
        """
        geocoded_stops = []
        
        for place_name in places:
            geocode_result = None
            
            key_for_cache = place_name.strip()
            if key_for_cache.endswith(f", {city}, Colombia"):
                key_for_cache = key_for_cache.replace(f", {city}, Colombia", "")
            elif key_for_cache.endswith(f", {city}"):
                key_for_cache = key_for_cache.replace(f", {city}", "")        

            # Priority 1: Fuzzy Search in Cache
            match = self.geocoding_service.fuzzy_search(key_for_cache)
            
            if match:
                matched_key = match[0]
                similarity_score = match[1]
                geocode_result = self.geocoding_service.get_from_cache(matched_key)
                
            # Priority 2: GraphHopper API Tool
            else:
                full_address = f"{place_name}, {city}, Colombia" 
                geocode_result = self.geocoding_service.geocode_address(full_address) 
            
            # Error Handling
            if geocode_result is None or "error" in geocode_result:
                error_message = geocode_result.get('error', 'Resultado de geocodificación no definido.') if geocode_result else 'Resultado no definido'
                return json.dumps({"status": "error", "message": f"Fallo al geocodificar {place_name}: {error_message}"}, indent=2, ensure_ascii=False)

            coords = geocode_result.get('coords', 'N/A')
            
            geocoded_stops.append(geocode_result)
            
        route_segments = []
        
        for i in range(len(geocoded_stops) - 1):
            origin = geocoded_stops[i]['coords']
            destination = geocoded_stops[i+1]['coords']
            
            route_result = self.routing_service.get_travel_time(origin, destination, travel_mode)
            
            if "error" in route_result:
                return json.dumps({"status": "error", "message": f"Failed to calculate route from {geocoded_stops[i]['location_name']} to {geocoded_stops[i+1]['location_name']}: {route_result['error']}"}, indent=2, ensure_ascii=False)
            
            route_result['segment'] = f"{geocoded_stops[i]['location_name']} -> {geocoded_stops[i+1]['location_name']}"
            route_segments.append(route_result)

        # --- STEP 3: WEATHER QUERY ---
        weather_info = self.weather_service.get_forecast(city)
        
        if "error" in weather_info:
            weather_info = {"city": city, "status": "Error", "message": weather_info['error']}

        precise_coords = [stop['coords'] for stop in geocoded_stops]
        maps_url = self.generate_google_maps_url(precise_coords, travel_mode) 
            
        final_plan = {
            "status": "success",
            "plan_summary": {
                "stops": [stop['location_name'] for stop in geocoded_stops],
                "total_distance_km": sum(seg['distance_km'] for seg in route_segments),
                "total_travel_time_min": sum(seg['time_min'] for seg in route_segments),
                "mode": travel_mode
            },
            "itinerary_segments": route_segments,
            "weather_data": weather_info,
            "google_maps_url": maps_url
        }
        
        return json.dumps(final_plan, indent=2, ensure_ascii=False)

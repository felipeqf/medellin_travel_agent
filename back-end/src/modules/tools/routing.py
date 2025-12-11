import requests
from typing import Dict, Any
from pydantic import BaseModel, Field
from src.config.config import Config
from src.config.logs import logger

# URLs
GRAPHHOPPER_BASE_URL = "https://graphhopper.com/api/1/route"

class GetTravelTime(BaseModel):
    """Gets the estimated travel time and distance between two points."""
    origin: str = Field(..., description="Starting point. Must be a 'lat,lng' coordinate or a validated address.")
    destination: str = Field(..., description="Arrival point. Must be a 'lat,lng' coordinate or a validated address.")
    travel_mode: str = Field(..., description="Travel mode: 'car', 'bike', or 'foot'.")

class RoutingService:
    def __init__(self):
        self.config = Config()

    def get_travel_time(self, origin: str, destination: str, travel_mode: str) -> Dict[str, Any]:
        """
        Calculate travel time and distance between two points using GraphHopper API.
        """
        if not self.config.GRAPHHOPPER_API_KEY:
            return {"error": "GRAPHHOPPER_API_KEY not configured."}

        params = {
            "point": [origin, destination],
            "vehicle": travel_mode.lower(),
            "key": self.config.GRAPHHOPPER_API_KEY,
            "locale": "en"
        }
        
        try:
            response = requests.get(GRAPHHOPPER_BASE_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if not data.get('paths'):
                error_details = data.get('message', 'Route not found.')
                return {"error": f"Could not calculate route. Detail: {error_details}"}

            path = data['paths'][0]
            time_min = round(path['time'] / 60000)  # From milliseconds to minutes
            distance_km = round(path['distance'] / 1000, 1)  # From meters to kilometers
            
            return {
                "origin_coords": origin,
                "destination_coords": destination,
                "mode": travel_mode,
                "distance_km": distance_km,
                "time_min": time_min
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"Connection to GraphHopper failed: {e}")
            return {"error": f"Connection to GraphHopper failed. Detail: {str(e)}"}
        except Exception as e:
            logger.error(f"Internal route error: {e}")
            return {"error": f"Internal route error: {str(e)}"}


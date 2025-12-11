import os
import json
import requests
from typing import Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field
from thefuzz import process
from src.config.config import Config
from src.config.logs import logger

# URLs
GRAPHHOPPER_GEOCODE_URL = "https://graphhopper.com/api/1/geocode"

class GeocodeAddress(BaseModel):
    """Converts a human-readable place name to its geographical coordinates (latitude, longitude)."""
    location: str = Field(..., description="The name of the place in Medellín.")

class GeocodingService:
    def __init__(self):
        self.config = Config()
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.cache_file = os.path.join(self.base_dir, 'medellin_coords_cache.json')
        self.coords_cache = {}
        self._load_coords_cache()

    def _load_coords_cache(self):
        """Loads the static coordinates cache from the JSON file."""
        
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    self.coords_cache = json.load(f)
            except json.JSONDecodeError as e:
                logger.error(f"🚨 ERROR FATAL: Fallo al decodificar JSON. Revise la sintaxis de '{self.cache_file}'. Detalle: {e}")
                self.coords_cache = {}
            except Exception as e:
                logger.error(f"🚨 Error al cargar el cache estático '{self.cache_file}': {e}")
                self.coords_cache = {}
        else:
            logger.error("🚨 ERROR FATAL: Archivo JSON NO ENCONTRADO en esta ruta.")

    def fuzzy_search(self, place_name: str, score_cutoff: int = 85) -> Optional[Tuple[str, int]]:
        """Performs a fuzzy search in the coordinates cache."""
        if not self.coords_cache:
            logger.warning("   -> DEBUG FUZZY: Cache is empty.")
            return None

        cache_keys = list(self.coords_cache.keys())
        
        match = process.extractOne(place_name, cache_keys, score_cutoff=score_cutoff)
        return match

    def get_from_cache(self, key: str) -> Optional[Dict[str, Any]]:
        """Retrieves data from cache if key exists."""
        data = self.coords_cache.get(key)
        if data:
            return {
                "location_name": data["name"],
                "coords": data["coords"],
                "lat": float(data["coords"].split(',')[0]),
                "lon": float(data["coords"].split(',')[1])
            }
        return None

    def geocode_address(self, address: str) -> Dict[str, Any]:
        """
        Find coordinates for an address using the GraphHopper Geocoding API.
        """
        if not self.config.GRAPHHOPPER_API_KEY:
            return {"error": "GRAPHHOPPER_API_KEY not set for GraphHopper Geocoding."}

        params = {
            "q": address,
            "key": self.config.GRAPHHOPPER_API_KEY,
            "locale": "en",
            "point": "6.244338,-75.573553", # Medellín/Antioquia bounding bias
            "limit": 1
        }

        try:
            response = requests.get(GRAPHHOPPER_GEOCODE_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            if not data.get('hits'):
                return {"error": f"GraphHopper Geocoding no encontró coordenadas para: {address}"}

            hit = data['hits'][0]
            
            return {
                "location_name": hit.get('name', address),
                "coords": f"{hit['point']['lat']},{hit['point']['lng']}",
                "lat": hit['point']['lat'],
                "lon": hit['point']['lng']
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"Error de conexión o API con GraphHopper Geocoding: {e}")
            return {"error": f"Error de conexión o API con GraphHopper Geocoding. Detalle: {str(e)}"}
        except Exception as e:
            logger.error(f"Error interno en la geocodificación de GraphHopper: {e}")
            return {"error": f"Error interno en la geocodificación de GraphHopper: {str(e)}"}


import requests
from typing import Dict, Any
from pydantic import BaseModel, Field
from src.config.config import Config
from src.config.logs import logger

# URLs
OPENWEATHER_BASE_URL = "http://api.openweathermap.org/data/2.5/weather"

class GetWeatherForecast(BaseModel):
    """Gets the weather forecast (temperature and description) for a specific city."""
    city_name: str = Field(..., description="Name of the city (e.g., 'Medellin').")

class WeatherService:
    def __init__(self):
        self.config = Config()

    def get_forecast(self, city_name: str) -> Dict[str, Any]:
        """
        Gets the weather forecast for a specific city.
        """
        if not self.config.OPENWEATHER_API_KEY:
            return {"error": "OPENWEATHER_API_KEY not configured."}

        params = {
            "q": f"{city_name}, CO",
            "appid": self.config.OPENWEATHER_API_KEY,
            "units": "metric",
            "lang": "en"
        }
        
        try:
            response = requests.get(OPENWEATHER_BASE_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            temp_celsius = data['main']['temp']
            description = data['weather'][0]['description'].capitalize()
            humidity = data['main']['humidity']

            return {
                "city": city_name,
                "status": description,
                "temp_celsius": temp_celsius,
                "humidity_percent": humidity
            }

        except requests.exceptions.RequestException as e:
            if response.status_code == 404:
                 return {"error": f"City not found ('{city_name}')."}
            logger.error(f"Connection to OpenWeatherMap failed: {e}")
            return {"error": f"Connection to OpenWeatherMap failed. Detail: {str(e)}"}
        except Exception as e:
            logger.error(f"Internal weather error: {e}")
            return {"error": f"Internal weather error: {str(e)}"}


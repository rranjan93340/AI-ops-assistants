import httpx
from typing import Dict, Any
from tools.base_tool import BaseTool, ToolParameter
from config.settings import settings

class WeatherTool(BaseTool):
    """Tool for getting weather information"""
    
    def __init__(self):
        self.base_url = "http://api.weatherapi.com/v1"
        self.api_key = settings.weather_api_key
    
    @property
    def name(self) -> str:
        return "weather"
    
    @property
    def description(self) -> str:
        return "Get current weather information for a city"
    
    @property
    def parameters(self) -> Dict[str, ToolParameter]:
        return {
            "city": ToolParameter(
                name="city",
                description="City name for weather forecast",
                required=True,
                type="string"
            ),
            "days": ToolParameter(
                name="days",
                description="Number of forecast days (1-3)",
                required=False,
                type="integer"
            )
        }
    
    async def execute(self, **kwargs) -> Dict[str, Any]:
        self.validate_parameters(**kwargs)
        
        city = kwargs["city"]
        days = kwargs.get("days", 1)
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/current.json",
                params={
                    "key": self.api_key,
                    "q": city,
                    "aqi": "no"
                },
                timeout=30.0
            )
            response.raise_for_status()
            data = response.json()
            
            current = data.get("current", {})
            location = data.get("location", {})
            
            return {
                "location": {
                    "name": location.get("name", ""),
                    "region": location.get("region", ""),
                    "country": location.get("country", ""),
                    "lat": location.get("lat", 0),
                    "lon": location.get("lon", 0)
                },
                "current": {
                    "temp_c": current.get("temp_c", 0),
                    "temp_f": current.get("temp_f", 0),
                    "condition": current.get("condition", {}).get("text", ""),
                    "humidity": current.get("humidity", 0),
                    "wind_kph": current.get("wind_kph", 0),
                    "wind_dir": current.get("wind_dir", ""),
                    "feelslike_c": current.get("feelslike_c", 0),
                    "feelslike_f": current.get("feelslike_f", 0),
                    "last_updated": current.get("last_updated", "")
                }
            }
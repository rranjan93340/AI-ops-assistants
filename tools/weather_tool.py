import httpx
from typing import Dict, Any
from tools.base_tool import BaseTool, ToolParameter
from config.settings import settings

class WeatherTool(BaseTool):
    """Simple tool to get weather for a city using Visual Crossing API"""
    
    def __init__(self):
        self.api_key = settings.weather_api_key
        self.base_url = "https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline"
    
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
                description="City name (e.g., London, New York)",
                required=True,
                type="string"
            )
        }
    
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Get weather for a city"""
        city = kwargs["city"].strip()
        
        if not self.api_key:
            return {
                "error": "Weather API key not configured",
                "city": city,
                "temperature": "N/A",
                "condition": "API key missing"
            }
        
        try:
            # URL encode the city
            import urllib.parse
            encoded_city = urllib.parse.quote(city)
            
            # Build the API URL
            url = f"{self.base_url}/{encoded_city}"
            params = {
                "key": self.api_key,
                "unitGroup": "metric",
                "contentType": "json"
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=10.0)
                
                if response.status_code != 200:
                    return {
                        "error": f"API error: {response.status_code}",
                        "city": city,
                        "response": response.text[:200]
                    }
                
                data = response.json()
                
                # Extract current conditions
                current = data.get('currentConditions', {})
                if not current and data.get('days'):
                    current = data['days'][0]  # Use today's forecast if no current conditions
                
                # Format the response
                result = {
                    "city": data.get('resolvedAddress', city),
                    "temperature": current.get('temp', 'N/A'),
                    "condition": current.get('conditions', 'Unknown'),
                    "humidity": current.get('humidity', 'N/A'),
                    "wind_speed": current.get('windspeed', 'N/A'),
                    "feels_like": current.get('feelslike', current.get('temp', 'N/A')),
                    "provider": "Visual Crossing"
                }
                
                return result
                
        except Exception as e:
            return {
                "error": str(e),
                "city": city,
                "temperature": "Error",
                "condition": "Failed to fetch"
            }
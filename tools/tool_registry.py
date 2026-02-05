from typing import Dict, Any, Optional
from tools.base_tool import BaseTool
from tools.github_tool import GitHubTool
from tools.weather_tool import WeatherTool

class ToolRegistry:
    """Registry for managing available tools"""
    
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._register_default_tools()
    
    def _register_default_tools(self):
        """Register default tools"""
        self.register(GitHubTool())
        self.register(WeatherTool())
    
    def register(self, tool: BaseTool):
        """Register a new tool"""
        self._tools[tool.name] = tool
    
    def get_tool(self, name: str) -> Optional[BaseTool]:
        """Get tool by name"""
        return self._tools.get(name)
    
    def list_tools(self) -> Dict[str, Dict[str, Any]]:
        """List all available tools with their specifications"""
        tools_info = {}
        for name, tool in self._tools.items():
            tools_info[name] = {
                "description": tool.description,
                "parameters": {
                    param_name: {
                        "description": param_spec.description,
                        "required": param_spec.required,
                        "type": param_spec.type
                    }
                    for param_name, param_spec in tool.parameters.items()
                }
            }
        return tools_info
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool with given parameters"""
        tool = self.get_tool(tool_name)
        if not tool:
            raise ValueError(f"Tool not found: {tool_name}")
        
        return await tool.execute(**parameters)

# Global tool registry instance
tool_registry = ToolRegistry()
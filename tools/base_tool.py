from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from pydantic import BaseModel

class ToolParameter(BaseModel):
    name: str
    description: str
    required: bool = True
    type: str = "string"

class BaseTool(ABC):
    """Base class for all tools"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Tool name"""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Tool description"""
        pass
    
    @property
    @abstractmethod
    def parameters(self) -> Dict[str, ToolParameter]:
        """Tool parameters"""
        pass
    
    @abstractmethod
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Execute the tool with given parameters"""
        pass
    
    def validate_parameters(self, **kwargs) -> bool:
        """Validate input parameters"""
        for param_name, param_spec in self.parameters.items():
            if param_spec.required and param_name not in kwargs:
                raise ValueError(f"Missing required parameter: {param_name}")
            
            if param_name in kwargs:
                # Basic type checking
                expected_type = param_spec.type
                actual_value = kwargs[param_name]
                
                if expected_type == "string" and not isinstance(actual_value, str):
                    raise ValueError(f"Parameter {param_name} must be a string")
                elif expected_type == "integer" and not isinstance(actual_value, int):
                    raise ValueError(f"Parameter {param_name} must be an integer")
                elif expected_type == "boolean" and not isinstance(actual_value, bool):
                    raise ValueError(f"Parameter {param_name} must be a boolean")
        
        return True
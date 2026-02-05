import json
from typing import Dict, Any, List
from schemas.models import ExecutionPlan, Step, ToolType
from llm.llm_client import LLMClient
from tools.tool_registry import tool_registry

class PlannerAgent:
    """Agent responsible for planning execution steps"""
    
    def __init__(self):
        self.llm = LLMClient()
        
    async def create_plan(self, task: str) -> ExecutionPlan:
        """Create execution plan from natural language task"""
        
        # Get available tools information
        tools_info = tool_registry.list_tools()
        
        system_prompt = """You are an AI Operations Planner. Your job is to break down tasks into 
        executable steps using available tools. Be precise and logical in your planning.
        
        Available tools:
        {tools_info}
        
        Output must be a valid JSON with the following structure:
        {{
            "steps": [
                {{
                    "id": 1,
                    "description": "Step description",
                    "tool": "tool_name",
                    "parameters": {{"param1": "value1"}}
                }}
            ],
            "expected_output": {{
                "key1": "description of expected value",
                "key2": "description of expected value"
            }}
        }}
        
        Make sure each step uses exactly one tool and includes all required parameters.
        Keep steps simple and focused."""
        
        user_prompt = f"""Create an execution plan for this task: {task}
        
        Provide a step-by-step plan using the available tools. Each step should be independent and 
        contribute to completing the overall task."""
        
        # Format tools info for prompt
        tools_str = json.dumps(tools_info, indent=2)
        system_prompt = system_prompt.format(tools_info=tools_str)
        
        # Define output schema
        output_schema = {
            "type": "object",
            "properties": {
                "steps": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "integer"},
                            "description": {"type": "string"},
                            "tool": {"type": "string"},
                            "parameters": {"type": "object"}
                        },
                        "required": ["id", "description", "tool", "parameters"]
                    }
                },
                "expected_output": {
                    "type": "object",
                    "additionalProperties": {"type": "string"}
                }
            },
            "required": ["steps", "expected_output"]
        }
        
        # Get plan from LLM
        try:
            plan_data = await self.llm.generate_structured(
                prompt=user_prompt,
                system_prompt=system_prompt,
                output_schema=output_schema
            )
            
            # Convert to ExecutionPlan object
            steps = []
            for step_data in plan_data.get("steps", []):
                try:
                    tool_type = ToolType(step_data["tool"])
                except ValueError:
                    # If tool type is not in enum, use a default
                    tool_type = ToolType.GITHUB if step_data["tool"] == "github" else ToolType.WEATHER
                
                step = Step(
                    id=step_data["id"],
                    description=step_data["description"],
                    tool=tool_type,
                    parameters=step_data.get("parameters", {})
                )
                steps.append(step)
            
            return ExecutionPlan(
                task=task,
                steps=steps,
                expected_output=plan_data.get("expected_output", {})
            )
            
        except Exception as e:
            raise Exception(f"Planning failed: {str(e)}")
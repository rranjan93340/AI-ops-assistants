import json
import logging
from typing import Dict, Any, List, Optional
from schemas.models import ExecutionPlan, Step, ToolType
from llm.llm_client import LLMClient
from tools.tool_registry import tool_registry

# Setup logging
logger = logging.getLogger(__name__)

class PlannerAgent:
    """Agent responsible for planning execution steps"""
    
    def __init__(self):
        self.llm = LLMClient()
        
    async def create_plan(self, task: str) -> ExecutionPlan:
        """Create execution plan from natural language task"""
        logger.info(f"Creating plan for task: {task}")
        
        try:
            # First try to use LLM for planning
            plan = await self._create_llm_plan(task)
            return plan
        except Exception as e:
            logger.error(f"LLM planning failed: {str(e)}")
            # Fallback to rule-based planning
            logger.info("Falling back to rule-based planning...")
            return await self._create_fallback_plan(task)
    
    async def _create_llm_plan(self, task: str) -> ExecutionPlan:
        """Create plan using LLM"""
        # Get available tools information
        tools_info = tool_registry.list_tools()
        logger.debug(f"Available tools: {list(tools_info.keys())}")
        
        # Create a VERY simple system prompt
        system_prompt = """You are a task planner. Convert user requests into simple steps using these tools:
        - github: Search repositories (needs: action="search_repos", query, per_page)
        - weather: Get weather (needs: city)
        
        Output JSON with "steps" array and "expected_output" object.
        Each step has: id, description, tool, parameters."""
        
        # Create an extremely simple user prompt
        user_prompt = f"""Task: {task}

Create a plan. Use only these tools: github, weather.
For weather: always use "city" parameter.
For github: use action="search_repos", query parameter.

Example for "weather in London and python repos":
{{
  "steps": [
    {{"id": 1, "description": "Get London weather", "tool": "weather", "parameters": {{"city": "London"}}}},
    {{"id": 2, "description": "Find python repositories", "tool": "github", "parameters": {{"action": "search_repos", "query": "python", "per_page": 5}}}}
  ],
  "expected_output": {{"weather": "London weather", "repositories": "Python repos"}}
}}

Now create plan for: {task}"""
        
        # Define a VERY simple output schema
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
                    "type": "object"
                }
            },
            "required": ["steps", "expected_output"]
        }
        
        # Get plan from LLM with timeout
        import asyncio
        try:
            plan_data = await asyncio.wait_for(
                self.llm.generate_structured(
                    prompt=user_prompt,
                    system_prompt=system_prompt,
                    output_schema=output_schema
                ),
                timeout=30.0
            )
        except asyncio.TimeoutError:
            raise Exception("LLM timeout after 30 seconds")
        
        logger.info(f"LLM returned plan with {len(plan_data.get('steps', []))} steps")
        
        # Convert to ExecutionPlan object
        steps = []
        for step_data in plan_data.get("steps", []):
            try:
                tool_name = step_data.get("tool", "").lower()
                
                # Map tool name to ToolType enum
                if tool_name == "github":
                    tool_type = ToolType.GITHUB
                elif tool_name == "weather":
                    tool_type = ToolType.WEATHER
                else:
                    logger.warning(f"Unknown tool '{tool_name}', skipping step")
                    continue
                
                # Ensure required parameters exist
                parameters = step_data.get("parameters", {})
                
                # Add defaults for weather
                if tool_type == ToolType.WEATHER and "city" not in parameters:
                    # Try to extract city from description
                    desc = step_data.get("description", "").lower()
                    city = self._extract_city_from_description(desc)
                    if city:
                        parameters["city"] = city
                    else:
                        parameters["city"] = "London"  # Default
                
                # Add defaults for github
                if tool_type == ToolType.GITHUB:
                    if "action" not in parameters:
                        parameters["action"] = "search_repos"
                    if "query" not in parameters:
                        # Try to extract from description
                        desc = step_data.get("description", "").lower()
                        if "python" in desc:
                            parameters["query"] = "python"
                        elif "javascript" in desc:
                            parameters["query"] = "javascript"
                        elif "java" in desc:
                            parameters["query"] = "java"
                        else:
                            parameters["query"] = "open source"
                    if "per_page" not in parameters:
                        parameters["per_page"] = 5
                
                step = Step(
                    id=step_data.get("id", len(steps) + 1),
                    description=step_data.get("description", f"Step {len(steps) + 1}"),
                    tool=tool_type,
                    parameters=parameters
                )
                steps.append(step)
                
            except Exception as e:
                logger.error(f"Error creating step: {e}")
                continue
        
        if not steps:
            raise ValueError("No valid steps created from LLM plan")
        
        plan = ExecutionPlan(
            task=task,
            steps=steps,
            expected_output=plan_data.get("expected_output", {})
        )
        
        return plan
    
    async def _create_fallback_plan(self, task: str) -> ExecutionPlan:
        """Create a simple rule-based plan when LLM fails"""
        logger.info(f"Creating fallback plan for: {task}")
        
        task_lower = task.lower()
        steps = []
        
        # Rule 1: Check for weather requests
        weather_cities = self._extract_cities_from_task(task)
        
        for city in weather_cities[:2]:  # Limit to 2 weather queries
            steps.append(Step(
                id=len(steps) + 1,
                description=f"Get weather in {city}",
                tool=ToolType.WEATHER,
                parameters={"city": city}
            ))
        
        # Rule 2: Check for repository/search requests
        if any(keyword in task_lower for keyword in ['repo', 'github', 'code', 'project', 'library']):
            # Determine search query
            query = "python"  # Default
            
            if "javascript" in task_lower:
                query = "javascript"
            elif "java" in task_lower:
                query = "java"
            elif "ai" in task_lower or "machine learning" in task_lower:
                query = "machine learning"
            elif "web" in task_lower:
                query = "web development"
            
            steps.append(Step(
                id=len(steps) + 1,
                description=f"Search for {query} repositories",
                tool=ToolType.GITHUB,
                parameters={
                    "action": "search_repos",
                    "query": query,
                    "per_page": 5,
                    "sort": "stars"
                }
            ))
        
        # Rule 3: If no specific requests found, create a default plan
        if not steps:
            steps.append(Step(
                id=1,
                description="Get weather in London",
                tool=ToolType.WEATHER,
                parameters={"city": "London"}
            ))
            steps.append(Step(
                id=2,
                description="Search for Python repositories",
                tool=ToolType.GITHUB,
                parameters={
                    "action": "search_repos",
                    "query": "python",
                    "per_page": 5,
                    "sort": "stars"
                }
            ))
        
        # Create expected output based on steps
        expected_output = {}
        for step in steps:
            if step.tool == ToolType.WEATHER:
                city = step.parameters.get("city", "unknown")
                expected_output[f"weather_{city.lower()}"] = f"Weather in {city}"
            elif step.tool == ToolType.GITHUB:
                query = step.parameters.get("query", "repositories")
                expected_output["repositories"] = f"List of {query} repositories"
        
        return ExecutionPlan(
            task=task,
            steps=steps,
            expected_output=expected_output
        )
    
    def _extract_cities_from_task(self, task: str) -> List[str]:
        """Extract city names from task text"""
        common_cities = [
            "london", "new york", "tokyo", "paris", "berlin", 
            "mumbai", "sydney", "toronto", "moscow", "beijing",
            "delhi", "dubai", "singapore", "seoul", "istanbul",
            "rio de janeiro", "cairo", "los angeles", "chicago", "miami"
        ]
        
        found_cities = []
        task_lower = task.lower()
        
        for city in common_cities:
            if city in task_lower:
                found_cities.append(city.title())
        
        # Also check for patterns like "weather in X"
        import re
        weather_pattern = r'weather\s+(?:in|at|for)\s+([a-zA-Z\s]+)'
        matches = re.findall(weather_pattern, task_lower, re.IGNORECASE)
        for match in matches:
            city = match.strip()
            if city and len(city) > 2:  # Basic validation
                found_cities.append(city.title())
        
        return list(set(found_cities))  # Remove duplicates
    
    def _extract_city_from_description(self, description: str) -> Optional[str]:
        """Extract city name from step description"""
        common_cities = [
            "london", "new york", "tokyo", "paris", "berlin", 
            "mumbai", "sydney", "toronto", "moscow", "beijing"
        ]
        
        desc_lower = description.lower()
        for city in common_cities:
            if city in desc_lower:
                return city.title()
        
        return None
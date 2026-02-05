import asyncio
from typing import Dict, Any, List
from tenacity import retry, stop_after_attempt, wait_exponential
from schemas.models import Step, StepStatus, ExecutionPlan
from tools.tool_registry import tool_registry

class ExecutorAgent:
    """Agent responsible for executing planned steps"""
    
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def execute_step(self, step: Step) -> Step:
        """Execute a single step"""
        step.status = StepStatus.RUNNING
        
        try:
            tool_name = step.tool.value
            result = await tool_registry.execute_tool(tool_name, step.parameters)
            
            step.result = result
            step.status = StepStatus.COMPLETED
            return step
            
        except Exception as e:
            step.status = StepStatus.FAILED
            step.error = str(e)
            raise
    
    async def execute_plan(self, plan: ExecutionPlan) -> List[Dict[str, Any]]:
        """Execute all steps in the plan"""
        results = []
        
        for step in plan.steps:
            print(f"Executing step {step.id}: {step.description}")
            
            try:
                executed_step = await self.execute_step(step)
                results.append({
                    "step_id": executed_step.id,
                    "description": executed_step.description,
                    "status": executed_step.status.value,
                    "result": executed_step.result,
                    "error": executed_step.error
                })
                
                # Small delay between steps to avoid rate limiting
                await asyncio.sleep(0.5)
                
            except Exception as e:
                print(f"Step {step.id} failed: {str(e)}")
                results.append({
                    "step_id": step.id,
                    "description": step.description,
                    "status": StepStatus.FAILED.value,
                    "result": None,
                    "error": str(e)
                })
                # Continue with next step even if one fails
        
        return results
import json
from typing import Dict, Any, List
from schemas.models import ExecutionPlan
from llm.llm_client import LLMClient

class VerifierAgent:
    """Agent responsible for verifying and formatting results"""
    
    def __init__(self):
        self.llm = LLMClient()
    
    async def verify_and_format(self, plan: ExecutionPlan, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Verify results and format final output"""
        
        # Filter successful results
        successful_results = [r for r in results if r["status"] == "completed"]
        
        if not successful_results:
            return {
                "status": "failed",
                "message": "No steps completed successfully",
                "errors": [r["error"] for r in results if r.get("error")]
            }
        
        # Prepare context for verification
        context = {
            "task": plan.task,
            "expected_output": plan.expected_output,
            "results": successful_results
        }
        
        system_prompt = """You are an AI Operations Verifier. Your job is to:
        1. Check if the execution results match the expected output
        2. Combine results from multiple steps into a coherent final answer
        3. Format the output according to the expected structure
        4. Identify any missing or inconsistent data
        
        Be thorough and precise. If data is missing, note it in the verification_notes.
        Always output valid JSON."""
        
        user_prompt = f"""Verify and format the results for this task:
        
        Task: {plan.task}
        
        Expected output structure: {json.dumps(plan.expected_output, indent=2)}
        
        Execution results: {json.dumps(successful_results, indent=2)}
        
        Provide a final answer that combines all relevant information from the results.
        Include a verification status and any notes about data quality."""
        
        output_schema = {
            "type": "object",
            "properties": {
                "verification_status": {
                    "type": "string",
                    "enum": ["complete", "partial", "incomplete"]
                },
                "verification_notes": {
                    "type": "array",
                    "items": {"type": "string"}
                },
                "final_output": {
                    "type": "object",
                    "additionalProperties": True
                }
            },
            "required": ["verification_status", "verification_notes", "final_output"]
        }
        
        try:
            verification_result = await self.llm.generate_structured(
                prompt=user_prompt,
                system_prompt=system_prompt,
                output_schema=output_schema
            )
            
            # Add execution metadata
            final_output = {
                "verification": {
                    "status": verification_result["verification_status"],
                    "notes": verification_result["verification_notes"],
                    "steps_completed": len(successful_results),
                    "steps_total": len(plan.steps)
                },
                "data": verification_result["final_output"]
            }
            
            return final_output
            
        except Exception as e:
            # Fallback: combine results manually
            print(f"Verification failed, using fallback: {str(e)}")
            return self._fallback_format(results)
    
    def _fallback_format(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Fallback formatting when LLM verification fails"""
        data = {}
        
        for result in results:
            if result["status"] == "completed" and result["result"]:
                # Try to extract key information
                step_data = result["result"]
                
                # Determine data type from step description
                desc_lower = result["description"].lower()
                
                if "weather" in desc_lower or "temperature" in desc_lower:
                    data["weather"] = step_data
                elif "github" in desc_lower or "repo" in desc_lower or "code" in desc_lower:
                    if "repositories" not in data:
                        data["repositories"] = []
                    if "repositories" in step_data:
                        data["repositories"].extend(step_data["repositories"])
                    else:
                        data["repositories"].append(step_data)
                else:
                    # Generic fallback
                    data[f"step_{result['step_id']}"] = step_data
        
        return {
            "verification": {
                "status": "partial",
                "notes": ["LLM verification failed, using fallback formatting"],
                "steps_completed": len([r for r in results if r["status"] == "completed"]),
                "steps_total": len(results)
            },
            "data": data
        }
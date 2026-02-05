from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import time
from typing import Dict, Any

from schemas.models import TaskRequest, TaskResponse
from agents.planner import PlannerAgent
from agents.executor import ExecutorAgent
from agents.verifier import VerifierAgent
from config.settings import settings

app = FastAPI(title="AI Operations Assistant", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize agents
planner = PlannerAgent()
executor = ExecutorAgent(max_retries=settings.max_retries)
verifier = VerifierAgent()

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "AI Operations Assistant",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "POST /execute": "Execute a natural language task",
            "GET /tools": "List available tools",
            "GET /health": "Health check"
        }
    }

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy"}

@app.get("/tools")
async def list_tools():
    """List available tools"""
    from tools.tool_registry import tool_registry
    return tool_registry.list_tools()

@app.post("/execute", response_model=TaskResponse)
async def execute_task(request: TaskRequest) -> TaskResponse:
    """Execute a natural language task"""
    start_time = time.time()
    
    try:
        print(f"Received task: {request.task}")
        
        # 1. Planning phase
        print("Planning...")
        plan = await planner.create_plan(request.task)
        print(f"Created plan with {len(plan.steps)} steps")
        
        # 2. Execution phase
        print("Executing...")
        results = await executor.execute_plan(plan)
        
        # 3. Verification phase
        print("Verifying...")
        final_output = await verifier.verify_and_format(plan, results)
        
        execution_time = time.time() - start_time
        
        return TaskResponse(
            status="success",
            result=final_output,
            steps_executed=len([r for r in results if r["status"] == "completed"]),
            errors=[r["error"] for r in results if r.get("error")],
            execution_time=execution_time
        )
        
    except Exception as e:
        execution_time = time.time() - start_time
        raise HTTPException(
            status_code=500,
            detail={
                "status": "error",
                "message": str(e),
                "execution_time": execution_time
            }
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)
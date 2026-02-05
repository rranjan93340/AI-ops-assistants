from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from enum import Enum

class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class ToolType(str, Enum):
    GITHUB = "github"
    WEATHER = "weather"
    HTTP_GET = "http_get"
    HTTP_POST = "http_post"

class Step(BaseModel):
    id: int
    description: str
    tool: ToolType
    parameters: Dict[str, Any]
    status: StepStatus = StepStatus.PENDING
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class ExecutionPlan(BaseModel):
    task: str
    steps: List[Step]
    expected_output: Dict[str, Any]

class ExecutionResult(BaseModel):
    plan: ExecutionPlan
    results: List[Dict[str, Any]]
    final_output: Dict[str, Any]
    status: str
    errors: List[str] = []

class TaskRequest(BaseModel):
    task: str = Field(..., description="Natural language task to execute")
    max_steps: Optional[int] = Field(10, description="Maximum number of steps to execute")

class TaskResponse(BaseModel):
    status: str
    result: Dict[str, Any]
    steps_executed: int
    errors: List[str] = []
    execution_time: Optional[float] = None
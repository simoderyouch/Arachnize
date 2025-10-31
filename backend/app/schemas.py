from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class WorkflowStatus(str, Enum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class ExecutionStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class PhaseStatus(str, Enum):
    CREATED = "CREATED"
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


# Enhanced Response Schemas
class ApiResponse(BaseModel):
    """Base API response with enhanced status information"""
    success: bool = True
    message: str = "Operation completed successfully"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    data: Optional[Any] = None
    errors: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class PaginatedResponse(ApiResponse):
    """Paginated response schema"""
    pagination: Dict[str, Any] = Field(
        default_factory=lambda: {
            "page": 1,
            "limit": 50,
            "total": 0,
            "pages": 0,
            "has_next": False,
            "has_prev": False
        }
    )


# Workflow schemas
class WorkflowBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Workflow name")
    description: Optional[str] = Field(None, max_length=500, description="Workflow description")
    definition: str = Field(default="", description="Workflow definition JSON")

class WorkflowCreate(WorkflowBase):
    user_id: Optional[str] = None

class WorkflowUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    definition: Optional[str] = None
    status: Optional[WorkflowStatus] = None

class WorkflowResponse(WorkflowBase):
    id: str
    user_id: str
    status: WorkflowStatus
    created_at: datetime
    updated_at: Optional[datetime]
    last_run_at: Optional[datetime]
    last_run_status: Optional[ExecutionStatus]
    last_run_id: Optional[str]
    execution_count: Optional[int] = 0
    success_rate: Optional[float] = 0.0

    class Config:
        from_attributes = True


# Execution schemas
class WorkflowExecutionCreate(BaseModel):
    workflow_id: str
    user_id: str
    trigger: str = Field(..., description="Execution trigger (MANUAL, API)")

class ExecutionPhaseResponse(BaseModel):
    id: str
    workflow_execution_id: str
    user_id: str
    status: PhaseStatus
    number: int
    node: str
    name: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    inputs: Optional[str]
    outputs: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class WorkflowExecutionResponse(BaseModel):
    id: str
    workflow_id: str
    user_id: str
    trigger: str
    status: ExecutionStatus
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[float] = None
    phases: Optional[List[ExecutionPhaseResponse]] = None
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


# Enhanced Execution Response with detailed status
class DetailedExecutionResponse(ApiResponse):
    execution: WorkflowExecutionResponse
    phases: List[ExecutionPhaseResponse]
    logs: Optional[List[Dict[str, Any]]] = None
    performance_metrics: Optional[Dict[str, Any]] = None


# Credential schemas
class CredentialBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    value: str = Field(..., min_length=1)

class CredentialCreate(CredentialBase):
    user_id: str

class CredentialResponse(BaseModel):
    id: str
    user_id: str
    name: str
    created_at: datetime
    last_used_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Analytics schemas
class AnalyticsPeriod(BaseModel):
    period: str
    start_date: datetime
    end_date: datetime

class ExecutionStats(BaseModel):
    total_executions: int
    successful_executions: int
    failed_executions: int
    success_rate: float
    average_duration: float
    total_duration: float

class WorkflowStats(BaseModel):
    total_workflows: int
    published_workflows: int
    draft_workflows: int
    scheduled_workflows: int
    most_active_workflow: Optional[str] = None

class AnalyticsResponse(ApiResponse):
    period: AnalyticsPeriod
    execution_stats: ExecutionStats
    workflow_stats: WorkflowStats
    trends: Optional[Dict[str, Any]] = None


# Error schemas
class ErrorDetail(BaseModel):
    field: Optional[str] = None
    message: str
    code: Optional[str] = None

class ErrorResponse(BaseModel):
    success: bool = False
    message: str = "An error occurred"
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    errors: List[ErrorDetail]
    request_id: Optional[str] = None
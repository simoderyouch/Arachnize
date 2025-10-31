from fastapi import APIRouter, Depends, HTTPException, Header, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
import json
import logging

logger = logging.getLogger(__name__)

from ..database import get_db
from ..models import WorkflowExecution, Workflow, ExecutionPhase, ExecutionLog
from ..schemas import (
    WorkflowExecutionResponse, 
    ApiResponse, 
    DetailedExecutionResponse,
    ExecutionPhaseResponse,
    ErrorResponse,
    ErrorDetail
)
from ..services.execution_service import ExecutionService
from ..dependencies import get_execution_service, get_redis_service, get_auth_service
from ..services.auth_service import AuthService
from ..services.redis_service import RedisService
from ..job_queue import JobPriority
from ..auth import get_current_user_id

router = APIRouter()

@router.get("/execute", response_model=ApiResponse)
async def execute_workflow_by_id_with_redis(
    workflowId: str,
    authorization: Optional[str] = Header(None),
    execution_service: ExecutionService = Depends(get_execution_service),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Execute workflow by ID using Redis background jobs
    This endpoint queues workflows for Redis background job execution
    """
    try:
        if not auth_service.verify_api_secret(authorization):
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    message="Unauthorized",
                    errors=[ErrorDetail(message="Invalid or missing API secret", code="UNAUTHORIZED")]
                ).model_dump()
            )
        
        # Use Redis background job execution
        job_id = execution_service.execute_workflow_async(
            workflow_id=workflowId,
            user_id="api_system",
            trigger="API",
            priority=JobPriority.NORMAL
        )
        
        return ApiResponse(
            success=True,
            message="Workflow execution queued",
            data={"status": "queued", "execution_id": job_id},
            metadata={
                "workflow_id": workflowId,
                "execution_id": job_id,
                "trigger": "API",
                "execution_type": "redis_background_job",
                "queued_at": datetime.utcnow().isoformat()
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                message="Failed to queue workflow execution",
                errors=[ErrorDetail(message=str(e), code="WORKFLOW_EXECUTION_QUEUE_FAILED")]
            ).model_dump()
        )

@router.get("/{execution_id}/status", response_model=ApiResponse)
async def get_execution_status(
    execution_id: str,
    execution_service: ExecutionService = Depends(get_execution_service)
):
    """Get real-time execution status with Redis job information"""
    try:
        status_info = execution_service.get_execution_status(execution_id)
        
        if status_info.get("status") == "NOT_FOUND":
            raise HTTPException(
                status_code=404,
                detail=ErrorResponse(
                    message="Execution not found",
                    errors=[ErrorDetail(message=f"Execution with ID {execution_id} does not exist", code="EXECUTION_NOT_FOUND")]
                ).model_dump()
            )
        
        if status_info.get("status") == "ERROR":
            raise HTTPException(
                status_code=500,
                detail=ErrorResponse(
                    message="Failed to get execution status",
                    errors=[ErrorDetail(message=status_info.get("message", "Unknown error"), code="STATUS_RETRIEVAL_FAILED")]
                ).model_dump()
            )
        
        return ApiResponse(
            success=True,
            message="Execution status retrieved successfully",
            data=status_info,
            metadata={
                "execution_id": execution_id,
                "has_job_info": "job_id" in status_info
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                message="Failed to retrieve execution status",
                errors=[ErrorDetail(message=str(e), code="STATUS_RETRIEVAL_FAILED")]
            ).model_dump()
        )

@router.get("/{execution_id}/progress", response_model=ApiResponse)
async def get_execution_progress(
    execution_id: str,
    execution_service: ExecutionService = Depends(get_execution_service)
):
    """Get detailed execution progress with phases"""
    try:
        progress_info = execution_service.get_execution_progress(execution_id)
        
        if progress_info.get("status") == "NOT_FOUND":
            raise HTTPException(
                status_code=404,
                detail=ErrorResponse(
                    message="Execution not found",
                    errors=[ErrorDetail(message=f"Execution with ID {execution_id} does not exist", code="EXECUTION_NOT_FOUND")]
                ).model_dump()
            )
        
        if progress_info.get("status") == "ERROR":
            raise HTTPException(
                status_code=500,
                detail=ErrorResponse(
                    message="Failed to get execution progress",
                    errors=[ErrorDetail(message=progress_info.get("message", "Unknown error"), code="PROGRESS_RETRIEVAL_FAILED")]
                ).model_dump()
            )
        
        return ApiResponse(
            success=True,
            message="Execution progress retrieved successfully",
            data=progress_info,
            metadata={
                "execution_id": execution_id,
                "total_phases": progress_info.get("total_phases", 0),
                "progress_percentage": progress_info.get("progress_percentage", 0)
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                message="Failed to retrieve execution progress",
                errors=[ErrorDetail(message=str(e), code="PROGRESS_RETRIEVAL_FAILED")]
            ).model_dump()
        )

@router.get("/{execution_id}", response_model=ApiResponse)
async def get_execution(
    execution_id: str,
    execution_service: ExecutionService = Depends(get_execution_service)
):
    """Get execution details"""
    try:
        execution = execution_service.get_execution(execution_id)
        if not execution:
            raise HTTPException(
                status_code=404,
                detail=ErrorResponse(
                    message="Execution not found",
                    errors=[ErrorDetail(message=f"Execution with ID {execution_id} does not exist", code="EXECUTION_NOT_FOUND")]
                ).model_dump()
            )
        
        return ApiResponse(
            success=True,
            message="Execution retrieved successfully",
            data=execution,
            metadata={
                "execution_id": execution_id,
                "status": execution.status,
                "workflow_id": execution.workflow_id,
                "trigger": execution.trigger
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                message="Failed to retrieve execution",
                errors=[ErrorDetail(message=str(e), code="EXECUTION_RETRIEVAL_FAILED")]
            ).model_dump()
        )

@router.get("/{execution_id}/phases")
async def get_execution_with_phases(
    execution_id: str,
    db: Session = Depends(get_db)
):
    """Get execution with phases for detailed view"""
    
    execution_service = ExecutionService(db)
    execution = execution_service.get_execution(execution_id)
    if not execution:
        logger.error(f"Backend - Execution {execution_id} not found")
        raise HTTPException(status_code=404, detail="Execution not found")
    
    phases = db.query(ExecutionPhase).filter(
        ExecutionPhase.workflow_execution_id == execution_id
    ).order_by(ExecutionPhase.number).all()
    
    execution_data = execution.model_dump()
    execution_data["phases"] = [ExecutionPhaseResponse.model_validate(phase).model_dump() for phase in phases]

    return execution_data

@router.get("/{execution_id}/logs")
async def get_execution_logs(
    execution_id: str,
    db: Session = Depends(get_db)
):
    """Get logs for an execution via phase join"""
    logs = (
        db.query(ExecutionLog)
        .join(ExecutionPhase, ExecutionLog.execution_phase_id == ExecutionPhase.id)
        .filter(ExecutionPhase.workflow_execution_id == execution_id)
        .order_by(ExecutionLog.timestamp.desc())
        .all()
    )
    return logs

@router.get("/phases/{phase_id}")
async def get_phase_details(
    phase_id: str,
    db: Session = Depends(get_db)
):
    """Get details for a specific phase"""
    phase = db.query(ExecutionPhase).filter(ExecutionPhase.id == phase_id).first()
    if not phase:
        raise HTTPException(status_code=404, detail="Phase not found")
    return phase

@router.post("/{execution_id}/stop")
async def stop_execution(
    execution_id: str,
    db: Session = Depends(get_db)
):
    """Stop a running execution"""
    execution_service = ExecutionService(db)
    execution = execution_service.get_execution(execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    # Update execution status to stopped
    execution.status = "FAILED"  # or "STOPPED" if you add this status
    execution.completed_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Execution stopped successfully"}

@router.get("/workflow/{workflow_id}", response_model=List[WorkflowExecutionResponse])
async def get_workflow_executions(
    workflow_id: str,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get executions for a workflow"""
    execution_service = ExecutionService(db)
    return execution_service.get_workflow_executions(workflow_id, skip, limit)

@router.post("/workflow/{workflow_id}/execute-async", response_model=ApiResponse)
async def execute_workflow_async(
    workflow_id: str,
    priority: JobPriority = JobPriority.NORMAL,
    execution_service: ExecutionService = Depends(get_execution_service),
    user_id: str = Depends(get_current_user_id)
):
    """Execute workflow asynchronously using Redis job queue"""
    try:
        result = execution_service.execute_workflow_async(
            workflow_id=workflow_id,
            user_id=user_id,
            trigger="MANUAL",
            priority=priority
        )
        
        return ApiResponse(
            success=True,
            message="Workflow execution queued successfully",
            data={
                "workflow_id": workflow_id,
                "execution_id": result["execution_id"],
                "status": result["status"],
                "priority": priority.value
            },
            metadata={
                "queued_at": datetime.utcnow().isoformat(),
                "execution_type": "async"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                message="Failed to queue workflow execution",
                errors=[ErrorDetail(message=str(e), code="WORKFLOW_EXECUTION_QUEUE_FAILED")]
            ).model_dump()
        )

@router.get("/queue/stats", response_model=ApiResponse)
async def get_queue_stats(redis_service: RedisService = Depends(get_redis_service)):
    """Get Redis job queue statistics"""
    try:
        stats = redis_service.get_queue_stats()
        
        return ApiResponse(
            success=True,
            message="Queue statistics retrieved successfully",
            data=stats,
            metadata={
                "retrieved_at": datetime.utcnow().isoformat(),
                "total_jobs": sum(stats.values())
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                message="Failed to get queue statistics",
                errors=[ErrorDetail(message=str(e), code="QUEUE_STATS_FAILED")]
            ).model_dump()
        )

@router.post("/{execution_id}/cancel", response_model=ApiResponse)
async def cancel_execution(
    execution_id: str,
    execution_service: ExecutionService = Depends(get_execution_service),
    redis_service: RedisService = Depends(get_redis_service),
    user_id: str = Depends(get_current_user_id)
):
    """Cancel a running execution"""
    try:
        # Get execution to find job ID
        execution = execution_service.get_execution(execution_id)
        if not execution:
            raise HTTPException(
                status_code=404,
                detail=ErrorResponse(
                    message="Execution not found",
                    errors=[ErrorDetail(message=f"Execution {execution_id} not found", code="EXECUTION_NOT_FOUND")]
                ).model_dump()
            )
        
        # Unified ID: job_id == execution_id
        job_id = execution_id
        if job_id:
            success = redis_service.cancel_job(job_id)
            if not success:
                raise HTTPException(
                    status_code=400,
                    detail=ErrorResponse(
                        message="Failed to cancel job",
                        errors=[ErrorDetail(message="Job may not exist or cannot be cancelled", code="JOB_CANCEL_FAILED")]
                    ).model_dump()
                )
        
        # Update execution status
        db_execution = execution_service.db.query(WorkflowExecution).filter(WorkflowExecution.id == execution_id).first()
        if db_execution:
            db_execution.status = "CANCELLED"
            db_execution.completed_at = datetime.utcnow()
            execution_service.db.commit()
        
        return ApiResponse(
            success=True,
            message="Execution cancelled successfully",
            data={"execution_id": execution_id},
            metadata={
                "cancelled_at": datetime.utcnow().isoformat()
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                message="Failed to cancel execution",
                errors=[ErrorDetail(message=str(e), code="EXECUTION_CANCEL_FAILED")]
            ).model_dump()
        )
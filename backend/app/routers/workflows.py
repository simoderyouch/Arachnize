from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from ..database import get_db
from ..models import Workflow, WorkflowExecution
from ..schemas import (
    WorkflowCreate, 
    WorkflowUpdate, 
    WorkflowResponse,
    WorkflowExecutionCreate,
    WorkflowExecutionResponse
)
from ..services.workflow_service import WorkflowService
from ..services.execution_service import ExecutionService
from ..auth import get_current_user_id

router = APIRouter()

@router.post("/", response_model=WorkflowResponse)
async def create_workflow(
    workflow: WorkflowCreate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Create a new workflow"""
    workflow.user_id = user_id
    service = WorkflowService(db)
    return service.create_workflow(workflow)


@router.get("/", response_model=List[WorkflowResponse])
async def get_workflows(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Get workflows for a user"""
    service = WorkflowService(db)
    return service.get_user_workflows(user_id, skip, limit)

@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific workflow"""
    service = WorkflowService(db)
    workflow = service.get_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow

@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: str,
    workflow_update: WorkflowUpdate,
    db: Session = Depends(get_db)
):
    """Update a workflow"""
    service = WorkflowService(db)
    workflow = service.update_workflow(workflow_id, workflow_update)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow

@router.delete("/{workflow_id}")
async def delete_workflow(
    workflow_id: str,
    db: Session = Depends(get_db)
):
    """Delete a workflow"""
    service = WorkflowService(db)
    success = service.delete_workflow(workflow_id)
    if not success:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return {"message": "Workflow deleted successfully"}



@router.post("/{workflow_id}/execute", response_model=WorkflowExecutionResponse)
async def execute_workflow(
    workflow_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Execute a workflow immediately"""
    execution_service = ExecutionService(db)
    
    # Use the async execution method that queues the job in Redis
    execution_id = execution_service.execute_workflow_async(
        workflow_id=workflow_id,
        user_id=user_id,
        trigger="MANUAL"
    )
    
    # Get the execution details to return
    execution = execution_service.get_execution(execution_id)
    
    return execution

@router.post("/{workflow_id}/duplicate", response_model=WorkflowResponse)
async def duplicate_workflow(
    workflow_id: str,
    duplicate_data: dict,
    db: Session = Depends(get_db)
):
    """Duplicate a workflow"""
    service = WorkflowService(db)
    
    original = service.get_workflow(workflow_id)
    if not original:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    duplicate_create = WorkflowCreate(
        name=duplicate_data.get("name", f"{original.name} (Copy)"),
        description=duplicate_data.get("description", original.description),
        definition=original.definition,
        user_id=duplicate_data.get("user_id", original.user_id)
    )
    
    return service.create_workflow(duplicate_create)

@router.post("/{workflow_id}/publish")
async def publish_workflow(
    workflow_id: str,
    db: Session = Depends(get_db)
):
    """Publish a workflow"""
    service = WorkflowService(db)
    workflow = service.update_workflow(workflow_id, WorkflowUpdate(status="PUBLISHED"))
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return {"message": "Workflow published successfully"}



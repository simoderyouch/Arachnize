import asyncio
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
import uuid
import logging

from ..models import (
    Workflow, 
    WorkflowExecution, 
    ExecutionPhase, 
    ExecutionLog
)
from ..schemas import WorkflowExecutionCreate, WorkflowExecutionResponse
from ..executor.workflow_executor import WorkflowExecutor
from app.services.redis_service import redis_service
from app.job_queue import JobPriority

logger = logging.getLogger(__name__)

class ExecutionService:
    def __init__(self, db: Session):
        self.db = db

    def create_execution(self, execution_data: WorkflowExecutionCreate) -> WorkflowExecutionResponse:
        """Create a new workflow execution"""
        workflow = self.db.query(Workflow).filter(Workflow.id == execution_data.workflow_id).first()
        if not workflow:
            raise ValueError("Workflow not found")

        db_execution = WorkflowExecution(
            id=str(uuid.uuid4()),
            workflow_id=execution_data.workflow_id,
            user_id=execution_data.user_id,
            trigger=execution_data.trigger,
            status="PENDING",
            definition=workflow.definition
        )
        
        self.db.add(db_execution)
        self.db.commit()
        self.db.refresh(db_execution)

        self._create_execution_phases(db_execution, workflow)
        
        return WorkflowExecutionResponse.model_validate(db_execution)

    def _create_execution_phases(self, execution: WorkflowExecution, workflow: Workflow):
        """Create execution phases from workflow execution plan"""
        logger.info(f"Creating execution phases for workflow {workflow.id}")
        logger.info(f"Workflow has execution_plan: {workflow.execution_plan is not None}")
        logger.info(f"Workflow has definition: {workflow.definition is not None}")
        
        if not workflow.execution_plan:
            logger.info(f"No execution plan found for workflow {workflow.id}, generating phases from definition")
            try:
                if workflow.definition:
                    # Parse the workflow definition to create phases
                    definition = json.loads(workflow.definition) if isinstance(workflow.definition, str) else workflow.definition
                    nodes = definition.get('nodes', [])
                    edges = definition.get('edges', [])
                    
                    logger.info(f"Found {len(nodes)} nodes in workflow definition")
                    
                    if nodes:
                        for i, node in enumerate(nodes):
                            phase_id = str(uuid.uuid4())
                            node_data = node.get('data', {})
                            node_type = node_data.get('type', 'Unknown Task')
                            
                            db_phase = ExecutionPhase(
                                id=phase_id,
                                workflow_execution_id=execution.id,
                                user_id=execution.user_id,
                                status="CREATED",
                                number=i + 1,
                                node=json.dumps(node),
                                name=node_type
                            )
                            self.db.add(db_phase)
                            logger.info(f"Created phase {i+1}: {node_type}")
                        
                        self.db.commit()
                        logger.info(f"Created {len(nodes)} execution phases for workflow {workflow.id}")
                    else:
                        phase_id = str(uuid.uuid4())
                        db_phase = ExecutionPhase(
                            id=phase_id,
                            workflow_execution_id=execution.id,
                            user_id=execution.user_id,
                            status="CREATED",
                            number=1,
                            node=json.dumps({"type": "workflow_execution", "data": {"name": "Execute Workflow"}}),
                            name="Execute Workflow"
                        )
                        self.db.add(db_phase)
                        self.db.commit()
                        logger.info(f"Created default execution phase for workflow {workflow.id}")
                else:
                    logger.warning(f"No workflow definition found for workflow {workflow.id}")
            except Exception as e:
                logger.error(f"Error creating execution phases from definition: {e}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
            return
            
        try:
            execution_plan = json.loads(workflow.execution_plan)
            logger.info(f"Using execution plan with {len(execution_plan)} phases")
            
            for phase in execution_plan:
                phase_number = phase.get("phase", 0)
                nodes = phase.get("nodes", [])
                
                for node in nodes:
                    phase_id = str(uuid.uuid4())
                    
                    db_phase = ExecutionPhase(
                        id=phase_id,
                        workflow_execution_id=execution.id,
                        user_id=execution.user_id,
                        status="CREATED",
                        number=phase_number,
                        node=json.dumps(node),
                        name=node.get("data", {}).get("type", "Unknown Task")
                    )
                    
                    self.db.add(db_phase)
                    logger.info(f"Created execution plan phase {phase_number}: {db_phase.name}")
            
            self.db.commit()
            logger.info(f"Created execution phases from execution plan for workflow {workflow.id}")
        except Exception as e:
            logger.error(f"Error creating phases from execution plan: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")

    def get_execution(self, execution_id: str) -> Optional[WorkflowExecutionResponse]:
        """Get execution by ID"""
        db_execution = self.db.query(WorkflowExecution).filter(WorkflowExecution.id == execution_id).first()
        if not db_execution:
            return None
        return WorkflowExecutionResponse.model_validate(db_execution)

    def get_workflow_executions(self, workflow_id: str, skip: int = 0, limit: int = 50) -> List[WorkflowExecutionResponse]:
        """Get executions for a workflow"""
        db_executions = (
            self.db.query(WorkflowExecution)
            .filter(WorkflowExecution.workflow_id == workflow_id)
            .order_by(WorkflowExecution.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [WorkflowExecutionResponse.model_validate(execution) for execution in db_executions]

    
    def execute_workflow_async(self, workflow_id: str, user_id: str, trigger: str = "MANUAL", priority: JobPriority = JobPriority.NORMAL) -> str:
        """
        Execute workflow asynchronously using Redis job queue
        
        This method provides:
        - Redis background job processing via TaskProcessor
        - Real-time status updates via Redis pub/sub
        - Proper job queue management with priorities
        - Enhanced logging and error handling
        
        Flow: execute_workflow_async() → Redis Queue → TaskProcessor → WorkflowExecutor → Redis pub/sub → WebSocket
        """
        try:
            

            execution_data = WorkflowExecutionCreate(
                workflow_id=workflow_id,
                user_id=user_id,
                trigger=trigger
            )
            
            execution = self.create_execution(execution_data)
            
            job_id = redis_service.enqueue_workflow_execution(
                workflow_id=workflow_id,
                user_id=user_id,
                trigger=trigger,
                priority=priority,
                execution_id=execution.id  
            )
            
            # Store job ID in execution for tracking
            execution_dict = execution.model_dump()
            execution_dict["job_id"] = job_id
            execution_dict["status"] = "QUEUED"
            
            # Convert datetime objects to ISO strings for JSON serialization (recursive)
            def convert_datetimes(obj):
                if isinstance(obj, dict):
                    return {k: convert_datetimes(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_datetimes(item) for item in obj]
                elif isinstance(obj, datetime):
                    return obj.isoformat()
                elif hasattr(obj, 'isoformat'):  
                    return obj.isoformat()
                else:
                    return obj
            
            execution_dict = convert_datetimes(execution_dict)
            
            db_execution = self.db.query(WorkflowExecution).filter(WorkflowExecution.id == execution.id).first()
            if db_execution:
                db_execution.definition = json.dumps(execution_dict)
                self.db.commit()
            
            logger.info(f"Execution {execution.id} created with job ID {job_id}")
            
            logger.info(f"Workflow {workflow_id} execution queued with job ID {job_id}")
            result = {
                "job_id": job_id,
                "execution_id": str(execution.id),
                "status": "QUEUED"
            }
            return result
            
        except Exception as e:
            logger.error(f"Failed to queue workflow execution: {e}")
            raise
    
    def get_execution_status(self, execution_id: str) -> Dict[str, Any]:
        """Get real-time execution status"""
        try:
            execution = self.get_execution(execution_id)
            if not execution:
                return {"status": "NOT_FOUND", "message": "Execution not found"}
            
            job_id = None
            if hasattr(execution, 'definition') and execution.definition:
                try:
                    definition = json.loads(execution.definition) if isinstance(execution.definition, str) else execution.definition
                    job_id = definition.get("job_id")
                except:
                    pass
            
            status_info = {
                "execution_id": execution_id,
                "workflow_id": execution.workflow_id,
                "status": execution.status,
                "created_at": execution.created_at.isoformat() if execution.created_at else None,
                "started_at": execution.started_at.isoformat() if execution.started_at else None,
                "completed_at": execution.completed_at.isoformat() if execution.completed_at else None,
                "job_id": job_id
            }
            
            if job_id:
                try:
                    job = redis_service.get_job(job_id)
                    if job:
                        status_info["job_status"] = job.status.value
                        status_info["job_priority"] = job.priority.value
                        status_info["job_attempts"] = job.attempts
                        if job.error_message:
                            status_info["error_message"] = job.error_message
                except Exception as e:
                    logger.warning(f"Failed to get job status: {e}")
            
            return status_info
            
        except Exception as e:
            logger.error(f"Failed to get execution status: {e}")
            return {"status": "ERROR", "message": str(e)}
    
    def get_execution_progress(self, execution_id: str) -> Dict[str, Any]:
        """Get detailed execution progress with phases"""
        try:
            execution = self.get_execution(execution_id)
            if not execution:
                return {"status": "NOT_FOUND", "message": "Execution not found"}
            
            phases = self.db.query(ExecutionPhase).filter(
                ExecutionPhase.workflow_execution_id == execution_id
            ).order_by(ExecutionPhase.number).all()
            
            progress_info = {
                "execution_id": execution_id,
                "workflow_id": execution.workflow_id,
                "status": execution.status,
                "total_phases": len(phases),
                "completed_phases": len([p for p in phases if p.status == "COMPLETED"]),
                "failed_phases": len([p for p in phases if p.status == "FAILED"]),
                "phases": []
            }
            
            for phase in phases:
                phase_info = {
                    "id": phase.id,
                    "number": phase.number,
                    "name": phase.name,
                    "status": phase.status,
                    "started_at": phase.started_at.isoformat() if phase.started_at else None,
                    "completed_at": phase.completed_at.isoformat() if phase.completed_at else None
                }
                progress_info["phases"].append(phase_info)
            
            # Calculate progress percentage
            if progress_info["total_phases"] > 0:
                progress_info["progress_percentage"] = (progress_info["completed_phases"] / progress_info["total_phases"]) * 100
            else:
                progress_info["progress_percentage"] = 0
            
            return progress_info
            
        except Exception as e:
            logger.error(f"Failed to get execution progress: {e}")
            return {"status": "ERROR", "message": str(e)}

    def update_execution_status(self, execution_id: str, status: str) -> bool:
        """Update the status of a workflow execution"""
        try:
            execution = self.db.query(WorkflowExecution).filter(WorkflowExecution.id == execution_id).first()
            if not execution:
                logger.error(f"Execution {execution_id} not found")
                return False
            
            execution.status = status
            
            # Update timestamps based on status
            if status == "RUNNING" and not execution.started_at:
                execution.started_at = datetime.utcnow()
            elif status in ["COMPLETED", "FAILED", "CANCELED"] and not execution.completed_at:
                execution.completed_at = datetime.utcnow()
            
            self.db.commit()
            logger.info(f"Updated execution {execution_id} status to {status}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update execution {execution_id} status: {e}")
            self.db.rollback()
            return False
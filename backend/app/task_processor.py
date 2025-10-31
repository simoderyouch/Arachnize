"""
Task processor for handling background jobs with monitoring and error handling
"""

import asyncio
import logging
import os
import time
import uuid
import psutil
from typing import Dict, Any, Optional
from datetime import datetime
from app.job_queue import JobQueue, Job, JobStatus, JobPriority
from .executor.workflow_executor import WorkflowExecutor
from .database import get_db
from .models import WorkflowExecution
from .services.monitoring_service import monitoring_service
from .services.error_handling import (
    error_classifier, retry_manager, shutdown_manager,
    RetryConfig, ErrorCategory, CircuitBreaker
)
from .redis_client import redis_client
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class TaskProcessor:
    """Task processor with health monitoring and error handling"""
    
    def __init__(self, queue: JobQueue):
        self.queue = queue
        self.running = False
        self.worker_id = f"worker_{uuid.uuid4().hex[:8]}"
        self.start_time = datetime.utcnow()
        self.jobs_completed = 0
        self.jobs_failed = 0
        self.current_job: Optional[str] = None
        self.redis = None
        
        # Circuit breakers for different components
        self.db_circuit_breaker = CircuitBreaker(failure_threshold=3, reset_timeout=30.0)
        self.redis_circuit_breaker = CircuitBreaker(failure_threshold=5, reset_timeout=60.0)
        
        self.processors = {
            "workflow_execution": self.process_workflow_execution,
            "workflow_cleanup": self.process_workflow_cleanup,
            "data_export": self.process_data_export,
        }
        
        # Register shutdown callback
        shutdown_manager.register_cleanup_callback(self._cleanup_worker)
    

    async def initialize(self):
        """Initialize worker with Redis connection and register health monitoring"""
        self.redis = redis_client.client if redis_client.is_connected() else None
        await monitoring_service.initialize()
        
        await self._register_worker()
        
        logger.info(f"Worker {self.worker_id} initialized")
    

    async def start(self):
        """Start the enhanced task processor with health monitoring"""

        await self.initialize()
        self.running = True
        logger.info(f"Task processor {self.worker_id} started")
        
        # Start heartbeat task
        heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        shutdown_manager.register_task(heartbeat_task)
        
        while self.running and not shutdown_manager.shutdown_event.is_set():
            try:
                # Get job with circuit breaker
                job = await self.redis_circuit_breaker.call(self._get_next_job)
                
                if not job:
                    await asyncio.sleep(1)
                    continue
                
                # Process job with retry logic
                await self._process_job_with_retry(job)
                
            except Exception as e:
                error_info = error_classifier.classify_error(e, {
                    "worker_id": self.worker_id,
                    "component": "task_processor"
                })
                
                logger.error(f"Error in task processor {self.worker_id}: {error_info.error_message}")
                
                # Record error metric
                await monitoring_service.record_metric(
                    "worker_error",
                    1,
                    {"worker_id": self.worker_id, "category": error_info.category.value}
                )
                
                sleep_time = 1 if error_info.severity.value in ["low", "medium"] else 5
                await asyncio.sleep(sleep_time)
    
    async def stop(self):
        """Stop the task processor gracefully"""
        self.running = False
        logger.info(f"Task processor {self.worker_id} stopping...")
        
        await shutdown_manager.shutdown()
        
        logger.info(f"Task processor {self.worker_id} stopped")
    
    async def _get_next_job(self) -> Optional[Job]:
        """Get next job from queue with error handling"""
        try:
            job = self.queue.dequeue()
            return job
        except Exception as e:
            logger.error(f"Error getting job from queue: {e}")
            raise
    
    async def _process_job_with_retry(self, job: Job):
        """Process job with comprehensive error handling and retry logic"""
        self.current_job = job.id
        job_start_time = time.time()
        
        try:
            logger.info(f"Worker {self.worker_id} processing job {job.id} of type {job.job_type}")
            
            await monitoring_service.record_metric(
                "job_started",
                1,
                {"worker_id": self.worker_id, "job_type": job.job_type}
            )
            
            processor = self.processors.get(job.job_type)
            if not processor:
                error_msg = f"No processor found for job type: {job.job_type}"
                logger.error(error_msg)
                self.queue.fail_job(job.id, error_msg)
                self.jobs_failed += 1
                return
            
            # Get retry config based on job type
            retry_config = self._get_retry_config_for_job_type(job.job_type)
            
            # Execute with retry logic
            result = await retry_manager.execute_with_retry(
                processor,
                job,
                retry_config=retry_config,
                context={
                    "worker_id": self.worker_id,
                    "job_id": job.id,
                    "job_type": job.job_type
                }
            )
            
            self.queue.complete_job(job.id, result)
            self.jobs_completed += 1
            
            processing_time = time.time() - job_start_time
            await monitoring_service.record_metric(
                "job_completed",
                1,
                {"worker_id": self.worker_id, "job_type": job.job_type}
            )
            await monitoring_service.record_metric(
                "job_processing_time",
                processing_time,
                {"worker_id": self.worker_id, "job_type": job.job_type}
            )
            
            logger.info(f"Job {job.id} completed successfully in {processing_time:.2f}s")
            
        except Exception as e:
            error_info = error_classifier.classify_error(e, {
                "worker_id": self.worker_id,
                "job_id": job.id,
                "job_type": job.job_type
            })
            
            logger.error(f"Failed to process job {job.id}: {error_info.error_message}")
            
            # Fail job
            self.queue.fail_job(job.id, error_info.error_message)
            self.jobs_failed += 1
            
            # Record failure metrics
            await monitoring_service.record_metric(
                "job_failed",
                1,
                {
                    "worker_id": self.worker_id,
                    "job_type": job.job_type,
                    "error_category": error_info.category.value
                }
            )
            
        finally:
            self.current_job = None
    
    def _get_retry_config_for_job_type(self, job_type: str) -> RetryConfig:
        """Get retry configuration based on job type"""
        retry_configs = {
            "workflow_execution": RetryConfig(max_attempts=2, base_delay_seconds=5.0),
            "workflow_cleanup": RetryConfig(max_attempts=2, base_delay_seconds=2.0),
            "data_export": RetryConfig(max_attempts=3, base_delay_seconds=1.0),
        }
        
        return retry_configs.get(job_type, RetryConfig())
    
    async def _heartbeat_loop(self):
        """Send periodic heartbeat to monitoring system"""
        while self.running and not shutdown_manager.shutdown_event.is_set():
            try:
                await self._send_heartbeat()
                await asyncio.sleep(30)  # Send heartbeat every 30 seconds
            except Exception as e:
                logger.error(f"Error sending heartbeat: {e}")
                await asyncio.sleep(5)
    
    async def _send_heartbeat(self):
        """Send worker heartbeat with current status"""
        if not self.redis:
            return
        
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            memory_usage_mb = memory_info.rss / (1024 * 1024)
            cpu_usage_percent = process.cpu_percent()
            
            uptime_seconds = int((datetime.utcnow() - self.start_time).total_seconds())
            
            heartbeat_data = {
                "timestamp": datetime.utcnow().isoformat(),
                "current_job": self.current_job or "",
                "jobs_completed": str(self.jobs_completed),
                "jobs_failed": str(self.jobs_failed),
                "uptime_seconds": str(uptime_seconds),
                "memory_usage_mb": str(memory_usage_mb),
                "cpu_usage_percent": str(cpu_usage_percent),
                "status": "active" if self.current_job else "idle"
            }
            
            # Store heartbeat in Redis
            self.redis.hset(
                f"worker:{self.worker_id}:heartbeat",
                mapping=heartbeat_data
            )
            
            # Set expiration for heartbeat (5 minutes)
            self.redis.expire(f"worker:{self.worker_id}:heartbeat", 300)
            
        except Exception as e:
            logger.error(f"Error sending heartbeat: {e}")
    

    async def _register_worker(self):
        """Register worker in the system"""

        if not self.redis:
            return
        
        try:
            worker_info = {
                "worker_id": self.worker_id,
                "started_at": self.start_time.isoformat(),
                "pid": str(os.getpid()),
                "hostname": os.uname().nodename
            }
            
            self.redis.hset(
                f"worker:{self.worker_id}:info",
                mapping=worker_info
            )
            
            self.redis.sadd("active_workers", self.worker_id)
            
        except Exception as e:
            logger.error(f"Error registering worker: {e}")


    async def _cleanup_worker(self):
        """Cleanup worker resources"""
        if not self.redis:
            return
        
        try:
            # Remove from active workers
            self.redis.srem("active_workers", self.worker_id)
            
            # Clean up worker data
            self.redis.delete(f"worker:{self.worker_id}:heartbeat")
            self.redis.delete(f"worker:{self.worker_id}:info")
            
            logger.info(f"Worker {self.worker_id} cleanup completed")
            
        except Exception as e:
            logger.error(f"Error cleaning up worker: {e}")
    
    async def get_worker_stats(self) -> Dict[str, Any]:
        """Get current worker statistics"""
        uptime_seconds = int((datetime.utcnow() - self.start_time).total_seconds())
        
        # Get process stats
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            memory_usage_mb = memory_info.rss / (1024 * 1024)
            cpu_usage_percent = process.cpu_percent()
        except:
            memory_usage_mb = 0
            cpu_usage_percent = 0
        
        return {
            "worker_id": self.worker_id,
            "uptime_seconds": uptime_seconds,
            "jobs_completed": self.jobs_completed,
            "jobs_failed": self.jobs_failed,
            "current_job": self.current_job,
            "memory_usage_mb": memory_usage_mb,
            "cpu_usage_percent": cpu_usage_percent,
            "status": "active" if self.current_job else "idle"
        }
    

    async def process_workflow_execution(self, job: Job) -> Dict[str, Any]:
        """Process workflow execution job with enhanced error handling"""
        try:
            workflow_id = job.payload.get("workflow_id")
            user_id = job.payload.get("user_id")
            trigger = job.payload.get("trigger", "MANUAL")
            execution_id = job.payload.get("execution_id")
            
            if not workflow_id or not user_id:
                raise ValueError("Missing workflow_id or user_id in job payload")
            
            if not execution_id:
                raise ValueError("Missing execution_id in job payload")
            
            # Execute with database circuit breaker
            async def execute_workflow():
                db = next(get_db())
                try:
                    from .services.execution_service import ExecutionService
                    execution_service = ExecutionService(db)
                    
                    execution = execution_service.get_execution(execution_id)
                    if not execution:
                        raise ValueError(f"Execution {execution_id} not found")
                    
                    result = await self._execute_workflow_with_progress(execution_service, execution.id)
                    
                    return {
                        "execution_id": execution.id,
                        "status": "completed",
                        "result": result
                    }
                finally:
                    db.close()
            
            return await self.db_circuit_breaker.call(execute_workflow)
                
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            
            # Try to update execution status to failed
            try:
                execution_id = job.payload.get("execution_id")
                if execution_id:
                    db = next(get_db())
                    try:
                        from .services.execution_service import ExecutionService
                        execution_service = ExecutionService(db)
                        execution = execution_service.get_execution(execution_id)
                        if execution:
                            execution_service.update_execution_status(execution_id, "FAILED")
                    except Exception as update_error:
                        logger.error(f"Failed to update execution status: {update_error}")
                    finally:
                        db.close()
            except Exception as cleanup_error:
                logger.error(f"Error during execution cleanup: {cleanup_error}")
            
            raise
    
    async def _execute_workflow_with_progress(self, execution_service, execution_id: str) -> Dict[str, Any]:
        """Execute workflow with real-time progress updates"""
        try:
            execution = execution_service.get_execution(execution_id)
            if not execution:
                raise ValueError(f"Execution {execution_id} not found")
            
            db = execution_service.db
            from .models import WorkflowExecution, Workflow
            db_execution = db.query(WorkflowExecution).filter(WorkflowExecution.id == execution_id).first()
            if not db_execution:
                raise ValueError(f"Database execution {execution_id} not found")
            
            workflow = db.query(Workflow).filter(Workflow.id == execution.workflow_id).first()
            if not workflow:
                raise ValueError(f"Workflow {execution.workflow_id} not found")
            
            from .models import ExecutionPhase
            phases = db.query(ExecutionPhase).filter(
                ExecutionPhase.workflow_execution_id == execution_id
            ).order_by(ExecutionPhase.number).all()
            
            if not phases:
                logger.info(f"No phases found for execution {execution_id}, creating from workflow definition")
                execution_service._create_execution_phases(db_execution, workflow)

                phases = db.query(ExecutionPhase).filter(
                    ExecutionPhase.workflow_execution_id == execution_id
                ).order_by(ExecutionPhase.number).all()
                logger.info(f"Created {len(phases)} phases for execution {execution_id}")
            
            logger.info(f"About to create WorkflowExecutor for execution {execution_id}")
            executor = WorkflowExecutor(db)
            
            logger.info(f"Setting execution {execution_id} status to RUNNING")
            db_execution.status = "RUNNING"
            db_execution.started_at = datetime.utcnow()
            db.commit()
            
            logger.info(f"About to execute workflow with {len(phases)} phases")
            
            result = await executor.execute_workflow(db_execution, phases)
            logger.info(f"Workflow execution completed with result: {result}")
            
            if result is False:
                logger.error(f"Workflow execution failed for execution {execution_id}")
                db_execution.status = "FAILED"
                db_execution.completed_at = datetime.utcnow()
                db.commit()
                return {"status": "failed", "error": "Workflow execution failed"}
            else:
                logger.info(f"Workflow execution succeeded for execution {execution_id}")
                db_execution.status = "COMPLETED"
                db_execution.completed_at = datetime.utcnow()
                db.commit()
                return result
            
        except Exception as e:
            logger.error(f"Workflow execution with progress failed: {e}")
            try:
                db_execution.status = "FAILED"
                db_execution.completed_at = datetime.utcnow()
                db.commit()
            except Exception as db_error:
                logger.error(f"Failed to update execution status: {db_error}")
            raise
    
    async def process_workflow_cleanup(self, job: Job) -> Dict[str, Any]:
        """Process workflow cleanup job with error handling"""
        try:
            days_old = job.payload.get("days_old", 30)
            
            async def cleanup_workflows():
                db = next(get_db())
                try:
                    from .models import WorkflowExecution
                    from datetime import datetime, timedelta
                    
                    cutoff_date = datetime.utcnow() - timedelta(days=days_old)
                    
                    # Delete old executions
                    old_executions = db.query(WorkflowExecution).filter(
                        WorkflowExecution.created_at < cutoff_date
                    ).all()
                    
                    deleted_count = 0
                    for execution in old_executions:
                        db.delete(execution)
                        deleted_count += 1
                    
                    db.commit()
                    
                    return {
                        "deleted_executions": deleted_count,
                        "cutoff_date": cutoff_date.isoformat()
                    }
                finally:
                    db.close()
            
            return await self.db_circuit_breaker.call(cleanup_workflows)
                
        except Exception as e:
            logger.error(f"Workflow cleanup failed: {e}")
            raise
    
    async def process_data_export(self, job: Job) -> Dict[str, Any]:
        """Process data export job with error handling"""
        try:
            user_id = job.payload.get("user_id")
            export_type = job.payload.get("export_type", "workflows")
            
            if not user_id:
                raise ValueError("Missing user_id in job payload")
            
            async def export_data():
                db = next(get_db())
                try:
                    if export_type == "workflows":
                        from .services.workflow_service import WorkflowService
                        workflow_service = WorkflowService(db)
                        workflows = workflow_service.get_user_workflows(user_id)
                        
                        return {
                            "export_type": "workflows",
                            "count": len(workflows),
                            "data": [workflow.model_dump() for workflow in workflows]
                        }
                    else:
                        raise ValueError(f"Unknown export type: {export_type}")
                finally:
                    db.close()
            
            return await self.db_circuit_breaker.call(export_data)
                    
        except Exception as e:
            logger.error(f"Data export failed: {e}")
            raise
    



# Global enhanced task processor instance
from app.job_queue import JobQueue
job_queue = JobQueue("workflow_tasks")
task_processor = TaskProcessor(job_queue)

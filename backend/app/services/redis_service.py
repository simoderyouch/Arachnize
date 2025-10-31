"""
Redis service for managing jobs and tasks
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from app.job_queue import JobQueue, Job, JobPriority, JobStatus
import asyncio
import logging

logger = logging.getLogger(__name__)

class RedisService:
    """Service for managing Redis-based job queue"""
    
    def __init__(self):
        self.job_queue = JobQueue("workflow_tasks")
        self._task_processor = None
    
    async def start_processor(self):
        """Start the background task processor"""
        try:
            if self._task_processor is None:
                from app.task_processor import task_processor
                self._task_processor = task_processor
            await self._task_processor.start()
            
        except Exception as e:
            logger.error(f"Failed to start processors: {e}")
    
    async def stop_processor(self):
        """Stop the background task processor"""
        if self._task_processor:
            asyncio.create_task(self._task_processor.stop())
    
    def enqueue_workflow_execution(
        self,
        workflow_id: str,
        user_id: str,
        trigger: str = "MANUAL",
        priority: JobPriority = JobPriority.NORMAL,
        delay: int = 0,
        execution_id: str = None
    ) -> str:
        
        """Enqueue a workflow execution job"""
        job = Job(
            job_type="workflow_execution",
            payload={
                "workflow_id": workflow_id,
                "user_id": user_id,
                "trigger": trigger,
                "execution_id": execution_id  
            },
            priority=priority,
            delay=delay
        )
        
        return self.job_queue.enqueue(job)
    
    def enqueue_workflow_cleanup(
        self,
        days_old: int = 30,
        priority: JobPriority = JobPriority.LOW
    ) -> str:
        """Enqueue a workflow cleanup job"""
        job = Job(
            job_type="workflow_cleanup",
            payload={
                "days_old": days_old
            },
            priority=priority
        )
        
        return self.job_queue.enqueue(job)
    
    def enqueue_data_export(
        self,
        user_id: str,
        export_type: str = "workflows",
        priority: JobPriority = JobPriority.NORMAL
    ) -> str:
        """Enqueue a data export job"""
        job = Job(
            job_type="data_export",
            payload={
                "user_id": user_id,
                "export_type": export_type
            },
            priority=priority
        )
        
        return self.job_queue.enqueue(job)
    
    def get_job_status(self, job_id: str) -> Optional[JobStatus]:
        """Get job status"""
        return self.job_queue.get_job_status(job_id)
    
    def get_job(self, job_id: str) -> Optional[Job]:
        """Get job details"""
        return self.job_queue.get_job(job_id)
    
    def get_queue_stats(self) -> Dict[str, int]:
        """Get queue statistics"""
        return self.job_queue.get_queue_stats()
    
    def cleanup_old_jobs(self, days: int = 7) -> int:
        """Clean up old jobs"""
        return self.job_queue.cleanup_old_jobs(days)
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a job"""
        try:
            job = self.job_queue.get_job(job_id)
            if not job:
                return False
            
            if job.status == JobStatus.PENDING:
                # Remove from pending queue
                self.job_queue.redis.zrem(self.job_queue.pending_key, job_id)
                
                # Update job status
                job.status = JobStatus.CANCELLED
                job.updated_at = datetime.utcnow()
                
                self.job_queue.redis.hset(
                    self.job_queue.job_data_key,
                    job_id,
                    job.to_dict()
                )
                
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to cancel job {job_id}: {e}")
            return False
    
    def get_user_jobs(self, user_id: str, limit: int = 50) -> List[Job]:
        """Get jobs for a specific user"""
        try:

            stats = self.get_queue_stats()
            total_jobs = sum(stats.values())
            

            return []
            
        except Exception as e:
            logger.error(f"Failed to get user jobs: {e}")
            return []
    
    def retry_failed_job(self, job_id: str) -> bool:
        """Retry a failed job"""
        try:
            job = self.job_queue.get_job(job_id)
            if not job or job.status != JobStatus.FAILED:
                return False
            
            # Reset job status
            job.status = JobStatus.PENDING
            job.updated_at = datetime.utcnow()
            job.error_message = None
            
            # Remove from failed queue
            self.job_queue.redis.zrem(self.job_queue.failed_key, job_id)
            
            # Add back to pending queue
            score = job.priority.value + (job.delay / 1000)
            self.job_queue.redis.zadd(self.job_queue.pending_key, {job_id: score})
            
            # Update job data
            self.job_queue.redis.hset(
                self.job_queue.job_data_key,
                job_id,
                job.to_dict()
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to retry job {job_id}: {e}")
            return False

# Global Redis service instance
redis_service = RedisService()

"""
Redis-based job queue system for handling background tasks
"""

import json
import uuid
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from enum import Enum
from .redis_client import get_redis
import logging

logger = logging.getLogger(__name__)

class JobStatus(Enum):
    """Job status enumeration"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class JobPriority(Enum):
    """Job priority enumeration"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4

class Job:
    """Job representation"""
    
    def __init__(
        self,
        job_type: str,
        payload: Dict[str, Any],
        priority: JobPriority = JobPriority.NORMAL,
        delay: int = 0,
        retry_count: int = 3,
        timeout: int = 300,
        id: Optional[str] = None
    ):
        self.id = id or str(uuid.uuid4())
        self.job_type = job_type
        self.payload = payload
        self.priority = priority
        self.delay = delay
        self.retry_count = retry_count
        self.timeout = timeout
        self.status = JobStatus.PENDING
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.error_message: Optional[str] = None
        self.attempts = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert job to dictionary for Redis storage"""
        return {
            "id": self.id,
            "job_type": self.job_type,
            "payload": self.payload,
            "priority": self.priority.value,
            "delay": self.delay,
            "retry_count": self.retry_count,
            "timeout": self.timeout,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error_message": self.error_message,
            "attempts": self.attempts
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Job':
        """Create job from dictionary"""
        job = cls(
            job_type=data["job_type"],
            payload=data["payload"],
            priority=JobPriority(data["priority"]),
            delay=data.get("delay", 0),
            retry_count=data.get("retry_count", 3),
            timeout=data.get("timeout", 300)
        )
        job.id = data["id"]
        job.status = JobStatus(data["status"])
        job.created_at = datetime.fromisoformat(data["created_at"])
        job.updated_at = datetime.fromisoformat(data["updated_at"])
        job.started_at = datetime.fromisoformat(data["started_at"]) if data.get("started_at") else None
        job.completed_at = datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None
        job.error_message = data.get("error_message")
        job.attempts = data.get("attempts", 0)
        return job

class JobQueue:
    """Redis-based job queue implementation"""
    
    def __init__(self, queue_name: str = "default"):
        self.queue_name = queue_name
        self.redis = get_redis()
        self.pending_key = f"queue:{queue_name}:pending"
        self.running_key = f"queue:{queue_name}:running"
        self.completed_key = f"queue:{queue_name}:completed"
        self.failed_key = f"queue:{queue_name}:failed"
        self.job_data_key = f"queue:{queue_name}:jobs"
    
    def enqueue(self, job: Job) -> str:
        """Add job to queue"""
        try:
            # Store job data
            self.redis.hset(
                self.job_data_key,
                job.id,
                json.dumps(job.to_dict())
            )
            
            # Add to pending queue with priority for immediate execution
            self.redis.zadd(self.pending_key, {job.id: job.priority.value})
            logger.info(f"Job {job.id} enqueued with priority {job.priority.value}")
            
            return job.id
            
        except Exception as e:
            logger.error(f"Failed to enqueue job: {e}")
            raise
    
    def dequeue(self) -> Optional[Job]:
        """Get next job from queue"""
        try:
            # Get job with highest priority (lowest score)
            result = self.redis.zpopmin(self.pending_key, count=1)
            if not result:
                return None
            
            job_id = result[0][0]
            
            # Get job data
            job_data = self.redis.hget(self.job_data_key, job_id)
            if not job_data:
                logger.warning(f"Job data not found for {job_id}")
                return None
            
            job = Job.from_dict(json.loads(job_data))
            
            # Move to running queue
            self.redis.zadd(self.running_key, {job_id: datetime.utcnow().timestamp()})
            
            # Update job status
            job.status = JobStatus.RUNNING
            job.started_at = datetime.utcnow()
            job.updated_at = datetime.utcnow()
            job.attempts += 1
            
            self.redis.hset(
                self.job_data_key,
                job_id,
                json.dumps(job.to_dict())
            )
            
            # Log job started event
            logger.info(f"Job {job_id} started")
            
            return job
            
        except Exception as e:
            logger.error(f"Failed to dequeue job: {e}")
            return None
    
    def complete_job(self, job_id: str, result: Optional[Dict[str, Any]] = None) -> bool:
        """Mark job as completed"""
        try:
            # Get job data
            job_data = self.redis.hget(self.job_data_key, job_id)
            if not job_data:
                return False
            
            job = Job.from_dict(json.loads(job_data))
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.updated_at = datetime.utcnow()
            
            # Remove from running queue
            self.redis.zrem(self.running_key, job_id)
            
            # Add to completed queue
            self.redis.zadd(self.completed_key, {job_id: datetime.utcnow().timestamp()})
            
            # Update job data
            if result:
                job.payload["result"] = result
            
            self.redis.hset(
                self.job_data_key,
                job_id,
                json.dumps(job.to_dict())
            )
            
            logger.info(f"Job {job_id} completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to complete job {job_id}: {e}")
            return False
    
    def fail_job(self, job_id: str, error_message: str) -> bool:
        """Mark job as failed"""
        try:
            # Get job data
            job_data = self.redis.hget(self.job_data_key, job_id)
            if not job_data:
                return False
            
            job = Job.from_dict(json.loads(job_data))
            job.status = JobStatus.FAILED
            job.completed_at = datetime.utcnow()
            job.updated_at = datetime.utcnow()
            job.error_message = error_message
            
            # Remove from running queue
            self.redis.zrem(self.running_key, job_id)
            
            # Add to failed queue
            self.redis.zadd(self.failed_key, {job_id: datetime.utcnow().timestamp()})
            
            # Update job data
            self.redis.hset(
                self.job_data_key,
                job_id,
                json.dumps(job.to_dict())
            )
            
            logger.error(f"Job {job_id} failed: {error_message}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to mark job {job_id} as failed: {e}")
            return False
    
    def update_job_progress(self, job_id: str, progress: Dict[str, Any]) -> bool:
        """Update job progress and publish update"""
        try:
            # Get job data
            job_data = self.redis.hget(self.job_data_key, job_id)
            if not job_data:
                return False
            
            job = Job.from_dict(json.loads(job_data))
            
            # Update progress in payload
            if "progress" not in job.payload:
                job.payload["progress"] = {}
            job.payload["progress"].update(progress)
            job.updated_at = datetime.utcnow()
            
            # Update job data
            self.redis.hset(
                self.job_data_key,
                job_id,
                json.dumps(job.to_dict())
            )
            
            logger.debug(f"Job {job_id} progress updated")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update job progress {job_id}: {e}")
            return False

    def get_job(self, job_id: str) -> Optional[Job]:
        """Get job by ID"""
        try:
            job_data = self.redis.hget(self.job_data_key, job_id)
            if not job_data:
                return None
            
            return Job.from_dict(json.loads(job_data))
            
        except Exception as e:
            logger.error(f"Failed to get job {job_id}: {e}")
            return None
    
    def get_job_status(self, job_id: str) -> Optional[JobStatus]:
        """Get job status"""
        job = self.get_job(job_id)
        return job.status if job else None
    
    def get_queue_stats(self) -> Dict[str, int]:
        """Get queue statistics"""
        try:
            return {
                "pending": self.redis.zcard(self.pending_key),
                "running": self.redis.zcard(self.running_key),
                "completed": self.redis.zcard(self.completed_key),
                "failed": self.redis.zcard(self.failed_key)
            }
        except Exception as e:
            logger.error(f"Failed to get queue stats: {e}")
            return {"pending": 0, "running": 0, "completed": 0, "failed": 0}
    
    def cleanup_old_jobs(self, days: int = 7) -> int:
        """Clean up old completed and failed jobs"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(days=days)
            cutoff_timestamp = cutoff_time.timestamp()
            
            # Clean completed jobs
            completed_count = self.redis.zremrangebyscore(
                self.completed_key, 0, cutoff_timestamp
            )
            
            # Clean failed jobs
            failed_count = self.redis.zremrangebyscore(
                self.failed_key, 0, cutoff_timestamp
            )
            
            total_cleaned = completed_count + failed_count
            logger.info(f"Cleaned up {total_cleaned} old jobs")
            return total_cleaned
            
        except Exception as e:
            logger.error(f"Failed to cleanup old jobs: {e}")
            return 0

# Global job queue instance
job_queue = JobQueue("workflow_tasks")

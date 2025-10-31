"""
Monitoring service for system health, metrics collection, and observability.
Provides comprehensive monitoring for workers, queues, and system performance.

"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import psutil
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select, func

from ..database import get_db
from ..models import WorkflowExecution, ExecutionPhase
from ..redis_client import redis_client

logger = logging.getLogger(__name__)

@dataclass
class WorkerHealth:
    """Worker health status information"""
    worker_id: str
    status: str 
    last_heartbeat: datetime
    current_job: Optional[str]
    jobs_completed: int
    jobs_failed: int
    uptime_seconds: int
    memory_usage_mb: float
    cpu_usage_percent: float

@dataclass
class QueueMetrics:
    """Queue performance metrics"""
    queue_name: str
    pending_jobs: int
    active_jobs: int
    completed_jobs: int
    failed_jobs: int
    avg_processing_time: float
    oldest_pending_job: Optional[datetime]

@dataclass
class SystemMetrics:
    """Overall system health metrics"""
    timestamp: datetime
    total_workers: int
    active_workers: int
    idle_workers: int
    dead_workers: int
    total_memory_usage_mb: float
    total_cpu_usage_percent: float
    redis_memory_usage_mb: float
    database_connections: int
    uptime_seconds: int

class MonitoringService:
    """
    Comprehensive monitoring service for the Arachnize platform.
    Tracks worker health, queue metrics, and system performance.
    """
    
    def __init__(self):
        self.redis: Optional[redis.Redis] = None
        self.start_time = datetime.utcnow()
        self.metrics_history: List[SystemMetrics] = []
        self.max_history_length = 1000  # Keep last 1000 metrics points
        
    async def initialize(self):
        """Initialize monitoring service with Redis connection"""
        self.redis = redis_client.client if redis_client.is_connected() else None
        logger.info("Monitoring service initialized")
    
    async def get_worker_health(self) -> List[WorkerHealth]:
        """Get health status of all workers"""
        if not self.redis:
            await self.initialize()
            
        if not self.redis:
            return []
            
        workers = []
        worker_keys = self.redis.keys("worker:*:heartbeat")
        
        for key in worker_keys:
            worker_id = key.split(":")[1] if isinstance(key, str) else key.decode().split(":")[1]
            try:
                # Get worker heartbeat data
                heartbeat_data = self.redis.hgetall(f"worker:{worker_id}:heartbeat")
                if not heartbeat_data:
                    continue
                    
                # Parse heartbeat data  
                last_heartbeat = datetime.fromisoformat(
                    heartbeat_data.get("timestamp", "")
                )
                current_job = heartbeat_data.get("current_job", "") or None
                jobs_completed = int(heartbeat_data.get("jobs_completed", "0"))
                jobs_failed = int(heartbeat_data.get("jobs_failed", "0"))
                uptime_seconds = int(heartbeat_data.get("uptime_seconds", "0"))
                memory_usage_mb = float(heartbeat_data.get("memory_usage_mb", "0"))
                cpu_usage_percent = float(heartbeat_data.get("cpu_usage_percent", "0"))
                
                # Determine worker status
                time_since_heartbeat = (datetime.utcnow() - last_heartbeat).total_seconds()
                if time_since_heartbeat > 300:  # 5 minutes
                    status = "dead"
                elif current_job:
                    status = "active"
                else:
                    status = "idle"
                    
                workers.append(WorkerHealth(
                    worker_id=worker_id,
                    status=status,
                    last_heartbeat=last_heartbeat,
                    current_job=current_job,
                    jobs_completed=jobs_completed,
                    jobs_failed=jobs_failed,
                    uptime_seconds=uptime_seconds,
                    memory_usage_mb=memory_usage_mb,
                    cpu_usage_percent=cpu_usage_percent
                ))
                
            except Exception as e:
                logger.error(f"Error getting health for worker {worker_id}: {e}")
                
        return workers
    
    async def get_queue_metrics(self) -> List[QueueMetrics]:
        """Get metrics for all job queues"""
        if not self.redis:
            await self.initialize()
            
        if not self.redis:
            return []
            
        metrics = []
        queue_names = ["workflow_queue", "high_priority_queue", "low_priority_queue"]
        
        for queue_name in queue_names:
            try:
                # Get queue lengths
                pending_jobs = self.redis.llen(queue_name)
                active_jobs = self.redis.scard(f"{queue_name}:active")
                
                # Get completed/failed job counts from stats
                completed_jobs = int(self.redis.get(f"{queue_name}:completed") or 0)
                failed_jobs = int(self.redis.get(f"{queue_name}:failed") or 0)
                
                # Calculate average processing time
                processing_times = self.redis.lrange(f"{queue_name}:processing_times", 0, 99)
                if processing_times:
                    avg_time = sum(float(t) for t in processing_times) / len(processing_times)
                else:
                    avg_time = 0.0
                
                # Get oldest pending job timestamp
                oldest_job_data = self.redis.lindex(queue_name, 0)
                oldest_pending_job = None
                if oldest_job_data:
                    try:
                        import json
                        job_data = json.loads(oldest_job_data)
                        oldest_pending_job = datetime.fromisoformat(job_data.get("created_at"))
                    except:
                        pass
                
                metrics.append(QueueMetrics(
                    queue_name=queue_name,
                    pending_jobs=pending_jobs,
                    active_jobs=active_jobs,
                    completed_jobs=completed_jobs,
                    failed_jobs=failed_jobs,
                    avg_processing_time=avg_time,
                    oldest_pending_job=oldest_pending_job
                ))
                
            except Exception as e:
                logger.error(f"Error getting metrics for queue {queue_name}: {e}")
                
        return metrics
    
    async def get_system_metrics(self) -> SystemMetrics:
        """Get overall system health metrics"""
        workers = await self.get_worker_health()
        
        # Count workers by status
        active_workers = len([w for w in workers if w.status == "active"])
        idle_workers = len([w for w in workers if w.status == "idle"])
        dead_workers = len([w for w in workers if w.status == "dead"])
        
        # Calculate total resource usage
        total_memory = sum(w.memory_usage_mb for w in workers)
        total_cpu = sum(w.cpu_usage_percent for w in workers)
        
        # Get Redis memory usage
        redis_memory = 0.0
        if self.redis:
            try:
                redis_info = self.redis.info("memory")
                redis_memory = redis_info.get("used_memory", 0) / (1024 * 1024)  # Convert to MB
            except Exception as e:
                logger.error(f"Error getting Redis memory info: {e}")
        
        # Get database connection count
        db_connections = 0
        try:
            session = next(get_db())
            try:
                result = session.execute(
                    text("SELECT count(*) FROM pg_stat_activity WHERE state = 'active'")
                )
                db_connections = result.scalar() or 0
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error getting database connection count: {e}")
        
        # Calculate uptime
        uptime_seconds = int((datetime.utcnow() - self.start_time).total_seconds())
        
        metrics = SystemMetrics(
            timestamp=datetime.utcnow(),
            total_workers=len(workers),
            active_workers=active_workers,
            idle_workers=idle_workers,
            dead_workers=dead_workers,
            total_memory_usage_mb=total_memory,
            total_cpu_usage_percent=total_cpu,
            redis_memory_usage_mb=redis_memory,
            database_connections=db_connections,
            uptime_seconds=uptime_seconds
        )
        
        # Store in history
        self.metrics_history.append(metrics)
        if len(self.metrics_history) > self.max_history_length:
            self.metrics_history.pop(0)
            
        return metrics
    
    async def get_execution_metrics(self, hours: int = 24) -> Dict[str, Any]:
        """Get workflow execution metrics for the last N hours"""
        try:
            session = next(get_db())
            try:
                cutoff_time = datetime.utcnow() - timedelta(hours=hours)
                
                # Get execution counts by status
                result = session.execute(
                    select(
                        WorkflowExecution.status,
                        func.count(WorkflowExecution.id).label("count")
                    ).where(
                        WorkflowExecution.created_at >= cutoff_time
                    ).group_by(WorkflowExecution.status)
                )
                
                status_counts = {row.status: row.count for row in result}
                
                # Get average execution time for completed workflows
                result = session.execute(
                    select(
                        func.avg(
                            func.extract("epoch", WorkflowExecution.updated_at - WorkflowExecution.created_at)
                        ).label("avg_duration")
                    ).where(
                        WorkflowExecution.status == "COMPLETED",
                        WorkflowExecution.created_at >= cutoff_time
                    )
                )
                
                avg_duration = result.scalar() or 0
                
                # Get phase failure rates
                result = session.execute(
                    select(
                        ExecutionPhase.name,
                        ExecutionPhase.status,
                        func.count(ExecutionPhase.id).label("count")
                    ).where(
                        ExecutionPhase.created_at >= cutoff_time
                    ).group_by(ExecutionPhase.name, ExecutionPhase.status)
                )
                
                phase_stats = {}
                for row in result:
                    if row.name not in phase_stats:
                        phase_stats[row.name] = {}
                    phase_stats[row.name][row.status] = row.count
                
                return {
                    "time_period_hours": hours,
                    "status_counts": status_counts,
                    "average_duration_seconds": avg_duration,
                    "phase_statistics": phase_stats,
                    "total_executions": sum(status_counts.values())
                }
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"Error getting execution metrics: {e}")
            return {}
    
    async def get_error_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get error summary for the last N hours"""
        try:
            session = next(get_db())
            try:
                cutoff_time = datetime.utcnow() - timedelta(hours=hours)
                
                # Get failed executions with error details
                result = session.execute(
                    select(WorkflowExecution).where(
                        WorkflowExecution.status == "FAILED",
                        WorkflowExecution.created_at >= cutoff_time
                    ).order_by(WorkflowExecution.created_at.desc()).limit(50)
                )
                
                failed_executions = result.scalars().all()
                
                # Get failed phases
                result = session.execute(
                    select(ExecutionPhase).where(
                        ExecutionPhase.status == "FAILED",
                        ExecutionPhase.created_at >= cutoff_time
                    ).order_by(ExecutionPhase.created_at.desc()).limit(100)
                )
                
                failed_phases = result.scalars().all()
                
                # Categorize errors
                error_categories = {}
                for execution in failed_executions:
                    error_msg = execution.logs or "Unknown error"
                    category = self._categorize_error(error_msg)
                    error_categories[category] = error_categories.get(category, 0) + 1
                
                return {
                    "time_period_hours": hours,
                    "total_failed_executions": len(failed_executions),
                    "total_failed_phases": len(failed_phases),
                    "error_categories": error_categories,
                    "recent_failures": [
                        {
                            "execution_id": exec.id,
                            "workflow_id": exec.workflow_id,
                            "error": exec.logs,
                            "timestamp": exec.updated_at.isoformat() if exec.updated_at else None
                        }
                        for exec in failed_executions[:10]
                    ]
                }
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"Error getting error summary: {e}")
            return {}
    
    def _categorize_error(self, error_message: str) -> str:
        """Categorize error messages for better tracking"""
        error_lower = error_message.lower()
        
        if any(keyword in error_lower for keyword in ["timeout", "timed out"]):
            return "timeout"
        elif any(keyword in error_lower for keyword in ["connection", "network"]):
            return "network"
        elif any(keyword in error_lower for keyword in ["memory", "ram"]):
            return "memory"
        elif any(keyword in error_lower for keyword in ["browser", "playwright"]):
            return "browser"
        elif any(keyword in error_lower for keyword in ["database", "sql"]):
            return "database"
        elif any(keyword in error_lower for keyword in ["redis", "queue"]):
            return "redis"
        else:
            return "other"
    
    async def record_metric(self, metric_name: str, value: float, tags: Dict[str, str] = None):
        """Record a custom metric with optional tags"""
        if not self.redis:
            await self.initialize()
            
        if not self.redis:
            return
            
        timestamp = int(time.time())
        metric_key = f"metric:{metric_name}:{timestamp}"
        
        metric_data = {
            "value": str(value),
            "timestamp": str(timestamp),
            "tags": str(tags or {})
        }
        
        try:
            self.redis.hset(metric_key, mapping=metric_data)
            
            # Set expiration for metrics (keep for 7 days)
            self.redis.expire(metric_key, 7 * 24 * 3600)
            
        except Exception as e:
            logger.error(f"Error recording metric {metric_name}: {e}")

# Global monitoring service instance
monitoring_service = MonitoringService()
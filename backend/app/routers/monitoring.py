"""
Monitoring API endpoints for system health, metrics, and observability
"""

from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import logging

from ..auth import get_current_user_id
from ..services.monitoring_service import monitoring_service
from ..services.error_handling import error_classifier

logger = logging.getLogger(__name__)

router = APIRouter(tags=["monitoring"])

@router.get("/health", summary="Get system health status")
async def get_system_health():
    """
    Get overall system health status
    Returns basic health indicators for the monitoring system
    """
    try:
        # Initialize monitoring service if needed
        await monitoring_service.initialize()
        
        # Get basic health metrics
        system_metrics = await monitoring_service.get_system_metrics()
        
        # Determine overall health status
        health_status = "healthy"
        issues = []
        
        # Check for critical issues
        if system_metrics.dead_workers > 0:
            health_status = "degraded"
            issues.append(f"{system_metrics.dead_workers} dead workers detected")
        
        if system_metrics.active_workers == 0:
            health_status = "critical"
            issues.append("No active workers available")
        
        if system_metrics.redis_memory_usage_mb > 1000:  # 1GB threshold
            health_status = "degraded"
            issues.append("High Redis memory usage")
        
        return {
            "status": health_status,
            "timestamp": datetime.utcnow().isoformat(),
            "issues": issues,
            "summary": {
                "total_workers": system_metrics.total_workers,
                "active_workers": system_metrics.active_workers,
                "uptime_seconds": system_metrics.uptime_seconds
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting system health: {e}")
        return {
            "status": "error",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }

@router.get("/workers", summary="Get worker status and health")
async def get_worker_status():
    """
    Get detailed status of all workers
    """
    try:
        workers = await monitoring_service.get_worker_health()
        
        return {
            "workers": [
                {
                    "worker_id": worker.worker_id,
                    "status": worker.status,
                    "last_heartbeat": worker.last_heartbeat.isoformat(),
                    "current_job": worker.current_job,
                    "jobs_completed": worker.jobs_completed,
                    "jobs_failed": worker.jobs_failed,
                    "uptime_seconds": worker.uptime_seconds,
                    "memory_usage_mb": worker.memory_usage_mb,
                    "cpu_usage_percent": worker.cpu_usage_percent
                }
                for worker in workers
            ],
            "summary": {
                "total_workers": len(workers),
                "active_workers": len([w for w in workers if w.status == "active"]),
                "idle_workers": len([w for w in workers if w.status == "idle"]),
                "dead_workers": len([w for w in workers if w.status == "dead"])
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting worker status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving worker status: {str(e)}"
        )

@router.get("/queues", summary="Get queue metrics and status")
async def get_queue_metrics():
    """
    Get metrics for all job queues
    """
    try:
        queue_metrics = await monitoring_service.get_queue_metrics()
        
        return {
            "queues": [
                {
                    "queue_name": queue.queue_name,
                    "pending_jobs": queue.pending_jobs,
                    "active_jobs": queue.active_jobs,
                    "completed_jobs": queue.completed_jobs,
                    "failed_jobs": queue.failed_jobs,
                    "avg_processing_time": queue.avg_processing_time,
                    "oldest_pending_job": queue.oldest_pending_job.isoformat() if queue.oldest_pending_job else None
                }
                for queue in queue_metrics
            ],
            "summary": {
                "total_pending": sum(q.pending_jobs for q in queue_metrics),
                "total_active": sum(q.active_jobs for q in queue_metrics),
                "total_completed": sum(q.completed_jobs for q in queue_metrics),
                "total_failed": sum(q.failed_jobs for q in queue_metrics)
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting queue metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving queue metrics: {str(e)}"
        )

@router.get("/metrics", summary="Get system performance metrics")
async def get_system_metrics(
    hours: int = 1
):
    """
    Get comprehensive system metrics
    Query parameter 'hours' specifies the time window (default: 1 hour)
    """
    try:
        # Get current system metrics
        current_metrics = await monitoring_service.get_system_metrics()
        
        # Get execution metrics for specified time period
        execution_metrics = await monitoring_service.get_execution_metrics(hours)
        
        return {
            "timestamp": current_metrics.timestamp.isoformat(),
            "system": {
                "total_workers": current_metrics.total_workers,
                "active_workers": current_metrics.active_workers,
                "idle_workers": current_metrics.idle_workers,
                "dead_workers": current_metrics.dead_workers,
                "total_memory_usage_mb": current_metrics.total_memory_usage_mb,
                "total_cpu_usage_percent": current_metrics.total_cpu_usage_percent,
                "redis_memory_usage_mb": current_metrics.redis_memory_usage_mb,
                "database_connections": current_metrics.database_connections,
                "uptime_seconds": current_metrics.uptime_seconds
            },
            "executions": execution_metrics,
            "time_period_hours": hours
        }
        
    except Exception as e:
        logger.error(f"Error getting system metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving system metrics: {str(e)}"
        )

@router.get("/errors", summary="Get error summary and trends")
async def get_error_summary(
    hours: int = 24
):
    """
    Get error summary and analysis
    Query parameter 'hours' specifies the time window (default: 24 hours)
    """
    try:
        error_summary = await monitoring_service.get_error_summary(hours)
        
        return {
            "error_summary": error_summary,
            "classification_help": {
                "categories": {
                    "network": "Connection, DNS, host unreachable errors",
                    "timeout": "Operation timeout, deadline exceeded errors",
                    "browser": "Playwright, browser automation errors",
                    "database": "SQL, connection pool, deadlock errors",
                    "redis": "Cache, queue, Redis connection errors",
                    "memory": "Out of memory, allocation errors",
                    "other": "Unclassified errors"
                }
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting error summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving error summary: {str(e)}"
        )

# Alerts functionality removed - use external dashboard for visualization

@router.post("/metrics", summary="Record custom metric")
async def record_metric(
    metric_data: Dict[str, Any]
):
    """
    Record a custom metric
    Body should contain: {"metric_name": str, "value": float, "tags": dict}
    """
    try:
        metric_name = metric_data.get("metric_name")
        value = metric_data.get("value")
        tags = metric_data.get("tags", {})
        
        if not metric_name or value is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="metric_name and value are required"
            )
        
        await monitoring_service.record_metric(metric_name, float(value), tags)
        
        return {
            "status": "success",
            "message": f"Metric {metric_name} recorded",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid metric data: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error recording metric: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error recording metric: {str(e)}"
        )

@router.get("/dashboard", summary="Get monitoring dashboard data")
async def get_dashboard_data():
    """
    Get comprehensive data for monitoring dashboard
    Combines all key metrics in a single response
    """
    try:
        # Gather all monitoring data
        system_metrics = await monitoring_service.get_system_metrics()
        workers = await monitoring_service.get_worker_health()
        queue_metrics = await monitoring_service.get_queue_metrics()
        execution_metrics = await monitoring_service.get_execution_metrics(24)
        error_summary = await monitoring_service.get_error_summary(24)
        
        # Get recent metrics history (last 100 points)
        metrics_history = monitoring_service.metrics_history[-100:] if monitoring_service.metrics_history else []
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "system": {
                "total_workers": system_metrics.total_workers,
                "active_workers": system_metrics.active_workers,
                "idle_workers": system_metrics.idle_workers,
                "dead_workers": system_metrics.dead_workers,
                "memory_usage_mb": system_metrics.total_memory_usage_mb,
                "cpu_usage_percent": system_metrics.total_cpu_usage_percent,
                "redis_memory_mb": system_metrics.redis_memory_usage_mb,
                "uptime_seconds": system_metrics.uptime_seconds
            },
            "workers": [
                {
                    "worker_id": w.worker_id,
                    "status": w.status,
                    "current_job": w.current_job,
                    "jobs_completed": w.jobs_completed,
                    "jobs_failed": w.jobs_failed,
                    "memory_usage_mb": w.memory_usage_mb,
                    "cpu_usage_percent": w.cpu_usage_percent
                }
                for w in workers[:10]  # Limit to first 10 workers
            ],
            "queues": [
                {
                    "name": q.queue_name,
                    "pending": q.pending_jobs,
                    "active": q.active_jobs,
                    "completed": q.completed_jobs,
                    "failed": q.failed_jobs,
                    "avg_time": q.avg_processing_time
                }
                for q in queue_metrics
            ],
            "executions": {
                "total": execution_metrics.get("total_executions", 0),
                "status_counts": execution_metrics.get("status_counts", {}),
                "avg_duration": execution_metrics.get("average_duration_seconds", 0)
            },
            "errors": {
                "total_failed": error_summary.get("total_failed_executions", 0),
                "categories": error_summary.get("error_categories", {})
            },
            "history": [
                {
                    "timestamp": m.timestamp.isoformat(),
                    "active_workers": m.active_workers,
                    "memory_usage": m.total_memory_usage_mb,
                    "cpu_usage": m.total_cpu_usage_percent
                }
                for m in metrics_history
            ]
        }
        
    except Exception as e:
        logger.error(f"Error getting dashboard data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving dashboard data: {str(e)}"
        )
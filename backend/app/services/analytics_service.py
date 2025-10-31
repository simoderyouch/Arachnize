from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, timedelta
from typing import Dict, Any
from ..models import WorkflowExecution, Workflow

class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def get_stats_for_period(self, user_id: str, period: str) -> Dict[str, Any]:
        """Get workflow execution statistics for a time period"""
        start_date = self._get_period_start_date(period)
        
        # Total workflows
        total_workflows = (
            self.db.query(Workflow)
            .filter(Workflow.user_id == user_id)
            .count()
        )
        
        # Total executions in period
        total_executions = (
            self.db.query(WorkflowExecution)
            .filter(
                and_(
                    WorkflowExecution.user_id == user_id,
                    WorkflowExecution.created_at >= start_date
                )
            )
            .count()
        )
        
        # Successful executions
        successful_executions = (
            self.db.query(WorkflowExecution)
            .filter(
                and_(
                    WorkflowExecution.user_id == user_id,
                    WorkflowExecution.status == "COMPLETED",
                    WorkflowExecution.created_at >= start_date
                )
            )
            .count()
        )
        
        # Failed executions
        failed_executions = (
            self.db.query(WorkflowExecution)
            .filter(
                and_(
                    WorkflowExecution.user_id == user_id,
                    WorkflowExecution.status == "FAILED",
                    WorkflowExecution.created_at >= start_date
                )
            )
            .count()
        )
        
        return {
            "totalWorkflows": total_workflows,
            "totalExecutions": total_executions,
            "successfulExecutions": successful_executions,
            "failedExecutions": failed_executions,
            "successRate": (successful_executions / total_executions * 100) if total_executions > 0 else 0
        }

    def get_execution_stats(self, user_id: str, period: str) -> Dict[str, Any]:
        """Get execution statistics over time"""
        start_date = self._get_period_start_date(period)
        
        # Group executions by date
        executions_by_date = (
            self.db.query(
                func.date(WorkflowExecution.created_at).label('date'),
                func.count(WorkflowExecution.id).label('count'),
                WorkflowExecution.status
            )
            .filter(
                and_(
                    WorkflowExecution.user_id == user_id,
                    WorkflowExecution.created_at >= start_date
                )
            )
            .group_by(func.date(WorkflowExecution.created_at), WorkflowExecution.status)
            .all()
        )
        
        # Format data for charting
        stats = {}
        for date, count, status in executions_by_date:
            date_str = date.strftime('%Y-%m-%d')
            if date_str not in stats:
                stats[date_str] = {"successful": 0, "failed": 0, "total": 0}
            
            if status == "COMPLETED":
                stats[date_str]["successful"] = count
            elif status == "FAILED":
                stats[date_str]["failed"] = count
            
            stats[date_str]["total"] += count
        
        return {"executionStats": stats}

    def _get_period_start_date(self, period: str) -> datetime:
        """Get start date for a given period"""
        now = datetime.utcnow()
        
        if period == "7d":
            return now - timedelta(days=7)
        elif period == "30d":
            return now - timedelta(days=30)
        elif period == "90d":
            return now - timedelta(days=90)
        elif period == "1y":
            return now - timedelta(days=365)
        else:
            return now - timedelta(days=30)  # Default to 30 days
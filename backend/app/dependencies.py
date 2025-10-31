"""
Dependency injection container for FastAPI services
"""
from functools import lru_cache
from sqlalchemy.orm import Session
from fastapi import Depends

from .database import get_db
from .services.workflow_service import WorkflowService
from .services.execution_service import ExecutionService
from .services.analytics_service import AnalyticsService
from .services.credential_service import CredentialService
from .services.redis_service import redis_service, RedisService
from .services.auth_service import AuthService


@lru_cache()
def get_workflow_service(db: Session = Depends(get_db)) -> WorkflowService:
    """Get WorkflowService instance with dependency injection"""
    return WorkflowService(db)


@lru_cache()
def get_execution_service(db: Session = Depends(get_db)) -> ExecutionService:
    """Get ExecutionService instance with dependency injection"""
    return ExecutionService(db)


@lru_cache()
def get_analytics_service(db: Session = Depends(get_db)) -> AnalyticsService:
    """Get AnalyticsService instance with dependency injection"""
    return AnalyticsService(db)


@lru_cache()
def get_credential_service(db: Session = Depends(get_db)) -> CredentialService:
    """Get CredentialService instance with dependency injection"""
    return CredentialService(db)


@lru_cache()
def get_redis_service() -> RedisService:
    """Get RedisService singleton for job queue access"""
    return redis_service


@lru_cache()
def get_auth_service() -> AuthService:
    """Get AuthService instance"""
    return AuthService()

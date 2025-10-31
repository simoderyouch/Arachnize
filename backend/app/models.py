from sqlalchemy import Column, String, DateTime, Text, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base
import uuid

class Workflow(Base):
    __tablename__ = "workflows"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text)
    definition = Column(Text, nullable=False)
    execution_plan = Column(Text)
    status = Column(String, nullable=False, default="DRAFT")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_run_at = Column(DateTime(timezone=True))
    last_run_id = Column(String)
    last_run_status = Column(String)
    
    # Relationships
    executions = relationship("WorkflowExecution", back_populates="workflow", cascade="all, delete-orphan")

class WorkflowExecution(Base):
    __tablename__ = "workflow_executions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    workflow_id = Column(String, ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String, nullable=False)
    trigger = Column(String, nullable=False)
    status = Column(String, nullable=False, default="PENDING")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    definition = Column(Text, default="{}")
    
    # Relationships
    workflow = relationship("Workflow", back_populates="executions")
    phases = relationship("ExecutionPhase", back_populates="execution", cascade="all, delete-orphan")

class ExecutionPhase(Base):
    __tablename__ = "execution_phases"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    workflow_execution_id = Column(String, ForeignKey("workflow_executions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String, nullable=False)
    status = Column(String, nullable=False, default="CREATED")
    number = Column(Integer, nullable=False)
    node = Column(Text, nullable=False)
    name = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    inputs = Column(Text)
    outputs = Column(Text)
    
    # Relationships
    execution = relationship("WorkflowExecution", back_populates="phases")
    logs = relationship("ExecutionLog", back_populates="execution_phase", cascade="all, delete-orphan")

class ExecutionLog(Base):
    __tablename__ = "execution_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    execution_phase_id = Column(String, ForeignKey("execution_phases.id", ondelete="CASCADE"), nullable=False)
    log_level = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    execution_phase = relationship("ExecutionPhase", back_populates="logs")

class Credential(Base):
    __tablename__ = "credentials"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    value = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
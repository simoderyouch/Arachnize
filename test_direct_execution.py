#!/usr/bin/env python3
"""
Direct workflow execution test - bypasses authentication
"""

import os
import sys
import asyncio
import warnings
import contextlib
import io
from dotenv import load_dotenv

# Suppress asyncio warnings 
warnings.filterwarnings("ignore", category=DeprecationWarning, module="asyncio")

# Add the backend app to path
sys.path.append('/home/edder/Documents/Arachnize/backend')

# Load environment variables
load_dotenv('/home/edder/Documents/Arachnize/backend/.env')

async def test_direct_execution():
    """Test workflow execution directly"""
    
    from app.database import get_db
    from app.models import WorkflowExecution, Workflow, ExecutionPhase
    from app.services.execution_service import ExecutionService
    from app.executor.workflow_executor import WorkflowExecutor
    from app.task_processor import TaskProcessor
    from sqlalchemy.orm import Session
    from datetime import datetime
    import logging
    
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    workflow_id = "b821a0cc-de32-4955-bf0e-fabd9acd5c10"
    user_id = "user_33KUQ7dYTHEuC60CfD5VbB2XB0U"
    
    # Get database session
    db_gen = get_db()
    db = next(db_gen)
    
    try:
        logger.info(f"🚀 Starting direct execution test for workflow {workflow_id}")
        
        # Create execution service
        execution_service = ExecutionService(db)
        
        # Create execution data
        from app.schemas import WorkflowExecutionCreate
        execution_data = WorkflowExecutionCreate(
            workflow_id=workflow_id,
            user_id=user_id,
            trigger="MANUAL_TEST"
        )
        
        logger.info("📝 Creating execution...")
        execution = execution_service.create_execution(execution_data)
        logger.info(f"✅ Created execution with ID: {execution.id}")
        
        # Get the database execution object
        db_execution = db.query(WorkflowExecution).filter(WorkflowExecution.id == execution.id).first()
        
        # Get phases
        phases = db.query(ExecutionPhase).filter(
            ExecutionPhase.workflow_execution_id == execution.id
        ).order_by(ExecutionPhase.number).all()
        
        logger.info(f"📊 Found {len(phases)} phases for execution")
        for i, phase in enumerate(phases):
            logger.info(f"  Phase {i+1}: {phase.name} (Status: {phase.status})")
        
        if not phases:
            logger.error("❌ No phases found! Cannot execute workflow.")
            return
        
        # Create workflow executor
        logger.info("🔧 Creating WorkflowExecutor...")
        executor = WorkflowExecutor(db)
        
        # Update execution status
        logger.info("📝 Setting execution status to RUNNING...")
        db_execution.status = "RUNNING"
        db_execution.started_at = datetime.utcnow()
        db.commit()
        
        # Execute workflow
        logger.info("🚀 Starting workflow execution...")
        result = await executor.execute_workflow(db_execution, phases)
        logger.info(f"🎯 Workflow execution completed with result: {result}")
        
        # Update final status
        if result is False:
            db_execution.status = "FAILED"
            logger.error("❌ Workflow execution failed")
        else:
            db_execution.status = "COMPLETED"
            logger.info("✅ Workflow execution completed successfully")
        
        db_execution.completed_at = datetime.utcnow()
        db.commit()
        
        # Check final phase states
        phases = db.query(ExecutionPhase).filter(
            ExecutionPhase.workflow_execution_id == execution.id
        ).order_by(ExecutionPhase.number).all()
        
        logger.info(f"📊 Final phase states:")
        for i, phase in enumerate(phases):
            logger.info(f"  Phase {i+1}: {phase.name} (Status: {phase.status})")
        
        # Add delay for proper cleanup
        await asyncio.sleep(0.2)
        
    except Exception as e:
        logger.error(f"❌ Test execution failed: {e}")
        logger.exception("Full exception details:")
    finally:
        db.close()

async def main():
    """Main function with proper cleanup"""
    try:
        await test_direct_execution()
    finally:
        # Allow cleanup tasks to complete
        await asyncio.sleep(0.1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Test interrupted")
    except Exception as e:
        print(f"Test failed: {e}")
    finally:
        # Simple cleanup delay
        import time
        time.sleep(0.2)
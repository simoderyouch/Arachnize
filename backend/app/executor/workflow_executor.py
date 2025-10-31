import json
import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from playwright.async_api import async_playwright, Browser, Page

from ..models import ExecutionPhase, ExecutionLog, WorkflowExecution
from ..services.error_handling import (
    error_classifier, retry_manager, RetryConfig, 
    CircuitBreaker, shutdown_manager
)
from ..services.monitoring_service import monitoring_service
from .task_registry import TASK_REGISTRY
from .executors.base_executor import BaseExecutor
from .executors.launch_browser_executor import LaunchBrowserExecutor
from .executors.page_to_html_executor import PageToHtmlExecutor
from .executors.extract_text_executor import ExtractTextExecutor
from .executors.fill_input_executor import FillInputExecutor
from .executors.click_element_executor import ClickElementExecutor
from .executors.wait_element_executor import WaitElementExecutor
from .executors.navigate_url_executor import NavigateUrlExecutor

# Configure logger
logger = logging.getLogger(__name__)

class WorkflowEnvironment:
    """workflow environment with error handling and resource management"""
    
    def __init__(self):
        self.phases: Dict[str, Dict[str, Any]] = {}
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None
        self.resource_pool = []  # Track resources for cleanup
        self.error_count = 0
        self.last_error = None
        
        # Register cleanup callback
        shutdown_manager.register_cleanup_callback(self.cleanup)
    
    async def cleanup(self):
        """Enhanced cleanup with comprehensive resource management"""
        try:
            logger.info("Starting enhanced environment cleanup")
            
            # Close page first
            if self.page:
                try:
                    await asyncio.wait_for(self.page.close(), timeout=10.0)
                    logger.debug("Page closed successfully")
                except asyncio.TimeoutError:
                    logger.warning("Page close timed out")
                except Exception as e:
                    logger.warning(f"Error closing page: {e}")
                finally:
                    self.page = None
            
            # Close browser
            if self.browser:
                try:
                    await asyncio.wait_for(self.browser.close(), timeout=15.0)
                    logger.debug("Browser closed successfully")
                except asyncio.TimeoutError:
                    logger.warning("Browser close timed out")
                except Exception as e:
                    logger.warning(f"Error closing browser: {e}")
                finally:
                    self.browser = None
            
            # Stop playwright
            if self.playwright:
                try:
                    await asyncio.wait_for(self.playwright.stop(), timeout=10.0)
                    logger.debug("Playwright stopped successfully")
                except asyncio.TimeoutError:
                    logger.warning("Playwright stop timed out")
                except Exception as e:
                    logger.warning(f"Error stopping playwright: {e}")
                finally:
                    self.playwright = None
            
            # Clean up additional resources
            for resource in self.resource_pool:
                try:
                    if hasattr(resource, 'close'):
                        await resource.close()
                    elif hasattr(resource, 'cleanup'):
                        await resource.cleanup()
                except Exception as e:
                    logger.warning(f"Error cleaning up resource: {e}")
            
            self.resource_pool.clear()
            logger.info("Enhanced environment cleanup completed")
            
        except Exception as e:
            logger.error(f"Critical error during cleanup: {e}")
    
    def record_error(self, error: Exception):
        """Record error for monitoring"""
        self.error_count += 1
        self.last_error = error
        logger.warning(f"Environment error recorded (total: {self.error_count}): {error}")
    
    def add_resource(self, resource):
        """Add resource to cleanup pool"""
        self.resource_pool.append(resource)

class LogCollector:
    """log collector with error tracking and metrics"""
    
    def __init__(self, execution_id: str = None):
        self.logs = []
        self.execution_id = execution_id
        self.error_count = 0
        self.warning_count = 0

    def info(self, message: str, phase: str = "unknown"):
        log_entry = {
            "level": "INFO",
            "message": message,
            "timestamp": datetime.utcnow(),
            "phase": phase
        }
        self.logs.append(log_entry)
        logger.info(f"[{phase}] {message}")

    def error(self, message: str, phase: str = "unknown", error: Exception = None):
        self.error_count += 1
        log_entry = {
            "level": "ERROR", 
            "message": message,
            "timestamp": datetime.utcnow(),
            "phase": phase,
            "error_type": type(error).__name__ if error else None,
            "stack_trace": str(error) if error else None
        }
        self.logs.append(log_entry)
        logger.error(f"[{phase}] {message}")
        
        # Record error metric
        if hasattr(monitoring_service, 'record_metric'):
            asyncio.create_task(monitoring_service.record_metric(
                "phase_error", 
                1, 
                {"phase": phase, "execution_id": self.execution_id}
            ))

    def warning(self, message: str, phase: str = "unknown"):
        self.warning_count += 1
        log_entry = {
            "level": "WARNING",
            "message": message,
            "timestamp": datetime.utcnow(),
            "phase": phase
        }
        self.logs.append(log_entry)
        logger.warning(f"[{phase}] {message}")

    def debug(self, message: str, phase: str = "unknown"):
        log_entry = {
            "level": "DEBUG",
            "message": message,
            "timestamp": datetime.utcnow(),
            "phase": phase
        }
        self.logs.append(log_entry)
        logger.debug(f"[{phase}] {message}")

    def get_logs(self):
        return self.logs
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get error summary for the execution"""
        return {
            "total_logs": len(self.logs),
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "has_errors": self.error_count > 0
        }


class ExecutionEnvironment:
    """Enhanced execution environment with error tracking and recovery"""
    
    def __init__(self, node_id: str, environment: WorkflowEnvironment, log_collector: LogCollector):
        self.node_id = node_id
        self.environment = environment
        self.log = log_collector
        self.retry_count = 0
        self.max_retries = 3

    def get_input(self, name: str) -> Any:
        return self.environment.phases.get(self.node_id, {}).get("inputs", {}).get(name)

    def set_output(self, name: str, value: Any):
        if self.node_id not in self.environment.phases:
            self.environment.phases[self.node_id] = {"inputs": {}, "outputs": {}}
        self.environment.phases[self.node_id]["outputs"][name] = value

    def get_browser(self) -> Optional[Browser]:
        return self.environment.browser

    def set_browser(self, browser: Browser):
        self.environment.browser = browser
        self.environment.add_resource(browser)
    
    def set_playwright(self, playwright):
        self.environment.playwright = playwright

    def get_page(self) -> Optional[Page]:
        return self.environment.page

    def set_page(self, page: Page):
        self.environment.page = page
        self.environment.add_resource(page)
    
    def record_retry(self):
        """Record a retry attempt"""
        self.retry_count += 1
        self.log.warning(f"Retry attempt {self.retry_count}/{self.max_retries}", self.node_id)
    
    def can_retry(self) -> bool:
        """Check if retries are available"""
        return self.retry_count < self.max_retries

class WorkflowExecutor:
    """Enhanced workflow executor with comprehensive error handling and monitoring"""
    
    def __init__(self, db: Session):
        self.db = db
        self.executor_registry = {
            "LAUNCH_BROWSER": LaunchBrowserExecutor(),
            "PAGE_TO_HTML": PageToHtmlExecutor(),
            "EXTRACT_TEXT_FROM_ELEMENT": ExtractTextExecutor(),
            "FILL_INPUT": FillInputExecutor(),
            "CLICK_ELEMENT": ClickElementExecutor(),
            "WAIT_FOR_ELEMENT": WaitElementExecutor(),
            "NAVIGATE_URL": NavigateUrlExecutor(),
        }
        
        # Circuit breakers for different components
        self.browser_circuit_breaker = CircuitBreaker(failure_threshold=3, reset_timeout=60.0)
        self.executor_circuit_breaker = CircuitBreaker(failure_threshold=5, reset_timeout=30.0)

    async def execute_workflow(self, execution: WorkflowExecution, phases: list[ExecutionPhase]):
        """Execute complete workflow with progress tracking"""
        execution_id = str(execution.id)
        logger.info(f"Starting workflow execution for ID: {execution_id}")
        shared_environment = WorkflowEnvironment()
        
        try:
            
            total_phases = len(phases)
            completed_phases = 0
            
            
            for i, phase in enumerate(phases):
                phase_name = self._get_phase_name(phase)

                logger.info(f"About to execute phase {i+1}/{total_phases}: {phase_name} (ID: {phase.id})")
                

                success = await self.execute_phase(phase, execution, execution_id, shared_environment)
                logger.info(f"Phase {phase_name} execution result: {success}")
                
                if success:
                    completed_phases += 1

                else:
                    return False
            
            result = {"completed_phases": completed_phases, "total_phases": total_phases}
            logger.info(f"Workflow execution completed successfully with result: {result}")
            
            await shared_environment.cleanup()
            
            return result
            
        except Exception as e:
            error_msg = f"Workflow execution failed: {str(e)}"
            logger.error(f"{error_msg}")
            logger.exception("Full exception details:")
            
            await shared_environment.cleanup()
            
            return False


    def _get_phase_name(self, phase: ExecutionPhase) -> str:
        """Extract phase name from node data"""
        try:
            node_data = json.loads(phase.node)
            return node_data.get("data", {}).get("type", f"Phase {phase.number}")
        except:
            return f"Phase {phase.number}"

    async def execute_phase(self, phase: ExecutionPhase, execution: WorkflowExecution, execution_id: str = None, shared_environment: WorkflowEnvironment = None) -> bool:
        """Execute a single phase with proper status updates"""
        phase_name = self._get_phase_name(phase)
        
        try:
            logger.info(f"Executing phase {phase.number}: {phase_name} (ID: {phase.id})")
            
            phase.status = "RUNNING"
            phase.started_at = datetime.utcnow()
            self.db.commit()
            
 
            node_data = json.loads(phase.node)
            task_type = node_data.get("data", {}).get("type")
            
            if task_type not in self.executor_registry:
                error_msg = f"Unknown task type: {task_type}"
                logger.error(f"{error_msg}")
                await self._finalize_phase(phase, False, None, None)
                return False
            
            # Use shared environment or create new one
            environment = shared_environment if shared_environment else WorkflowEnvironment()
            log_collector = LogCollector(execution_id)
            
            log_collector.info(f"Starting phase: {phase_name}", phase_name)
            
            self._setup_phase_inputs(phase, node_data, environment, execution)
            
            exec_env = ExecutionEnvironment(node_data.get("id"), environment, log_collector)
            
            executor = self.executor_registry[task_type]
            
            log_collector.info(f"Executing {task_type}", phase_name)
            success = await executor.execute(exec_env, node_data)
            
            if success:
                log_collector.info(f"Phase completed successfully", phase_name)
            else:
                log_collector.error(f"Phase execution failed", phase_name)
            
            await self._finalize_phase(phase, success, environment, log_collector)
            
            return success

        except Exception as e:
            error_msg = f"Phase execution failed: {str(e)}"
            logger.error(error_msg)
            await self._log_error(phase.id, error_msg, execution_id, phase_name)
            await self._finalize_phase(phase, False, None, None)
            return False

    def _setup_phase_inputs(self, phase: ExecutionPhase, node_data: dict, environment: WorkflowEnvironment, execution: WorkflowExecution):
        """Setup inputs for phase execution"""
        node_id = node_data.get("id")
        task_type = node_data.get("data", {}).get("type")
        
        environment.phases[node_id] = {"inputs": {}, "outputs": {}}
        
        task_def = TASK_REGISTRY.get(task_type, {})
        inputs_def = task_def.get("inputs", [])
        

        node_inputs = node_data.get("data", {}).get("inputs", {})
        
        for input_def in inputs_def:
            input_name = input_def.get("name")
            if input_name in node_inputs:
                environment.phases[node_id]["inputs"][input_name] = node_inputs[input_name]
            else:
                logger.warning(f"Missing input '{input_name}' in node data")
        

        for input_def in inputs_def:
            input_name = input_def.get("name")
            input_type = input_def.get("type")
            
            current_value = environment.phases[node_id]["inputs"].get(input_name)
            is_placeholder = not current_value or current_value in ["...", "", "placeholder"]
            
            if input_name not in environment.phases[node_id]["inputs"] or is_placeholder:
                
                for prev_node_id, prev_phase_data in environment.phases.items():
                    if prev_node_id != node_id and "outputs" in prev_phase_data:
                        prev_outputs = prev_phase_data["outputs"]
                        
                        if input_name in prev_outputs:
                            environment.phases[node_id]["inputs"][input_name] = prev_outputs[input_name]
                            break
                            
                        for output_name, output_value in prev_outputs.items():
                            if output_name.lower() == input_name.lower() or (
                                output_name.lower().replace("_", "").replace("-", "") == 
                                input_name.lower().replace("_", "").replace("-", "")
                            ):
                                environment.phases[node_id]["inputs"][input_name] = output_value
                                break
                    if input_name in environment.phases[node_id]["inputs"] and environment.phases[node_id]["inputs"][input_name] not in ["...", "", "placeholder"]:
                        break
        
        logger.info(f"Available outputs from previous phases:")
        for prev_node_id, prev_phase_data in environment.phases.items():
            if prev_node_id != node_id and "outputs" in prev_phase_data:
                logger.info(f"Node {prev_node_id}: {list(prev_phase_data['outputs'].keys())}")
        


    async def _finalize_phase(self, phase: ExecutionPhase, success: bool, environment: Optional[WorkflowEnvironment], log_collector: Optional[LogCollector]):
        """Finalize phase execution"""
        phase.status = "COMPLETED" if success else "FAILED"
        phase.completed_at = datetime.utcnow()
        logger.info(f"Finalizing phase {phase.id} with status: {phase.status}")
        
        # Save outputs
        if environment and phase.node:
            node_data = json.loads(phase.node)
            node_id = node_data.get("id")
            if node_id in environment.phases:
                phase.outputs = json.dumps(environment.phases[node_id].get("outputs", {}))
        
        # Save logs
        if log_collector:
            for log_entry in log_collector.get_logs():
                db_log = ExecutionLog(
                    execution_phase_id=phase.id,
                    log_level=log_entry["level"],
                    message=log_entry["message"],
                    timestamp=log_entry["timestamp"]
                )
                self.db.add(db_log)
        
        self.db.commit()
        logger.info(f"Phase {phase.id} finalized and committed to database")

    async def _log_error(self, phase_id: str, message: str, execution_id: str = None, phase: str = "unknown"):
        """Log error for a phase"""
        db_log = ExecutionLog(
            execution_phase_id=phase_id,
            log_level="ERROR",
            message=message,
            timestamp=datetime.utcnow()
        )
        self.db.add(db_log)
        self.db.commit()

# Correct alias for the enhanced workflow executor
WorkflowExecutor = WorkflowExecutor

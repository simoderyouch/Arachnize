"""
Error handling and retry mechanisms for robust task processing.
Provides exponential backoff, error classification, and recovery strategies.
"""

import asyncio
import logging
import time
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
from dataclasses import dataclass
from enum import Enum
import json

logger = logging.getLogger(__name__)

class ErrorSeverity(Enum):
    """Error severity levels for classification"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ErrorCategory(Enum):
    """Error categories for better handling"""
    NETWORK = "network"
    TIMEOUT = "timeout"
    BROWSER = "browser"
    DATABASE = "database"
    REDIS = "redis"
    MEMORY = "memory"
    VALIDATION = "validation"
    AUTHENTICATION = "authentication"
    RATE_LIMIT = "rate_limit"
    UNKNOWN = "unknown"

@dataclass
class RetryConfig:
    """Configuration for retry behavior"""
    max_attempts: int = 3
    base_delay_seconds: float = 1.0
    max_delay_seconds: float = 300.0
    exponential_base: float = 2.0
    jitter: bool = True
    backoff_multiplier: float = 1.0

@dataclass
class ErrorInfo:
    """Comprehensive error information"""
    error_id: str
    timestamp: datetime
    error_type: str
    error_message: str
    category: ErrorCategory
    severity: ErrorSeverity
    stack_trace: str
    context: Dict[str, Any]
    retry_attempt: int
    is_retryable: bool

class ErrorClassifier:
    """Classifies errors for appropriate handling"""
    
    def __init__(self):
        self.classification_rules = {
            # Network-related errors
            ErrorCategory.NETWORK: {
                "keywords": ["connection", "network", "dns", "host", "unreachable"],
                "exceptions": ["ConnectionError", "TimeoutError", "DNSError"],
                "severity": ErrorSeverity.MEDIUM,
                "retryable": True,
                "retry_config": RetryConfig(max_attempts=5, base_delay_seconds=2.0)
            },
            
            # Timeout errors
            ErrorCategory.TIMEOUT: {
                "keywords": ["timeout", "timed out", "deadline exceeded"],
                "exceptions": ["TimeoutError", "asyncio.TimeoutError"],
                "severity": ErrorSeverity.MEDIUM,
                "retryable": True,
                "retry_config": RetryConfig(max_attempts=3, base_delay_seconds=5.0)
            },
            
            # Browser/Playwright errors
            ErrorCategory.BROWSER: {
                "keywords": ["browser", "playwright", "chromium", "navigation", "element not found"],
                "exceptions": ["PlaywrightError", "BrowserError"],
                "severity": ErrorSeverity.HIGH,
                "retryable": True,
                "retry_config": RetryConfig(max_attempts=2, base_delay_seconds=3.0)
            },
            
            # Database errors
            ErrorCategory.DATABASE: {
                "keywords": ["database", "sql", "connection pool", "deadlock"],
                "exceptions": ["DatabaseError", "SQLAlchemyError", "OperationalError"],
                "severity": ErrorSeverity.HIGH,
                "retryable": True,
                "retry_config": RetryConfig(max_attempts=3, base_delay_seconds=1.0)
            },
            
            # Redis errors
            ErrorCategory.REDIS: {
                "keywords": ["redis", "cache", "queue"],
                "exceptions": ["RedisError", "ConnectionError"],
                "severity": ErrorSeverity.HIGH,
                "retryable": True,
                "retry_config": RetryConfig(max_attempts=4, base_delay_seconds=1.0)
            },
            
            # Memory errors
            ErrorCategory.MEMORY: {
                "keywords": ["memory", "out of memory", "allocation failed"],
                "exceptions": ["MemoryError", "OutOfMemoryError"],
                "severity": ErrorSeverity.CRITICAL,
                "retryable": False,
                "retry_config": RetryConfig(max_attempts=1)
            },
            
            # Validation errors
            ErrorCategory.VALIDATION: {
                "keywords": ["validation", "invalid", "schema", "format"],
                "exceptions": ["ValidationError", "ValueError", "TypeError"],
                "severity": ErrorSeverity.LOW,
                "retryable": False,
                "retry_config": RetryConfig(max_attempts=1)
            },
            
            # Authentication errors
            ErrorCategory.AUTHENTICATION: {
                "keywords": ["authentication", "unauthorized", "forbidden", "token"],
                "exceptions": ["AuthenticationError", "UnauthorizedError"],
                "severity": ErrorSeverity.MEDIUM,
                "retryable": True,
                "retry_config": RetryConfig(max_attempts=2, base_delay_seconds=1.0)
            },
            
            # Rate limiting
            ErrorCategory.RATE_LIMIT: {
                "keywords": ["rate limit", "too many requests", "throttle"],
                "exceptions": ["RateLimitError", "TooManyRequestsError"],
                "severity": ErrorSeverity.MEDIUM,
                "retryable": True,
                "retry_config": RetryConfig(max_attempts=3, base_delay_seconds=10.0, max_delay_seconds=60.0)
            }
        }
    
    def classify_error(self, error: Exception, context: Dict[str, Any] = None) -> ErrorInfo:
        """Classify an error and return comprehensive error information"""
        error_message = str(error)
        error_type = type(error).__name__
        stack_trace = traceback.format_exc()
        
        # Determine category
        category = self._determine_category(error_message, error_type)
        
        # Get classification info
        classification = self.classification_rules.get(category, {})
        severity = classification.get("severity", ErrorSeverity.MEDIUM)
        is_retryable = classification.get("retryable", False)
        
        # Generate unique error ID
        error_id = f"{category.value}_{int(time.time())}_{hash(error_message) % 10000}"
        
        return ErrorInfo(
            error_id=error_id,
            timestamp=datetime.utcnow(),
            error_type=error_type,
            error_message=error_message,
            category=category,
            severity=severity,
            stack_trace=stack_trace,
            context=context or {},
            retry_attempt=0,
            is_retryable=is_retryable
        )
    
    def _determine_category(self, error_message: str, error_type: str) -> ErrorCategory:
        """Determine error category based on message and type"""
        error_lower = error_message.lower()
        
        for category, rules in self.classification_rules.items():
            # Check keywords
            if any(keyword in error_lower for keyword in rules.get("keywords", [])):
                return category
            
            # Check exception types
            if error_type in rules.get("exceptions", []):
                return category
        
        return ErrorCategory.UNKNOWN
    
    def get_retry_config(self, category: ErrorCategory) -> RetryConfig:
        """Get retry configuration for error category"""
        rules = self.classification_rules.get(category, {})
        return rules.get("retry_config", RetryConfig())

class RetryManager:
    """Manages retry logic with exponential backoff"""
    
    def __init__(self, classifier: ErrorClassifier):
        self.classifier = classifier
        
    async def execute_with_retry(
        self,
        func: Callable,
        *args,
        retry_config: Optional[RetryConfig] = None,
        context: Dict[str, Any] = None,
        **kwargs
    ) -> Any:
        """Execute function with retry logic"""
        
        if retry_config is None:
            retry_config = RetryConfig()
        
        last_error = None
        error_info = None
        
        for attempt in range(retry_config.max_attempts):
            try:
                result = await func(*args, **kwargs)
                
                # Log successful retry if this wasn't the first attempt
                if attempt > 0:
                    logger.info(f"Function succeeded on attempt {attempt + 1}")
                
                return result
                
            except Exception as error:
                last_error = error
                error_info = self.classifier.classify_error(error, context)
                error_info.retry_attempt = attempt + 1
                
                # Log the error
                logger.warning(
                    f"Attempt {attempt + 1}/{retry_config.max_attempts} failed: "
                    f"{error_info.error_message} (Category: {error_info.category.value})"
                )
                
                # Check if we should retry
                if not error_info.is_retryable or attempt == retry_config.max_attempts - 1:
                    break
                
                # Calculate delay with exponential backoff
                delay = self._calculate_delay(attempt, retry_config)
                logger.info(f"Retrying in {delay:.2f} seconds...")
                await asyncio.sleep(delay)
        
        # All retries exhausted, raise the last error
        logger.error(f"All {retry_config.max_attempts} attempts failed for {func.__name__}")
        raise RetryExhaustedException(error_info, retry_config.max_attempts) from last_error
    
    def _calculate_delay(self, attempt: int, config: RetryConfig) -> float:
        """Calculate delay for exponential backoff with jitter"""
        delay = config.base_delay_seconds * (config.exponential_base ** attempt) * config.backoff_multiplier
        delay = min(delay, config.max_delay_seconds)
        
        if config.jitter:
            import random
            # Add ±25% jitter
            jitter_range = delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(delay, 0.1)  # Minimum 0.1 second delay

class CircuitBreaker:
    """Circuit breaker pattern for preventing cascade failures"""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        reset_timeout: float = 60.0,
        expected_exception: type = Exception
    ):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function through circuit breaker"""
        
        if self.state == "OPEN":
            if self._should_attempt_reset():
                self.state = "HALF_OPEN"
            else:
                raise CircuitBreakerOpenException("Circuit breaker is OPEN")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
            
        except self.expected_exception as e:
            self._on_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        if self.last_failure_time is None:
            return True
        return time.time() - self.last_failure_time >= self.reset_timeout
    
    def _on_success(self):
        """Handle successful execution"""
        self.failure_count = 0
        self.state = "CLOSED"
    
    def _on_failure(self):
        """Handle failed execution"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
    
    def reset(self):
        """Manually reset the circuit breaker"""
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"

class GracefulShutdownManager:
    """Manages graceful shutdown of workers and cleanup"""
    
    def __init__(self):
        self.shutdown_event = asyncio.Event()
        self.active_tasks: List[asyncio.Task] = []
        self.cleanup_callbacks: List[Callable] = []
    
    def register_task(self, task: asyncio.Task):
        """Register a task for graceful shutdown"""
        self.active_tasks.append(task)
    
    def register_cleanup_callback(self, callback: Callable):
        """Register cleanup callback"""
        self.cleanup_callbacks.append(callback)
    
    async def shutdown(self, timeout: float = 30.0):
        """Perform graceful shutdown"""
        logger.info("Starting graceful shutdown...")
        
        # Signal shutdown
        self.shutdown_event.set()
        
        # Wait for active tasks to complete
        if self.active_tasks:
            logger.info(f"Waiting for {len(self.active_tasks)} active tasks to complete...")
            
            try:
                await asyncio.wait_for(
                    asyncio.gather(*self.active_tasks, return_exceptions=True),
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                logger.warning("Timeout during graceful shutdown, cancelling remaining tasks")
                for task in self.active_tasks:
                    if not task.done():
                        task.cancel()
        
        # Run cleanup callbacks
        for callback in self.cleanup_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                logger.error(f"Error in cleanup callback: {e}")
        
        logger.info("Graceful shutdown completed")

# Custom exceptions
class RetryExhaustedException(Exception):
    """Raised when all retry attempts are exhausted"""
    
    def __init__(self, error_info: ErrorInfo, max_attempts: int):
        self.error_info = error_info
        self.max_attempts = max_attempts
        super().__init__(
            f"Retry exhausted after {max_attempts} attempts. "
            f"Last error: {error_info.error_message}"
        )

class CircuitBreakerOpenException(Exception):
    """Raised when circuit breaker is open"""
    pass

# Global instances
error_classifier = ErrorClassifier()
retry_manager = RetryManager(error_classifier)
shutdown_manager = GracefulShutdownManager()
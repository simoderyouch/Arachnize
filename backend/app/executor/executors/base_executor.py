from abc import ABC, abstractmethod
from typing import Any, Dict

class BaseExecutor(ABC):
    """Base class for all task executors"""
    
    @abstractmethod
    async def execute(self, environment, node_data: Dict[str, Any]) -> bool:
        """
        Execute the task
        
        Args:
            environment: ExecutionEnvironment instance
            node_data: Node configuration data
            
        Returns:
            bool: True if execution successful, False otherwise
        """
        pass
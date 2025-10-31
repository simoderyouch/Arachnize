"""
Redis client configuration and connection management
"""

import redis
import json
import os
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class RedisClient:
    """Redis client wrapper with connection management"""
    
    def __init__(self):


        self.host = os.getenv("REDIS_HOST", "localhost")
        self.port = int(os.getenv("REDIS_PORT", "6379"))
        self.password = os.getenv("REDIS_PASSWORD")
        self.db = int(os.getenv("REDIS_DB", "0"))
        self.decode_responses = True
        
        self._client: Optional[redis.Redis] = None
        

        logger.info(f"Redis configuration: host={self.host}, port={self.port}, db={self.db}")
        logger.info(f"Environment: REDIS_HOST={os.getenv('REDIS_HOST', 'not_set')}")
    

    def _create_client(self) -> redis.Redis:
        """Create a new Redis client with appropriate settings"""
        return redis.Redis(
            host=self.host,
            port=self.port,
            password=self.password,
            db=self.db,
            decode_responses=self.decode_responses,
            socket_connect_timeout=10,
            socket_timeout=10,
            retry_on_timeout=True,
            health_check_interval=30,
            max_connections=20,
            socket_keepalive=True,
            socket_keepalive_options={}
        )
    
    @property
    def client(self) -> redis.Redis:
        """Get Redis client instance"""
        if self._client is None:
            try:
                self._client = self._create_client()
                self._client.ping()
                logger.info(f"Redis client connected successfully to {self.host}:{self.port}")
            except Exception as e:
                logger.error(f"Failed to connect to Redis at {self.host}:{self.port}: {e}")
                
        return self._client
    

    def is_connected(self) -> bool:
        """Check if Redis is connected"""
        try:
            if self._client is None:
                _ = self.client
            
            if self._client:
                self._client.ping()
                return True
            return False
        except Exception as e:
            logger.error(f"Redis connection check failed: {e}")
            return False
    
    def get_info(self) -> Dict[str, Any]:
        """Get Redis server information"""
        try:
            if self.is_connected():
                info = self.client.info()
                return {
                    "redis_version": info.get("redis_version"),
                    "connected_clients": info.get("connected_clients"),
                    "used_memory_human": info.get("used_memory_human"),
                    "total_commands_processed": info.get("total_commands_processed"),
                }
            return {}
        except Exception as e:
            logger.error(f"Failed to get Redis info: {e}")
            return {}
    
    def test_connection(self) -> bool:
        """Test Redis connection with detailed logging"""
        try:
            logger.info(f"Testing Redis connection to {self.host}:{self.port}...")
            
            result = self.client.ping()
            if result:
                logger.info("Redis PING successful")
                
                test_key = "test:connection"
                self.client.set(test_key, "test_value", ex=10)  
                value = self.client.get(test_key)
                if value == "test_value":
                    logger.info("Redis SET/GET test successful")
                    self.client.delete(test_key)  
                    
                    # Get server info
                    info = self.get_info()
                    logger.info(f"Redis server info: {info}")
                    return True
                else:
                    logger.error("Redis SET/GET test failed")
                    return False
            else:
                logger.error("Redis PING failed")
                return False
                
        except Exception as e:
            logger.error(f"Redis connection test failed: {e}")
            return False
    
    def close(self):
        """Close Redis connection"""
        if self._client:
            try:
                self._client.close()
                logger.info("Redis connection closed")
            except Exception as e:
                logger.error(f"Error closing Redis connection: {e}")
            finally:
                self._client = None


redis_client = RedisClient()

def get_redis() -> redis.Redis:
    """Get Redis client for dependency injection"""
    return redis_client.client

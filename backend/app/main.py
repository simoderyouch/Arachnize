from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os
import asyncio
import logging

from .routers import workflows, executions, analytics, credentials, monitoring
from .database import engine
from .models import Base
from .redis_client import redis_client
from .services.redis_service import redis_service
from .services.monitoring_service import monitoring_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        from . import models
        Base.metadata.create_all(bind=engine)
        logger.info("Database connected and tables created successfully")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        logger.info("Running in development mode without database")
        logger.info("Start PostgreSQL or use Docker to enable full functionality")


    try:

        if redis_client.is_connected():
            logger.info("Redis connected successfully")
            
            # Initialize monitoring services
            await monitoring_service.initialize()
            logger.info("Monitoring services initialized")
            
            asyncio.create_task(redis_service.start_processor())
            logger.info("Task processor started")
            
            logger.info("Background task processing enabled")
        else:
            logger.warning("Redis connection failed - background tasks disabled")
    except Exception as e:
        logger.error(f"Redis initialization failed: {e}")
        logger.info("Background tasks will be disabled")
    
    yield
    
    # Shutdown
    try:
        redis_service.stop_processor()
        redis_client.close()
        logger.info("Services stopped and Redis connection closed")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")



app = FastAPI(
    title="Arachnize Backend",
    description="FastAPI backend for workflow execution and scraping",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(workflows.router, prefix="/api/workflows", tags=["workflows"])
app.include_router(executions.router, prefix="/api/executions", tags=["executions"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["analytics"])
app.include_router(credentials.router, prefix="/api/credentials", tags=["credentials"])
app.include_router(monitoring.router, prefix="/api/monitoring", tags=["monitoring"])

@app.get("/")
async def root():
    return {"message": "Arachnize Backend API", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}


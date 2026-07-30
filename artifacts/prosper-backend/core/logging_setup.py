"""
Global error handling and structured logging
"""
import json
import logging
import traceback
from typing import Callable
from datetime import datetime
from fastapi import Request, FastAPI
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import sys

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('prosper.log', mode='a')
    ]
)

logger = logging.getLogger("prosper")


class StructuredLogger:
    """Structured logging with JSON format for aggregation"""
    
    @staticmethod
    def info(message: str, **fields):
        """Log info level with structured fields"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": "INFO",
            "message": message,
            **fields
        }
        logger.info(json.dumps(log_entry))
    
    @staticmethod
    def error(message: str, exception: Exception = None, **fields):
        """Log error level with exception details"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": "ERROR",
            "message": message,
            **fields
        }
        if exception:
            log_entry["exception"] = str(exception)
            log_entry["traceback"] = traceback.format_exc()
        logger.error(json.dumps(log_entry))
    
    @staticmethod
    def warning(message: str, **fields):
        """Log warning level"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": "WARNING",
            "message": message,
            **fields
        }
        logger.warning(json.dumps(log_entry))
    
    @staticmethod
    def debug(message: str, **fields):
        """Log debug level"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": "DEBUG",
            "message": message,
            **fields
        }
        logger.debug(json.dumps(log_entry))


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Global error handling middleware"""
    
    async def dispatch(self, request: Request, call_next: Callable):
        try:
            response = await call_next(request)
            
            # Log successful requests
            if response.status_code >= 400:
                StructuredLogger.warning(
                    f"HTTP {response.status_code}",
                    method=request.method,
                    path=request.url.path,
                    status_code=response.status_code
                )
            
            return response
            
        except Exception as exc:
            # Log the error
            StructuredLogger.error(
                f"Unhandled exception in {request.method} {request.url.path}",
                exception=exc,
                method=request.method,
                path=request.url.path,
                client=request.client[0] if request.client else None
            )
            
            # Return error response
            return JSONResponse(
                status_code=500,
                content={
                    "error": "Internal server error",
                    "message": str(exc),
                    "timestamp": datetime.utcnow().isoformat()
                }
            )


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log all requests and responses"""
    
    async def dispatch(self, request: Request, call_next: Callable):
        import time
        
        start_time = time.time()
        
        # Log incoming request
        StructuredLogger.info(
            "Incoming request",
            method=request.method,
            path=request.url.path,
            client=request.client[0] if request.client else None,
            query_params=dict(request.query_params) if request.query_params else {}
        )
        
        response = await call_next(request)
        
        # Log response
        process_time = time.time() - start_time
        StructuredLogger.info(
            "Response sent",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            process_time_ms=round(process_time * 1000, 2)
        )
        
        return response


def setup_error_handlers(app: FastAPI):
    """Setup global exception handlers"""
    
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """Catch-all exception handler"""
        StructuredLogger.error(
            f"Unhandled exception",
            exception=exc,
            method=request.method,
            path=request.url.path
        )
        
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "detail": str(exc),
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        """Handle validation errors"""
        StructuredLogger.warning(
            "Validation error",
            method=request.method,
            path=request.url.path,
            error=str(exc)
        )
        
        return JSONResponse(
            status_code=400,
            content={
                "error": "Validation error",
                "detail": str(exc),
                "timestamp": datetime.utcnow().isoformat()
            }
        )


def add_middleware_to_app(app: FastAPI):
    """Add all middleware to FastAPI app"""
    app.add_middleware(ErrorHandlingMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    setup_error_handlers(app)

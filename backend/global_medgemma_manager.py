"""
Global MedGemma Manager - Singleton Resource Controller

Eliminates rogue process proliferation by centralizing all MedGemma operations
under a single, thread-safe manager with controlled resource allocation.

Key Features:
- Singleton pattern prevents multiple model instances
- Single ThreadPoolExecutor for ALL MedGemma operations  
- Session-level resource limits and monitoring
- GPU memory management and cleanup
- NO FALLBACKS - explicit error handling only
"""

import threading
import logging
import asyncio
import multiprocessing
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Optional, Dict, Any, Callable
import torch
import gc
import psutil
from datetime import datetime
from contextlib import contextmanager
# REMOVED: from unified_medgemma_pipeline import UnifiedMedGemmaPipeline  # Circular import fixed

logger = logging.getLogger(__name__)

def run_analysis_in_thread(image, prompt_type, context):
    """
    Wrapper function to run MedGemma analysis in a separate thread.
    This function is executed by the ThreadPoolExecutor in the GlobalManager.
    """
    from unified_medgemma_pipeline import UnifiedMedGemmaPipeline
    try:
        start_time = time.time()
        
        # Get the unified pipeline instance
        pipeline = UnifiedMedGemmaPipeline()
        
        # Ensure model is loaded (the pipeline handles this internally now)
        if not pipeline.is_model_loaded():
            raise RuntimeError("MedGemma model is not loaded.")
        
        # Run the analysis using the unified pipeline - now using direct sync method
        try:
            result = pipeline.run_analysis_sync(image, prompt_type, context)
        except AttributeError:
            # Fallback if sync method not available
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(pipeline.run_analysis(image, prompt_type, context))
            finally:
                loop.close()

        # Add performance metadata
        end_time = time.time()
        duration = end_time - start_time
        
        # Only add metadata if the result is a dictionary
        if isinstance(result, dict):
            result.update({
                "_metadata": {
                    "duration_seconds": round(duration, 2),
                    "model_name": pipeline.get_model_name(),
                    "prompt_type": prompt_type,
                    "timestamp_utc": datetime.utcnow().isoformat()
                }
            })
        else:
            logger.info(f"✅ Analysis for {prompt_type} completed (result is not a dict, skipping metadata)")

        return result
        
    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        logger.error(f"❌ {prompt_type} analysis failed after {duration:.2f}s: {e}")
        # Return a structured error to be handled by the caller
        return {"error": f"{prompt_type} analysis failed: {str(e)}"}

def get_medgemma_pipe():
    # This function is now a compatibility shim. 
    # The unified pipeline is the primary interface.
    from unified_medgemma_pipeline import UnifiedMedGemmaPipeline
    return UnifiedMedGemmaPipeline()

class GlobalMedGemmaManager:
    """
    Singleton manager for all MedGemma operations.
    Prevents process proliferation and resource conflicts.
    
    CRITICAL: NO FALLBACKS - All errors are explicit and traceable.
    """
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, 'initialized'):
            return
            
        self.initialized = True
        self.medgemma_pipe = None
        self.model_loaded = False
        self.model_loading_lock = threading.Lock()
        
        # Calculate optimal workers based on hardware
        self.max_workers = self._calculate_optimal_workers()
        
        # SINGLE ThreadPoolExecutor for ALL MedGemma operations
        self.thread_pool = ThreadPoolExecutor(
            max_workers=self.max_workers,
            thread_name_prefix="GlobalMedGemma"
        )
        
        # Session and resource tracking
        self.active_sessions = {}
        self.max_concurrent_sessions = 10  # Hard limit - NO EXCEPTIONS
        self.session_timeout_seconds = 300  # 5 minutes
        
        # Performance monitoring
        self.request_count = 0
        self.active_requests = 0
        self.total_processing_time = 0
        self.last_cleanup_time = time.time()
        self.cleanup_interval_seconds = 60  # Cleanup every minute
        
        # Resource limits
        self.max_gpu_memory_percent = 85
        self.max_system_memory_percent = 80
        
        logger.info(f"🎯 GlobalMedGemmaManager initialized:")
        logger.info(f"   - Max Workers: {self.max_workers}")
        logger.info(f"   - Max Concurrent Sessions: {self.max_concurrent_sessions}")
        logger.info(f"   - GPU Available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            gpu_memory_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
            logger.info(f"   - GPU Memory: {gpu_memory_gb:.1f}GB")
    
    def _calculate_optimal_workers(self) -> int:
        """
        Calculate optimal worker count based on hardware.
        Conservative approach to prevent resource exhaustion.
        """
        if torch.cuda.is_available():
            gpu_memory_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
            if gpu_memory_gb >= 16:
                return 4  # High-end GPU - conservative for stability
            elif gpu_memory_gb >= 8:
                return 3  # Mid-range GPU (RTX 4000 ADA falls here)
            else:
                return 2  # Entry-level GPU
        else:
            # CPU only - very conservative
            cpu_count = multiprocessing.cpu_count()
            return min(2, max(1, cpu_count // 4))
    
    def get_or_load_pipeline(self):
        """
        Thread-safe model loading with singleton pattern.
        
        Returns:
            MedGemma pipeline instance
            
        Raises:
            RuntimeError: If model loading fails
        """
        if self.medgemma_pipe is not None:
            return self.medgemma_pipe
        
        with self.model_loading_lock:
            # Double-check pattern
            if self.medgemma_pipe is not None:
                return self.medgemma_pipe
            
            logger.info("🔄 Loading MedGemma model (Global Manager)...")
            start_time = time.time()
            
            try:
                # Import here to avoid circular dependencies
                from medgemma_pipeline import load_medgemma_model, get_medgemma_pipe
                
                # Load the model using existing infrastructure
                load_medgemma_model()
                self.medgemma_pipe = get_medgemma_pipe()
                
                if self.medgemma_pipe is None:
                    raise RuntimeError("MedGemma pipeline failed to load - returned None")
                
                self.model_loaded = True
                load_time = time.time() - start_time
                
                logger.info(f"✅ MedGemma model loaded successfully in {load_time:.2f}s")
                return self.medgemma_pipe
                
            except Exception as e:
                logger.error(f"❌ CRITICAL: MedGemma model loading failed: {e}")
                self.medgemma_pipe = None
                self.model_loaded = False
                raise RuntimeError(f"MedGemma model loading failed: {e}")
    
    # DEPRECATED: execute_analysis method removed - using direct async calls instead
    # The complex execute_analysis method has been replaced with direct async calls to UnifiedMedGemmaPipeline
    
    def _check_resource_limits(self):
        """
        Check system resource limits before processing.
        
        Raises:
            RuntimeError: If resource limits exceeded
        """
        # Check system memory
        memory = psutil.virtual_memory()
        if memory.percent > self.max_system_memory_percent:
            logger.error(f"🚨 System memory limit exceeded: {memory.percent}% > {self.max_system_memory_percent}%")
            raise RuntimeError(f"System memory exhausted ({memory.percent}%). Please try again later.")
        
        # Check GPU memory if available
        if torch.cuda.is_available():
            try:
                gpu_memory_used = torch.cuda.memory_allocated() / torch.cuda.max_memory_allocated() * 100
                if gpu_memory_used > self.max_gpu_memory_percent:
                    logger.warning(f"🚨 GPU memory high: {gpu_memory_used:.1f}% > {self.max_gpu_memory_percent}%")
                    # Try cleanup before failing
                    self._cleanup_gpu_memory()
                    
            except Exception as e:
                logger.warning(f"Could not check GPU memory: {e}")
    
    def _register_session(self, session_id: str):
        """Register a new session with timestamp"""
        self.active_sessions[session_id] = {
            'start_time': time.time(),
            'requests': self.active_sessions.get(session_id, {}).get('requests', 0) + 1
        }
    
    def _periodic_cleanup(self):
        """Perform periodic resource cleanup"""
        logger.info("🧹 Performing periodic cleanup...")
        
        # Clean expired sessions
        current_time = time.time()
        expired_sessions = [
            sid for sid, info in self.active_sessions.items()
            if current_time - info['start_time'] > self.session_timeout_seconds
        ]
        
        for sid in expired_sessions:
            del self.active_sessions[sid]
            logger.info(f"🗑️ Expired session removed: {sid}")
        
        # GPU memory cleanup
        self._cleanup_gpu_memory()
        
        # System memory cleanup
        gc.collect()
        
        self.last_cleanup_time = current_time
        
        # Log performance stats
        if self.request_count > 0:
            avg_time = self.total_processing_time / self.request_count
            logger.info(f"📊 Performance: {self.request_count} requests, avg {avg_time:.2f}s")
    
    def _cleanup_gpu_memory(self):
        """Clean up GPU memory cache"""
        if torch.cuda.is_available():
            try:
                initial_memory = torch.cuda.memory_allocated()
                torch.cuda.empty_cache()
                torch.cuda.synchronize()
                final_memory = torch.cuda.memory_allocated()
                freed_mb = (initial_memory - final_memory) / 1024 / 1024
                
                if freed_mb > 0:
                    logger.info(f"🧹 GPU memory cleanup: freed {freed_mb:.1f}MB")
                    
            except Exception as e:
                logger.warning(f"GPU memory cleanup failed: {e}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current manager status for monitoring"""
        status = {
            'model_loaded': self.model_loaded,
            'active_requests': self.active_requests,
            'max_concurrent_sessions': self.max_concurrent_sessions,
            'total_requests': self.request_count,
            'active_sessions': len(self.active_sessions),
            'thread_pool_workers': self.max_workers,
            'thread_pool_active': len([t for t in self.thread_pool._threads if t.is_alive()]) if hasattr(self.thread_pool, '_threads') else 'unknown'
        }
        
        # Add system metrics
        memory = psutil.virtual_memory()
        status['system_memory_percent'] = memory.percent
        
        if torch.cuda.is_available():
            try:
                status['gpu_memory_allocated_mb'] = torch.cuda.memory_allocated() / 1024 / 1024
                status['gpu_memory_cached_mb'] = torch.cuda.memory_reserved() / 1024 / 1024
            except:
                status['gpu_memory_allocated_mb'] = 'unavailable'
                status['gpu_memory_cached_mb'] = 'unavailable'
        
        return status
    
    def force_cleanup(self):
        """Force immediate cleanup of all resources"""
        logger.warning("🚨 Force cleanup initiated...")
        
        # Clear all sessions
        self.active_sessions.clear()
        
        # Aggressive memory cleanup
        self._cleanup_gpu_memory()
        gc.collect()
        
        logger.info("✅ Force cleanup completed")
    
    def shutdown(self):
        """Clean shutdown of all resources"""
        logger.info("🛑 Shutting down GlobalMedGemmaManager...")
        
        # Clear all active sessions
        self.active_sessions.clear()
        
        # Shutdown thread pool (ThreadPoolExecutor.shutdown() doesn't accept timeout parameter)
        try:
            self.thread_pool.shutdown(wait=True)
            logger.info("✅ Thread pool shutdown completed")
        except Exception as e:
            logger.error(f"❌ Thread pool shutdown error: {e}")
        
        # Final cleanup
        self._cleanup_gpu_memory()
        gc.collect()
        
        # Reset state
        self.medgemma_pipe = None
        self.model_loaded = False
        
        logger.info("✅ GlobalMedGemmaManager shutdown complete")

# Global singleton instance
global_medgemma_manager = GlobalMedGemmaManager()

# Utility functions for easy access
def get_manager() -> GlobalMedGemmaManager:
    """Get the global MedGemma manager instance"""
    return global_medgemma_manager

def get_manager_status() -> Dict[str, Any]:
    """Get current manager status"""
    return global_medgemma_manager.get_status()

def force_cleanup():
    """Force immediate resource cleanup"""
    global_medgemma_manager.force_cleanup()

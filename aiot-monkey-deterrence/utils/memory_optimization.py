"""
Phase 2: Memory Optimization
Ring buffer implementation for efficient memory management
"""
import numpy as np
from collections import deque
from typing import Any, Optional

class RingBuffer:
    """Fixed-size ring buffer using deque"""
    
    def __init__(self, maxsize: int):
        self.maxsize = maxsize
        self.buffer = deque(maxlen=maxsize)
        
    def append(self, item: Any):
        """Add item to buffer"""
        self.buffer.append(item)
        
    def get_all(self):
        """Get all items as list"""
        return list(self.buffer)
        
    def get_latest(self, n: int = 1):
        """Get n latest items"""
        if n >= len(self.buffer):
            return list(self.buffer)
        return list(self.buffer)[-n:]
        
    def clear(self):
        """Clear buffer"""
        self.buffer.clear()
        
    def __len__(self):
        return len(self.buffer)
        
    def is_full(self):
        """Check if buffer is full"""
        return len(self.buffer) == self.maxsize

class MemoryPool:
    """Memory pool for reusable numpy arrays"""
    
    def __init__(self, shape, dtype=np.uint8, pool_size=10):
        self.shape = shape
        self.dtype = dtype
        self.pool_size = pool_size
        self.available = deque()
        self.in_use = set()
        
        # Pre-allocate arrays
        for _ in range(pool_size):
            arr = np.zeros(shape, dtype=dtype)
            self.available.append(arr)
            
    def acquire(self) -> np.ndarray:
        """Get array from pool"""
        if self.available:
            arr = self.available.popleft()
            self.in_use.add(id(arr))
            return arr
        else:
            # Pool exhausted, create new
            arr = np.zeros(self.shape, dtype=self.dtype)
            self.in_use.add(id(arr))
            return arr
            
    def release(self, arr: np.ndarray):
        """Return array to pool"""
        arr_id = id(arr)
        if arr_id in self.in_use:
            self.in_use.remove(arr_id)
            arr.fill(0)  # Clear data
            if len(self.available) < self.pool_size:
                self.available.append(arr)
                
    def clear(self):
        """Clear pool"""
        self.available.clear()
        self.in_use.clear()

class MemoryMonitor:
    """Monitor and manage memory usage"""
    
    def __init__(self, max_memory_mb=1800):  # 1.8GB limit
        self.max_memory_mb = max_memory_mb
        self.pools = {}
        
    def create_pool(self, name: str, shape, dtype=np.uint8, pool_size=10):
        """Create named memory pool"""
        pool = MemoryPool(shape, dtype, pool_size)
        self.pools[name] = pool
        return pool
        
    def get_pool(self, name: str) -> Optional[MemoryPool]:
        """Get pool by name"""
        return self.pools.get(name)
        
    def cleanup(self):
        """Clean up all pools"""
        for pool in self.pools.values():
            pool.clear()
        self.pools.clear()

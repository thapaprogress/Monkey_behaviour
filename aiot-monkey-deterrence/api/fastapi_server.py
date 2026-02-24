"""
Phase 5: API Development
FastAPI REST API for programmatic access
"""
from fastapi import FastAPI, WebSocket, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import cv2
import numpy as np
import asyncio
from datetime import datetime

app = FastAPI(
    title="Sentinel AIOT API",
    description="Monkey Deterrence System API",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class DetectionResponse(BaseModel):
    monkey_count: int
    detections: List[Dict]
    timestamp: str
    
class BehaviorResponse(BaseModel):
    monkey_id: int
    behavior: str
    confidence: float
    risk_score: float
    
class SystemStatus(BaseModel):
    status: str
    fps: float
    memory_mb: float
    uptime_seconds: float
    active_tracks: int

class ConfigUpdate(BaseModel):
    parameter: str
    value: float

# Global state (in production, use proper state management)
system_state = {
    'running': False,
    'detections': [],
    'behaviors': {},
    'metrics': {}
}

@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "name": "Sentinel AIOT API",
        "version": "2.0.0",
        "status": "operational"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/v1/detections", response_model=DetectionResponse)
async def get_detections():
    """Get current detections"""
    return DetectionResponse(
        monkey_count=len(system_state['detections']),
        detections=system_state['detections'],
        timestamp=datetime.now().isoformat()
    )

@app.get("/api/v1/behaviors")
async def get_behaviors():
    """Get current behavior analysis"""
    return {
        "behaviors": system_state['behaviors'],
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/v1/status", response_model=SystemStatus)
async def get_status():
    """Get system status"""
    metrics = system_state.get('metrics', {})
    return SystemStatus(
        status="running" if system_state['running'] else "stopped",
        fps=metrics.get('fps', 0.0),
        memory_mb=metrics.get('memory_mb', 0.0),
        uptime_seconds=metrics.get('uptime', 0.0),
        active_tracks=len(system_state.get('behaviors', {}))
    )

@app.post("/api/v1/system/start")
async def start_system(background_tasks: BackgroundTasks):
    """Start detection system"""
    if system_state['running']:
        raise HTTPException(status_code=400, detail="System already running")
    
    system_state['running'] = True
    # background_tasks.add_task(run_detection_loop)
    
    return {"status": "started", "message": "Detection system started"}

@app.post("/api/v1/system/stop")
async def stop_system():
    """Stop detection system"""
    system_state['running'] = False
    return {"status": "stopped", "message": "Detection system stopped"}

@app.post("/api/v1/config")
async def update_config(config: ConfigUpdate):
    """Update system configuration"""
    # In production, validate and persist configuration
    return {
        "status": "updated",
        "parameter": config.parameter,
        "value": config.value
    }

@app.get("/api/v1/analytics/hourly")
async def get_hourly_analytics():
    """Get hourly behavior analytics"""
    # Return analytics data
    return {
        "hourly_patterns": {},
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/v1/evidence")
async def list_evidence():
    """List captured evidence files"""
    import os
    evidence_dir = "evidence"
    
    files = []
    if os.path.exists(evidence_dir):
        files = [f for f in os.listdir(evidence_dir) if f.endswith(('.jpg', '.png', '.mp4'))]
    
    return {"files": files, "count": len(files)}

@app.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket):
    """WebSocket endpoint for real-time streaming"""
    await websocket.accept()
    
    try:
        while True:
            # Send current system state
            data = {
                "detections": system_state.get('detections', []),
                "behaviors": system_state.get('behaviors', {}),
                "metrics": system_state.get('metrics', {}),
                "timestamp": datetime.now().isoformat()
            }
            
            await websocket.send_json(data)
            await asyncio.sleep(0.1)  # 10 Hz update rate
            
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        await websocket.close()

@app.get("/api/v1/metrics/export")
async def export_metrics():
    """Export metrics in Prometheus format"""
    # Prometheus exposition format
    metrics_text = f"""
# HELP sentinel_fps Current frames per second
# TYPE sentinel_fps gauge
sentinel_fps {system_state.get('metrics', {}).get('fps', 0.0)}

# HELP sentinel_memory_mb Current memory usage in MB
# TYPE sentinel_memory_mb gauge
sentinel_memory_mb {system_state.get('metrics', {}).get('memory_mb', 0.0)}

# HELP sentinel_detections Current number of detections
# TYPE sentinel_detections gauge
sentinel_detections {len(system_state.get('detections', []))}
"""
    
    return StreamingResponse(
        iter([metrics_text]),
        media_type="text/plain"
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

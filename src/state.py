import time
from dataclasses import dataclass, field
from typing import List, Dict, Any
import flet as ft


@dataclass
class DetectionItem:
    id: str
    title: str
    confidence: str
    timestamp: str
    location: str
    is_flagged: bool = False
    action_text: str = "Review Detection"
    image_url: str = ""
    face_crop_base64: str = ""


@dataclass
@ft.observable
class MonitorState:
    active_sector: str = "Sector 1: Plaza"
    sector_subtitle: str = "Sector 1: Plaza Main Entrance"
    camera_active: bool = True
    ai_detecting: bool = True
    recording: bool = True
    is_mirrored: bool = True
    video_height: int = 360
    webcam_id: int = 0
    total_people: int = 142
    litter_events: int = 3
    cleanliness_score: int = 94
    fps: float = 30.0
    latency_ms: int = 12
    current_timestamp: str = ""
    latest_frame_base64: str = ""
    selected_detection: Any = None
    is_modal_open: bool = False
    fullscreen_image_b64: str = ""
    is_fullscreen_image_open: bool = False
    
    # Arduino Settings
    arduino_port: str = ""
    is_arduino_connected: bool = False
    is_arduino_settings_open: bool = False
    available_ports: List[str] = field(default_factory=list)
    
    # Detection Settings
    detection_sensitivity: str = "Medium"
    simulation_auto_trigger: bool = False
    show_pose_skeleton: bool = True
    
    # Sector statuses
    sectors: List[Dict[str, Any]] = field(default_factory=lambda: [
        {"name": "Sector 1: Plaza", "status": "Live • AI Active", "active": True, "icon": ft.Icons.VIDEOCAM},
        {"name": "Sector 2: Park East", "status": "Offline", "active": False, "icon": ft.Icons.VIDEOCAM_OFF},
        {"name": "Sector 3: Transit", "status": "Standby", "active": False, "icon": ft.Icons.VIDEOCAM},
    ])
    
    # Real-time detection items
    detections: List[DetectionItem] = field(default_factory=lambda: [
        DetectionItem(
            id="det-1",
            title="Littering Detected",
            confidence="92%",
            timestamp="14:31:45",
            location="Sector 1 Plaza",
            is_flagged=True,
            action_text="Review Detection",
        ),
        DetectionItem(
            id="det-2",
            title="Bin Capacity > 95%",
            confidence="88%",
            timestamp="14:20:12",
            location="Sector 1 East",
            is_flagged=False,
            action_text="Dispatch Team",
        ),
    ])


@dataclass
@ft.observable
class SplashState:
    status_message: str = "Checking AI Model Weights..."
    current_step: str = "Initializing Storage"
    progress: float = 0.0
    is_complete: bool = False
    models_checklist: List[Dict[str, Any]] = field(default_factory=lambda: [
        {"name": "YOLOv8 Litter & Small Object Model", "status": "Checking...", "icon": ft.Icons.AUTO_AWESOME},
        {"name": "YOLOv8 Face Snapshot & SS Model", "status": "Checking...", "icon": ft.Icons.FACE},
        {"name": "ByteTrack Motion Trajectory Engine", "status": "Checking...", "icon": ft.Icons.SENSORS},
    ])


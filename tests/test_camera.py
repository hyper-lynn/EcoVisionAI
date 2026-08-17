import sys
from pathlib import Path
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from services.camera_service import CameraService
from state import MonitorState


def test_monitor_state_mirror_default():
    state = MonitorState()
    assert state.is_mirrored is True


def test_camera_service_get_frame_mirror():
    cam = CameraService(0)
    # Turn off webcam mode if active for deterministic testing of synthetic feed
    cam.using_webcam = False
    
    frame_b64_mirrored = cam.get_frame(draw_ai_boxes=True, is_mirrored=True)
    assert len(frame_b64_mirrored) > 0

    frame_b64_normal = cam.get_frame(draw_ai_boxes=True, is_mirrored=False)
    assert len(frame_b64_normal) > 0
    
    cam.release()


def test_camera_service_frame_drop_resilience():
    cam = CameraService(0)
    cam.using_webcam = False
    
    # Test frame count increment
    fc1 = cam.frame_count
    _ = cam.get_frame()
    assert cam.frame_count == fc1 + 1
    
    cam.release()


def test_monitor_state_video_sizing():
    state = MonitorState()
    assert state.video_height == 360



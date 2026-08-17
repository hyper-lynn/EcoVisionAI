import sys
from pathlib import Path
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from services.model_service import ModelService
from state import SplashState


def test_splash_state_defaults():
    state = SplashState()
    assert state.progress == 0.0
    assert state.is_complete is False
    assert len(state.models_checklist) == 3


@pytest.mark.asyncio
async def test_model_service_prepare_models():
    model_svc = ModelService()
    
    progress_updates = []

    async def callback(status: str, progress: float, step: str, extra: dict):
        progress_updates.append((status, progress, step))

    success = await model_svc.prepare_models(callback)
    assert success is True
    assert len(progress_updates) > 0
    assert model_svc.check_models_exist() is True

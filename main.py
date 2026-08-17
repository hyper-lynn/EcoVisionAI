import sys
from pathlib import Path

# Add src to sys.path so root main.py can delegate to src/main.py cleanly
SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import flet as ft
import importlib.util

spec = importlib.util.spec_from_file_location("app_main", SRC_DIR / "main.py")
app_main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app_main)

if __name__ == "__main__":
    ft.run(app_main.main)

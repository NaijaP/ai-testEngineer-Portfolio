from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]   # utils\ -> playwright-tests\
DATA_DIR = ROOT_DIR / "data"
ASSETS_DIR = ROOT_DIR / "assets"
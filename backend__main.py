import sys
from pathlib import Path

# Ensure backend/ is on sys.path whether executed from repo root or backend/
_BACKEND_DIR = Path(__file__).resolve().parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from backend_app__main import app  # noqa: E402, F401

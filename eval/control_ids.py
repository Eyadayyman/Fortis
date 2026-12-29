"""The CSF 2.0 ID list now lives in core/ so the app and the harness share it."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.control_ids import ID_PATTERN, VALID, check  # noqa: E402,F401

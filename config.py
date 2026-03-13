"""
PlantAI Configuration File
Configure settings for the application
"""

import os
from pathlib import Path

from app.env_loader import load_local_env

load_local_env()

# ============================================
# APPLICATION SETTINGS
# ============================================

# Get the root directory of the project
PROJECT_ROOT = Path(__file__).parent.absolute()

# Server Configuration
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", 8000))
DEBUG = os.getenv("DEBUG", "False").lower() == "true"
RELOAD = os.getenv("RELOAD", "True").lower() == "true"

# ============================================
# MODEL CONFIGURATION
# ============================================

# YOLO Model paths (relative to project root)
YOLO_MODEL_PATH = PROJECT_ROOT / "best.pt"
YOLO_DETECT_MODEL_PATH = PROJECT_ROOT / "yolov8n.pt"

# Ensure models exist
if not YOLO_MODEL_PATH.exists():
    print(f"Warning: YOLO model not found at {YOLO_MODEL_PATH}")

# ============================================
# DATA CONFIGURATION
# ============================================

# Paths for data and results
DATASET_PATH = PROJECT_ROOT / "dataset"
DISEASE_ADVICE_JSON = DATASET_PATH / "disease_advice.json"
STATIC_PATH = PROJECT_ROOT / "static"
TEMPLATES_PATH = PROJECT_ROOT / "templates"

# ============================================
# FILE UPLOAD CONFIGURATION
# ============================================

# Maximum file size (in bytes) - 50MB
MAX_FILE_SIZE = 50 * 1024 * 1024

# Allowed file extensions
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}

# ============================================
# DETECTION CONFIDENCE THRESHOLDS
# ============================================

# Confidence thresholds for severity classification
HIGH_SEVERITY_THRESHOLD = 0.75
MODERATE_SEVERITY_THRESHOLD = 0.45
LOW_SEVERITY_THRESHOLD = 0.0

# ============================================
# LOGGING CONFIGURATION
# ============================================

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = PROJECT_ROOT / "logs" / "plantai.log"

# Create logs directory if it doesn't exist
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# ============================================
# APPLICATION INFO
# ============================================

APP_NAME = "PlantAI"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Intelligent Crop Disease Detection System"

print(f"✓ Configuration loaded from {PROJECT_ROOT}")
print(f"  Server: {HOST}:{PORT}")
print(f"  Debug mode: {DEBUG}")
print(f"  Auto-reload: {RELOAD}")

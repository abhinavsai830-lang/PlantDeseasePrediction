# PlantAI

PlantAI is a FastAPI-based crop disease analysis platform for leaf-image diagnosis. It combines a YOLO model for visual detection with treatment guidance, environmental risk interpretation, prediction history, PDF reporting, and a web interface designed for field use.

This repository is suitable for:
- academic project submission
- GitHub publishing
- portfolio demonstration
- further research or feature extension

## Overview

PlantAI accepts plant leaf images from upload or webcam flows, validates that the image looks like a leaf, runs model inference, and returns:
- predicted disease label
- confidence score
- severity estimate
- treatment and prevention advice
- heatmap and annotated image
- downloadable report
- local history summary for a device or user

The application also includes:
- field insights endpoints
- local hotspot tracking
- basic chatbot support for follow-up questions
- email/password authentication
- Google and Facebook OAuth hooks
- CSV/PDF history export and shared history links

## Core Capabilities

- AI-powered plant disease detection from leaf images
- Annotated prediction output using YOLO inference
- Confidence-driven severity assessment with environmental modifiers
- Leaf-only guardrails to reject clearly invalid uploads
- Human-face guardrail to reduce misuse with non-plant images
- PDF report generation for detected cases
- Historical prediction tracking and export
- Web UI with upload, webcam, dashboard, history, and report views

## Technology Stack

- Backend: FastAPI, Uvicorn, Jinja2
- AI/ML: Ultralytics YOLO, PyTorch, Torchvision
- Image Processing: OpenCV, Pillow, NumPy
- Reporting: ReportLab
- Testing: Pytest, FastAPI TestClient

## Architecture

The current runtime path is centered on the FastAPI application in [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py).

High-level flow:
1. User uploads an image or submits webcam data.
2. The server validates file type and image content.
3. Leaf-like content and face-avoidance checks are applied.
4. The YOLO model loaded from `best.pt` runs inference.
5. Prediction results are converted into diagnosis context.
6. Advice, severity, heatmap, report, and history records are generated.
7. The UI renders results back to the user.

Key implementation modules:
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py): FastAPI app, routing, model bootstrapping, orchestration
- [`app/diagnosis_service.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/diagnosis_service.py): prediction analysis, severity logic, heatmap generation
- [`app/history_service.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/history_service.py): prediction history persistence and summaries
- [`app/report_service.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/report_service.py): report-building helpers
- [`app/auth.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/auth.py): authentication logic
- [`templates/index.html`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/templates/index.html): main user interface

## Model Notes

The active application pipeline uses:
- YOLO inference loaded from `best.pt` for disease detection

There is also an unused classification helper in [`app/classifier.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/classifier.py) based on `ResNet50`, plus training scripts in `training/` for experimentation and future extension.

Important clarification:
- The production web flow is YOLO-driven.
- `SVM` is not part of the current deployed pipeline.
- The classifier module exists, but it is not wired into the main prediction endpoint.

## Repository Structure

```text
PLANT_DISEASE_PREDICTION/
├── app/                     # Service modules and helpers
├── dataset/                 # Advice data, history files, and training assets
├── static/                  # Generated assets, CSS, exported reports
├── templates/               # Jinja templates and UI partials
├── tests/                   # Smoke tests
├── training/                # Training scripts and training artifacts
├── run.py                   # Main FastAPI application
├── start.py                 # Local launcher
├── config.py                # Environment-backed configuration
├── requirements.txt         # Python dependencies
├── README_SETUP.md          # Setup-oriented guide
└── README.md                # Publication-facing overview
```

## Features Implemented in Code

The following routes are implemented in [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py):

UI and inference:
- `GET /`
- `GET /requirements`
- `POST /predict`
- `POST /detect_video`

Insights and assistant features:
- `POST /api/field-insights`
- `POST /api/chat`
- `POST /api/treatment-plan`

History and sharing:
- `POST /api/history-summary`
- `POST /api/history-export/csv`
- `POST /api/history-export/pdf`
- `POST /api/history-share`
- `GET /shared/history/{share_id}`

Authentication:
- `GET /api/auth/me`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/auth/oauth/google/start`
- `GET /api/auth/oauth/google/callback`
- `GET /api/auth/oauth/facebook/start`
- `GET /api/auth/oauth/facebook/callback`

## Quick Start

```bash
cp .env.example .env
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python start.py
```

Default local URL:

```text
http://127.0.0.1:8000
```

## Environment Variables

The main configurable values come from [`.env.example`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/.env.example):

- `HOST`
- `PORT`
- `RELOAD`
- `LOG_LEVEL`
- `REQUIRE_ADMIN_AUTH`
- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`
- `ADMIN_API_TOKEN`
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REDIRECT_URI`
- `FACEBOOK_CLIENT_ID`
- `FACEBOOK_CLIENT_SECRET`
- `FACEBOOK_REDIRECT_URI`

## Testing

Smoke tests are available in [`tests/test_smoke.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/tests/test_smoke.py).

Run:

```bash
pytest
```

The test suite covers:
- home page rendering
- prediction flow
- invalid non-leaf image rejection
- healthy-vs-damaged severity logic
- history summary API
- field insights API
- chatbot API
- auth flows
- OAuth redirect/callback logic

## Publication Notes

This project is in a strong state for publishing as an academic or portfolio project because it includes:
- a working application
- model-backed inference
- test coverage for main flows
- modular service separation
- exportable outputs and user-facing features

Before public release, review:
- whether model weights should remain committed
- whether generated files in `static/` should be cleaned
- whether sample history/user JSON data should be removed
- whether secrets or local environment values exist in `.env`

## Recommended Citation/Project Summary

PlantAI is an intelligent crop disease detection platform that uses computer vision and web-based decision support to analyze leaf images, estimate disease severity, and generate actionable treatment guidance for farmers and agricultural users.

## Additional Documentation

Detailed technical documentation is available in [`docs/TECHNICAL_DOCUMENTATION.md`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/docs/TECHNICAL_DOCUMENTATION.md).

For setup-heavy instructions, see [`README_SETUP.md`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/README_SETUP.md).
# CROP_DISEASE_PREDICTION

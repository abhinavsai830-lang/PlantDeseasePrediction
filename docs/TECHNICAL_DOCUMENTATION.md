# PlantAI Technical Documentation

## 1. Project Summary

PlantAI is a web-based crop disease detection system built with FastAPI and computer vision components. It is designed to help users submit leaf images, receive automated disease analysis, understand likely severity, and review supporting advice and historical trends.

The implementation in this repository is application-oriented rather than notebook-oriented: model inference, persistence, reporting, and UI rendering are integrated into a single deployable web app.

## 2. Objectives

- Detect likely crop diseases from plant leaf images
- Present results through a browser-accessible interface
- Generate understandable treatment and prevention guidance
- Track historical diagnoses over time
- Support exports and reports for field follow-up
- Provide a publishable full-stack AI project structure

## 3. System Components

### 3.1 Application Layer

Main entry points:
- [`start.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/start.py)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py)

Responsibilities:
- start Uvicorn
- initialize configuration and model state
- expose HTTP routes
- coordinate prediction, reporting, auth, and history workflows

### 3.2 Inference Layer

Primary active model:
- YOLO model loaded in [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:85)

Prediction processing:
- [`app/diagnosis_service.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/diagnosis_service.py:146)

Responsibilities:
- run model inference
- identify best predicted class and confidence
- draw visible labels on outputs
- generate heatmap overlays
- derive severity and environmental risk score
- build the response context used by the UI

### 3.3 Data and Persistence Layer

Files are used for lightweight persistence:
- prediction history JSON
- local alerts JSON
- shared links JSON
- users JSON
- auth sessions JSON

Storage helpers:
- [`app/storage.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/storage.py)
- [`app/history_service.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/history_service.py)

This design is simple for demos and student projects, though a production deployment would usually replace these JSON files with a database.

### 3.4 Presentation Layer

Templates:
- [`templates/index.html`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/templates/index.html)
- `templates/partials/index/*`

Static assets:
- [`static/style.css`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/static/style.css)

The UI supports upload, dashboard, history, tools, literature, field insights, and results rendering from a single app shell.

## 4. Runtime Workflow

### 4.1 Prediction Flow

Implemented route:
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:1042)

Sequence:
1. User submits an image to `POST /predict`.
2. The server validates file size and extension.
3. OpenCV decodes the image.
4. Leaf-like region checks reduce false uploads.
5. A face-detection guard reduces obvious non-plant misuse.
6. YOLO runs inference on the image.
7. The best class and confidence are extracted.
8. Advice and severity are derived.
9. Annotated image, heatmap, and report are generated.
10. A history record is stored.
11. Results are rendered back into the HTML interface.

### 4.2 Severity Logic

Severity is not based on class label alone.

Key inputs:
- model confidence
- healthy-vs-disease interpretation
- estimated visible leaf damage ratio
- optional environmental weather modifiers

Relevant functions:
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:327)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:375)
- [`app/diagnosis_service.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/diagnosis_service.py:17)
- [`app/diagnosis_service.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/diagnosis_service.py:146)

This allows the app to avoid mapping every confident prediction directly to high severity, especially for healthy classes.

### 4.3 History and Reporting

History features:
- summary by time window
- CSV export
- PDF export
- shareable history links

Relevant routes:
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:1252)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:1262)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:1275)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:1288)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:1318)

## 5. Functional Modules

### 5.1 Advice and Recommendation

Advice data is sourced from disease metadata and returned with:
- cause
- treatment
- prevention

Relevant file:
- [`app/advice.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/app/advice.py)

### 5.2 Chat Support

The chat endpoint is rule-guided and contextual rather than full conversational AI. It answers follow-up questions about:
- cause
- treatment
- prevention
- severity
- weather effect
- next actions

Relevant route:
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:1208)

### 5.3 Field Insights

The field insights endpoint returns contextual information such as:
- location
- weather
- nearby stores
- hotspot summary

Relevant route:
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:1174)

### 5.4 Authentication

Implemented auth modes:
- local register/login/logout
- Google OAuth
- Facebook OAuth

Relevant auth routes:
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:736)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:747)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:790)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:815)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:840)
- [`run.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/run.py:928)

## 6. Training Assets

Training scripts included in the repository:
- [`training/train_classifier.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/training/train_classifier.py)
- [`training/train_yolo.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/training/train_yolo.py)

Important note:
- the training scripts support experimentation
- the current deployed app path is still centered on the YOLO inference model loaded at runtime

## 7. Dependency Summary

Main dependencies from [`requirements.txt`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/requirements.txt):
- `torch`
- `torchvision`
- `ultralytics`
- `fastapi`
- `uvicorn`
- `jinja2`
- `opencv-python`
- `Pillow`
- `numpy`
- `matplotlib`
- `reportlab`
- `pytest`
- `httpx`

## 8. Configuration

Environment template:
- [`.env.example`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/.env.example)

Configuration module:
- [`config.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/config.py)

Examples of configurable concerns:
- host and port
- reload behavior
- logging level
- admin protection for export APIs
- OAuth client credentials and redirect URIs

## 9. Testing Strategy

Test file:
- [`tests/test_smoke.py`](/Users/kumar/Downloads/OD/PLANT_DISEASE_PREDICTION/tests/test_smoke.py)

Covered behaviors:
- home route renders
- prediction route completes
- non-leaf image is rejected
- face-guard logic
- healthy/damaged severity handling
- history summary response
- field insights response
- chat response
- local auth flow
- OAuth flow behavior under mocking

This is smoke coverage rather than exhaustive model-validation coverage.

## 10. Strengths

- End-to-end usable application rather than isolated model code
- Modular services and route separation
- Includes testing and export features
- Includes auth and history workflows
- Supports both direct prediction and contextual follow-up

## 11. Current Limitations

- JSON file persistence is not ideal for high-concurrency production use
- The main model path is coupled to local model weights in the repository root
- Some generated artifacts appear committed in `static/` and `runs/`
- The repository contains both active and inactive ML paths, which can confuse readers unless documented
- External weather/store behavior may depend on network conditions or configuration

## 12. Best Use Cases

PlantAI is best suited for:
- academic demonstrations
- prototype deployment
- portfolio presentation
- early-stage agricultural AI experimentation

## 13. Suggested Publishing Checklist

Before publishing broadly:
1. remove unnecessary generated files
2. confirm `.env` is excluded
3. verify model files are intentionally included
4. add screenshots to the repository if desired
5. confirm README claims match measured performance
6. run tests before tagging a release

## 14. Suggested Abstract

PlantAI is an intelligent crop disease detection platform that uses deep learning and web technologies to analyze plant leaf images, estimate disease severity, and provide treatment recommendations through an accessible browser-based interface. The system integrates computer vision inference, environmental context, history tracking, PDF reporting, and user authentication into a single deployable application suitable for agricultural decision support and academic demonstration.

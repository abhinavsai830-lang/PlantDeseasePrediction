# PlantAI

## Project Report

**PlantAI: Intelligent Crop Disease Detection and Field Support System**

Project Report Submitted in Partial Fulfilment of the Requirements for the Award of the Degree of

**BACHELOR OF TECHNOLOGY**  
**COMPUTER SCIENCE AND ENGINEERING**

Submitted by

| Roll No / ID No. | Name | Dept. | Year |
|---|---|---|---|
| `[To be filled]` | `[Student Name 1]` | CSE | `[Year]` |
| `[To be filled]` | `[Student Name 2]` | CSE | `[Year]` |
| `[To be filled]` | `[Student Name 3]` | CSE | `[Year]` |
| `[To be filled]` | `[Student Name 4]` | CSE | `[Year]` |

Course Code: **[To be filled]**

Course Title: **Visual Recognition and Scene Understanding**

Under the esteemed guidance of  
Faculty Name: **[Guide Name]**  
Designation: **Faculty Guide**

Department of  
**COMPUTER SCIENCE AND ENGINEERING**  
**[Institution Name]**  
**[Academic Year]**

\newpage

## CERTIFICATE

This is to certify that the project report entitled **"PlantAI: Intelligent Crop Disease Detection and Field Support System"** submitted by the above students in partial fulfilment of the requirements for the award of the Degree of Bachelor of Technology in **Computer Science and Engineering** is a bonafide record of the work carried out by them under our guidance and supervision during the academic year **[Academic Year]**.

The project demonstrates the practical application of computer vision, deep learning, and web technologies to agricultural disease diagnosis. The work integrates model inference, environmental interpretation, field insights, reporting, and history management into a complete software system suitable for academic evaluation and future extension.

\vspace{2cm}

Signature of Guide ............................................

Name of Guide: **[Guide Name]**

\vspace{1.5cm}

Head of the Department ............................................

Designation: **[HOD Designation]**

\newpage

## ACKNOWLEDGEMENT

We express our sincere gratitude to our institution, department, and faculty members for providing the opportunity and support required to complete this project successfully. This work helped us apply the concepts of visual recognition, machine learning, backend engineering, and user-centric application design to a real-world agriculture problem.

We are especially thankful to our guide **[Guide Name]** for continuous encouragement, constructive suggestions, and technical guidance throughout the design, implementation, and documentation phases of the project.

We also thank our friends, classmates, and family members for their motivation and support during the development of this work.

\newpage

## INDEX

| S. No. | Content |
|---|---|
| 1 | Abstract |
| 2 | Project Description |
| 3 | Software and Hardware Requirements |
| 4 | Technologies Used |
| 5 | Description of Data Set |
| 6 | Algorithms Implemented |
| 7 | Sample Code and Screenshots |
| 8 | Conclusion |
| 9 | Future Scope |
| 10 | References |

\newpage

## ABSTRACT

PlantAI is a web-based crop disease detection platform developed to assist users in identifying plant leaf diseases through image analysis. The system accepts plant leaf images from upload or webcam workflows, validates whether the image is suitable for diagnosis, and performs AI-based inference using a trained **YOLOv8** model. The output includes the predicted disease class, confidence score, severity estimation, treatment suggestion, prevention guidance, annotated result image, heatmap, and downloadable PDF report.

Unlike a basic model demo, PlantAI is designed as an end-to-end application. It combines a **FastAPI** backend, a browser-based user interface, lightweight persistence using JSON files, prediction history, field insight services, chat-style follow-up assistance, treatment-plan generation, and shared history exports. The system also incorporates practical safety checks such as leaf-region validation and human-face rejection to reduce misuse and poor-quality inputs.

The project uses **Python**, **FastAPI**, **Ultralytics YOLOv8**, **PyTorch**, **OpenCV**, **NumPy**, **Jinja2**, and **ReportLab**. The dataset configuration supports **29 classes** covering healthy and diseased leaves from crops such as apple, bell pepper, blueberry, cherry, corn, grape, peach, potato, raspberry, soyabean, squash, strawberry, and tomato.

This project demonstrates how modern computer vision can be transformed into a usable agricultural decision-support system. It is suitable for academic submission, project demonstration, and future research in intelligent farming applications.

\newpage

## PROJECT DESCRIPTION

### 1. Introduction

Crop diseases significantly reduce agricultural productivity, crop quality, and farmer income. Traditional diagnosis methods often rely on visual observation and expert consultation, which may not be readily available in all locations. Early recognition is especially important because many diseases first appear through subtle visual symptoms on leaves such as spots, blight, discoloration, curling, mold, or rust.

PlantAI addresses this problem through an AI-powered web application that can analyze leaf images and provide decision-support information instantly. The system goes beyond model prediction by integrating severity analysis, field context, history tracking, and automated reporting into a single platform.

### 2. Problem Statement

Farmers, students, and field users face several practical issues in disease diagnosis:

- manual diagnosis is slow and depends heavily on experience
- expert assistance may not be available at the right time
- incorrect identification can delay treatment and increase crop loss
- many model demos do not provide advice, reporting, or usable follow-up features
- a single integrated academic prototype combining inference, explanation, and field support is often missing

The problem addressed in this project is the design of a system that can analyze crop leaf images automatically and return useful disease-related guidance in a simple web interface.

### 3. Objectives

The major objectives of the project are:

- to build a web-based crop disease analysis platform
- to use YOLOv8 for disease prediction on plant leaf images
- to estimate severity from model output and environmental context
- to provide cause, treatment, and prevention recommendations
- to generate downloadable PDF reports
- to store and summarize prediction history
- to support image upload and webcam-based usage
- to expose field-insight and follow-up assistant features

### 4. Existing System

In the conventional approach, crop disease identification is mostly manual. A farmer or user observes symptoms on leaves and compares them with prior knowledge, books, or expert advice. This process is slow, subjective, and difficult to scale. Some existing applications perform image classification, but many are limited to prediction only and do not include validation, reporting, history, or contextual field assistance.

### 5. Proposed System

The proposed system is a full-stack AI solution that:

- accepts leaf images through file upload or webcam-based capture
- validates file type and upload size
- checks whether the image contains a leaf-like region
- rejects obvious non-plant facial images
- performs disease inference using a YOLOv8 model loaded from `best.pt`
- estimates severity using prediction confidence, visible damage, and weather factors
- generates annotated results and heatmap output
- provides treatment, cause, and prevention guidance
- stores local history and produces CSV/PDF exports
- offers field insights, hotspot summaries, and nearby crop-care store information

### 6. System Architecture

The system can be divided into the following layers:

1. **Presentation Layer**  
   Built using HTML, CSS, JavaScript, and Jinja2 templates. It presents upload, webcam, dashboard, history, literature, tools, and results panels through a unified interface.

2. **Application Layer**  
   Implemented using FastAPI. It manages routing, request validation, authentication, template rendering, and service orchestration.

3. **Inference Layer**  
   Uses the YOLOv8 model for plant disease detection. The model is initialized in `run.py` and invoked during prediction requests.

4. **Business Logic Layer**  
   Service modules handle diagnosis analysis, severity computation, weather-aware risk reasoning, report generation, history summarization, authentication, and local field alerts.

5. **Persistence Layer**  
   Lightweight JSON files store users, sessions, prediction history, local alerts, and shared export links.

### 7. Module Description

#### 7.1 User Interface Module

The UI module renders the web application and supports image upload, result display, dashboard interaction, field panels, history review, and assistant tools.

#### 7.2 Prediction Module

This module validates input images, decodes the uploaded file using OpenCV, runs the YOLO model, extracts the best prediction, and saves the annotated output.

#### 7.3 Severity Analysis Module

Severity is estimated using the prediction confidence, healthy-vs-diseased interpretation, visible damage ratio on the leaf, and optional environmental conditions such as temperature, humidity, and precipitation.

#### 7.4 Advice Module

Disease-specific cause, treatment, and prevention details are loaded from `dataset/disease_advice.json` and attached to each prediction result.

#### 7.5 History and Reporting Module

This module logs predictions, creates summaries for a device within a selected time range, exports history as CSV/PDF, creates shared download links, and generates a PDF report for each diagnosis.

#### 7.6 Authentication Module

The application supports local email/password registration and login. It also contains Google and Facebook OAuth flows for external authentication.

#### 7.7 Field Intelligence Module

This module fetches weather data, derives environmental risk notes, summarizes nearby disease hotspot activity, and retrieves nearby agricultural or pharmacy-style stores using map services.

### 8. Working Principle

The working sequence of the system is:

1. The user uploads or captures a plant leaf image.
2. The backend validates the file extension and maximum size.
3. The image is decoded using OpenCV.
4. A leaf-like region check filters out invalid non-leaf inputs.
5. A face-detection guard reduces misuse with human-face images.
6. The YOLOv8 model predicts the disease class and confidence.
7. The diagnosis service computes severity and environmental interpretation.
8. Treatment, prevention, and cause information are attached to the result.
9. The system generates an annotated image, heatmap, and PDF report.
10. The prediction is stored in history and displayed through the web interface.

### 9. Project Outcome

The final output is a working application rather than only a trained model. PlantAI demonstrates how a computer-vision model can be integrated into a full web product with practical support features. The system is suitable for classroom demonstration, technical viva, and future enhancement toward field deployment.

\newpage

## SOFTWARE AND HARDWARE REQUIREMENTS

### Software Requirements

| Component | Requirement |
|---|---|
| Operating System | Windows / Linux / macOS |
| Programming Language | Python 3.8 or above |
| Backend Framework | FastAPI |
| Deep Learning Framework | PyTorch |
| Detection Framework | Ultralytics YOLOv8 |
| Template Engine | Jinja2 |
| Image Processing | OpenCV, Pillow, NumPy |
| Report Generation | ReportLab |
| Testing | Pytest |
| Development Tools | VS Code / PyCharm / Terminal |
| Browser | Chrome / Edge / Firefox / Safari |

### Hardware Requirements

| Component | Minimum Requirement |
|---|---|
| Processor | Intel i5 or equivalent |
| RAM | 4 GB minimum, 8 GB recommended |
| Storage | 2 GB free space or more |
| GPU | Optional; CUDA-capable GPU preferred for training |
| Camera | Webcam for capture and live detection features |
| Internet | Required for external OAuth and field-insight APIs |

### Hardware Description

The system can be executed on a standard laptop for demonstration and testing. Model training benefits from GPU acceleration, but the deployed application is capable of CPU-based inference. External field-insight features depend on network access to weather, reverse-geocoding, and map data providers.

\newpage

## TECHNOLOGIES USED

### 1. Python

Python is the primary programming language used for backend logic, AI integration, data handling, and rapid prototyping.

### 2. FastAPI

FastAPI powers the application server, route handling, API endpoints, request validation, and template rendering.

### 3. Ultralytics YOLOv8

YOLOv8 is the active model used for plant disease inference in the deployed application. It is chosen for efficient visual recognition and practical runtime performance.

### 4. PyTorch

PyTorch provides the deep learning backend for model inference and training scripts.

### 5. OpenCV

OpenCV is used for image decoding, heuristic leaf validation, face detection, annotation drawing, and image export.

### 6. NumPy

NumPy supports array operations required for image processing and mathematical calculations.

### 7. Jinja2, HTML, CSS, and JavaScript

These technologies are used to build the frontend interface of the application and to organize the UI into reusable partial templates.

### 8. ReportLab

ReportLab is used to generate diagnosis reports and prediction-history PDFs.

### 9. JSON File Storage

JSON files are used for lightweight persistence of users, sessions, history, shared exports, and local alert records.

### 10. Pytest

Pytest is used for smoke testing the major flows of the application, including prediction, validation, auth, history, chat, and field insights.

\newpage

## DESCRIPTION OF DATA SET

The project uses a YOLO-style dataset configured in `dataset/data.yaml`. The dataset is organized into training and validation image-label pairs and supports multiclass crop disease recognition.

### Dataset Structure

The primary dataset layout is:

- `dataset/train/images`
- `dataset/train/labels`
- `dataset/val/images`
- `dataset/val/labels`
- `dataset/data.yaml`

The repository also contains a `dataset/classification` directory used by the auxiliary ResNet50 training script.

### Number of Classes

The configured YOLO dataset contains **29 classes**.

### Classes Present in `data.yaml`

- Apple_Scab_Leaf
- Apple_leaf
- Apple_rust_leaf
- Bell_pepper_leaf
- Bell_pepper_leaf_spot
- Blueberry_leaf
- Cherry_leaf
- Corn_Gray_leaf_spot
- Corn_leaf_blight
- Corn_rust_leaf
- Peach_leaf
- Potato_leaf
- Potato_leaf_early_blight
- Potato_leaf_late_blight
- Raspberry_leaf
- Soyabean_leaf
- Squash_Powdery_mildew_leaf
- Strawberry_leaf
- Tomato_Early_blight_leaf
- Tomato_Septoria_leaf_spot
- Tomato_leaf
- Tomato_leaf_bacterial_spot
- Tomato_leaf_late_blight
- Tomato_leaf_mosaic_virus
- Tomato_leaf_yellow_virus
- Tomato_mold_leaf
- Tomato_two_spotted_spider_mites_leaf
- grape_leaf
- grape_leaf_black_rot

### Supporting Knowledge Base

In addition to the model dataset, the project uses `dataset/disease_advice.json`, which stores disease-specific:

- cause
- treatment
- prevention

This allows the application to return actionable guidance instead of only a class label.

### Importance of the Dataset

The dataset supports multiple crops and both healthy and diseased leaf categories, enabling the system to act as a multiclass agricultural recognition platform rather than a single-crop experiment. This improves the usefulness of the project for both academic demonstration and future expansion.

\newpage

## ALGORITHMS IMPLEMENTED

### 1. YOLOv8-Based Disease Detection

The main algorithm used in deployment is **YOLOv8**. The application loads the trained model from `best.pt` and performs inference directly on uploaded leaf images. The best predicted class and confidence are extracted from the model output.

#### Why YOLOv8 was chosen

- fast inference for practical web usage
- strong performance for visual recognition tasks
- easy integration with training and deployment workflows
- suitable for object-detection-style output and annotation

### 2. Leaf-Like Region Validation

Before running disease inference, the application checks whether the image contains a plausible leaf-like region. This is implemented using HSV color thresholds for green, yellow, and brown regions, followed by morphological operations.

This step helps reject clearly invalid images and improves practical reliability.

### 3. Human Face Rejection Guard

The application uses OpenCV Haar cascade detection together with skin-tone heuristics to detect likely human faces. If a face is found, the system rejects the image and asks for a proper plant-leaf photo.

This guard reduces misuse and improves input quality.

### 4. Damage-Aware Severity Estimation

Severity is not determined only by class name. The project combines:

- model confidence
- whether the prediction corresponds to a healthy class
- estimated visible damage ratio on the leaf
- environmental risk boost based on weather inputs

Severity levels used in the project are:

- None
- Low
- Moderate
- High

### 5. Environmental Risk Estimation

The system derives a risk boost from:

- temperature
- humidity
- precipitation

These values are used to explain whether current weather conditions increase disease pressure or plant vulnerability.

### 6. History Trend Summarization

The history module computes:

- total scans
- scans within the last 7 days
- severity distribution
- top recurring diseases
- recent scan list
- repeat disease alerts over the last 14 days

### 7. Auxiliary Training Algorithms

The repository also contains:

- a ResNet50 classifier training script in `training/train_classifier.py`
- a YOLO training script in `training/train_yolo.py`

However, the active web application pipeline is centered on the YOLOv8 model initialized in `run.py`.

### Algorithm Flow Summary

1. Read uploaded image.
2. Validate file extension and size.
3. Decode image using OpenCV.
4. Check for leaf-like content.
5. Reject face-like misuse if detected.
6. Run YOLOv8 inference.
7. Extract predicted class and confidence.
8. Compute severity and environmental risk.
9. Generate advice, heatmap, and report.
10. Save history and render results.

\newpage

## SAMPLE CODE AND SCREENSHOTS

### Sample Code Snippet 1: Model Initialization

```python
def _init_model():
    if TEST_MODE:
        logger.warning("Running with TEST_MODE=true, using dummy detection model.")
        return _DummyModel()
    return YOLO("best.pt")
```

This code shows how the application loads the real YOLO model during normal execution and switches to a dummy model in test mode for automated verification.

### Sample Code Snippet 2: Environmental Risk Calculation

```python
if humidity_pct is not None:
    if humidity_pct >= 85:
        risk_boost += 0.08
        factors.append("high humidity favors fungal/bacterial spread")
    elif humidity_pct >= 70:
        risk_boost += 0.04
        factors.append("moderate humidity supports pathogen activity")
```

This logic improves result interpretation by considering weather conditions rather than relying on visual confidence alone.

### Sample Code Snippet 3: Unified Prediction Analysis

```python
prediction_context = diagnosis_service.analyze_prediction(
    image_bgr=img,
    model=model,
    draw_boxes_fn=_draw_boxes_with_visible_labels,
    resolve_static_path_fn=_resolve_static_path,
    public_static_path_fn=_public_static_path,
    calculate_environmental_risk_fn=calculate_environmental_risk,
    derive_severity_fn=derive_severity_from_score,
    fetch_location_label_fn=fetch_location_label,
    log_local_alert_case_fn=log_local_alert_case,
    log_prediction_history_fn=log_prediction_history,
    get_advice_fn=get_advice,
    generate_report_fn=generate_report,
    user_location=user_location,
    user_latitude=user_latitude,
    user_longitude=user_longitude,
    temperature_c=temperature_c,
    humidity_pct=humidity_pct,
    precipitation_mm=precipitation_mm,
    device_id=device_id,
    logger=logger,
)
```

This part of the system coordinates inference, severity, advice, history, reporting, and contextual information through a single service-layer call.

### Output Screenshot 1: Annotated Detection Result

![Annotated detection result](report_assets/sample_detection_result.jpg){ width=85% }

### Output Screenshot 2: Heatmap Visualization

![Heatmap visualization](report_assets/sample_heatmap.jpg){ width=85% }

### Explanation of Screenshots

The first screenshot shows the annotated prediction output returned by the model pipeline. The second screenshot shows the generated heatmap overlay that highlights the visually emphasized region. Together, they improve usability by showing both the final answer and a visual explanation aid.

\newpage

## CONCLUSION

PlantAI successfully demonstrates the integration of deep learning, computer vision, and web engineering for crop disease diagnosis. The project is capable of receiving leaf images, validating them, predicting disease categories using YOLOv8, estimating severity, generating guidance, exporting reports, and maintaining useful scan history.

One of the strongest aspects of this project is that it is not limited to a model notebook or offline experiment. Instead, it is implemented as a complete software system with a web interface, service modules, auxiliary field features, and test coverage. This makes it highly suitable for academic submission and technical demonstration.

The project also shows good scope for future development because the existing architecture already separates diagnosis, history, reporting, authentication, and field intelligence into modular components.

\newpage

## FUTURE SCOPE

The following improvements can further strengthen the project:

- replace JSON storage with a relational or document database
- add measured evaluation metrics and benchmark reporting in the documentation
- expand the dataset to more crops, diseases, and nutrient deficiencies
- improve multilingual support in the assistant module
- add mobile-app or progressive-web-app deployment
- support offline or edge-device inference for low-connectivity areas
- improve explainability with richer Grad-CAM style visual outputs in the main prediction flow
- add expert feedback loops and recommendation validation
- include repeated image comparison for disease progression tracking
- add user roles and stronger production-grade security controls

\newpage

## REFERENCES

1. Ultralytics Documentation, "YOLO Documentation."
2. PyTorch Documentation, "PyTorch Deep Learning Framework."
3. FastAPI Documentation, "FastAPI Web Framework."
4. OpenCV Documentation, "Open Source Computer Vision Library."
5. ReportLab Documentation, "PDF Generation in Python."
6. Official source files in the PlantAI repository, including `run.py`, `app/diagnosis_service.py`, `app/history_service.py`, `app/report_service.py`, and `training/`.
7. YOLO family research literature relevant to object detection and real-time visual recognition.

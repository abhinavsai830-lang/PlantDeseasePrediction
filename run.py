from fastapi import FastAPI, UploadFile, File, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, Response, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from ultralytics import YOLO

import cv2
import numpy as np
import uuid
import json
import os
import logging
import hmac
import secrets
import re
from datetime import datetime, timedelta, timezone
from threading import Lock
from time import perf_counter
from urllib import request as urlrequest, parse as urlparse
from urllib.error import URLError, HTTPError
from typing import Optional

from app import auth as auth_utils
from app import diagnosis_service
from app.env_loader import load_local_env
from app import field_service
from app import history_service
from app import report_service
from app import storage as storage_utils


load_local_env()

app = FastAPI()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.getenv("PLANTAI_TEMPLATES_DIR", os.path.join(BASE_DIR, "templates"))
STATIC_DIR = os.getenv("PLANTAI_STATIC_DIR", os.path.join(BASE_DIR, "static"))
DATASET_DIR = os.getenv("PLANTAI_DATASET_DIR", os.path.join(BASE_DIR, "dataset"))
MAX_FILE_SIZE = int(os.getenv("PLANTAI_MAX_FILE_SIZE", str(50 * 1024 * 1024)))
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}
os.makedirs(STATIC_DIR, exist_ok=True)

# ---------------------------
# Load YOLO trained model
# ---------------------------

class _DummyBox:
    def __init__(self, conf, xyxy):
        self.conf = np.array([conf], dtype=np.float32)
        self.xyxy = np.array([xyxy], dtype=np.float32)


class _DummyBoxes:
    def __init__(self, conf=0.82, cls_id=0, xyxy=(12, 12, 160, 160)):
        self.conf = np.array([conf], dtype=np.float32)
        self.cls = np.array([cls_id], dtype=np.float32)
        self.xyxy = np.array([xyxy], dtype=np.float32)
        self._box = _DummyBox(conf, xyxy)

    def __len__(self):
        return len(self.conf)

    def __iter__(self):
        yield self._box


class _DummyResult:
    def __init__(self, image):
        self._image = image
        self.boxes = _DummyBoxes()

    def plot(self):
        out = self._image.copy()
        cv2.rectangle(out, (12, 12), (160, 160), (0, 220, 0), 2)
        return out


class _DummyModel:
    names = {0: "Tomato_Blight"}

    def __call__(self, image):
        return [_DummyResult(image)]


def _init_model():
    if TEST_MODE:
        logger.warning("Running with TEST_MODE=true, using dummy detection model.")
        return _DummyModel()
    return YOLO("best.pt")

# ---------------------------
# Templates
# ---------------------------

templates = Jinja2Templates(directory=TEMPLATES_DIR)

# ---------------------------
# Static folder
# ---------------------------

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

ALERTS_DB_PATH = os.getenv("PLANTAI_ALERTS_DB_PATH", os.path.join(DATASET_DIR, "local_alerts.json"))
alerts_lock = Lock()
HISTORY_DB_PATH = os.getenv("PLANTAI_HISTORY_DB_PATH", os.path.join(DATASET_DIR, "prediction_history.json"))
history_lock = Lock()
SHARED_LINKS_DB_PATH = os.getenv("PLANTAI_SHARED_LINKS_DB_PATH", os.path.join(DATASET_DIR, "shared_links.json"))
shared_links_lock = Lock()
USERS_DB_PATH = os.getenv("PLANTAI_USERS_DB_PATH", os.path.join(DATASET_DIR, "users.json"))
users_lock = Lock()
AUTH_SESSIONS_DB_PATH = os.getenv("PLANTAI_AUTH_SESSIONS_DB_PATH", os.path.join(DATASET_DIR, "auth_sessions.json"))
auth_sessions_lock = Lock()
AUTH_COOKIE_NAME = "plantai_auth"
AUTH_SESSION_DAYS = 14
OAUTH_STATE_COOKIE_NAME = "plantai_oauth_state"
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger("plantai")

REQUIRE_ADMIN_AUTH = os.getenv("REQUIRE_ADMIN_AUTH", "false").lower() == "true"
ADMIN_API_TOKEN = os.getenv("ADMIN_API_TOKEN", "")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
TEST_MODE = os.getenv("TEST_MODE", "false").lower() == "true"
model = _init_model()

def _check_admin_access(request: Request, payload: Optional[dict] = None):
    return auth_utils.check_admin_access(
        request=request,
        require_admin_auth=REQUIRE_ADMIN_AUTH,
        admin_api_token=ADMIN_API_TOKEN,
        admin_username=ADMIN_USERNAME,
        admin_password=ADMIN_PASSWORD,
        payload=payload,
    )


def _read_json_file(path, default_value):
    return storage_utils.read_json_file(path, default_value)


def _write_json_file(path, payload):
    storage_utils.write_json_file(path, payload)


def _read_users():
    return _read_json_file(USERS_DB_PATH, [])


def _write_users(users):
    _write_json_file(USERS_DB_PATH, users)


def _read_auth_sessions():
    return _read_json_file(AUTH_SESSIONS_DB_PATH, {})


def _write_auth_sessions(sessions):
    _write_json_file(AUTH_SESSIONS_DB_PATH, sessions)


def _hash_password(password, salt=None):
    return auth_utils.hash_password(password, salt=salt)


def _verify_password(password, password_hash, salt):
    return auth_utils.verify_password(password, password_hash, salt)


def _serialize_user(user):
    return auth_utils.serialize_user(user)


def _find_user_by_email(email):
    return auth_utils.find_user_by_email(email, _read_users, users_lock)


def _upsert_oauth_user(email, name, provider, provider_user_id=None):
    return auth_utils.upsert_oauth_user(
        email=email,
        name=name,
        provider=provider,
        provider_user_id=provider_user_id,
        read_users=_read_users,
        write_users=_write_users,
        users_lock=users_lock,
    )


def _create_auth_session(user_id):
    return auth_utils.create_auth_session(
        user_id=user_id,
        auth_session_days=AUTH_SESSION_DAYS,
        read_auth_sessions=_read_auth_sessions,
        write_auth_sessions=_write_auth_sessions,
        auth_sessions_lock=auth_sessions_lock,
    )


def _prune_and_get_session(token):
    return auth_utils.prune_and_get_session(
        token,
        read_auth_sessions=_read_auth_sessions,
        write_auth_sessions=_write_auth_sessions,
        auth_sessions_lock=auth_sessions_lock,
    )


def _clear_auth_session(token):
    return auth_utils.clear_auth_session(
        token,
        read_auth_sessions=_read_auth_sessions,
        write_auth_sessions=_write_auth_sessions,
        auth_sessions_lock=auth_sessions_lock,
    )


def get_current_user(request: Request):
    return auth_utils.get_current_user(
        request=request,
        auth_cookie_name=AUTH_COOKIE_NAME,
        prune_and_get_session_fn=_prune_and_get_session,
        read_users=_read_users,
        users_lock=users_lock,
    )


def get_google_oauth_config():
    return auth_utils.get_google_oauth_config()


def get_facebook_oauth_config():
    return auth_utils.get_facebook_oauth_config()


def exchange_google_code_for_tokens(code, redirect_uri, client_id, client_secret):
    return auth_utils.exchange_google_code_for_tokens(code, redirect_uri, client_id, client_secret)


def fetch_google_userinfo(access_token):
    return auth_utils.fetch_google_userinfo(access_token)


def exchange_facebook_code_for_tokens(code, redirect_uri, client_id, client_secret):
    return auth_utils.exchange_facebook_code_for_tokens(code, redirect_uri, client_id, client_secret)


def fetch_facebook_userinfo(access_token):
    return auth_utils.fetch_facebook_userinfo(access_token)


def build_auth_context(request: Request):
    return auth_utils.build_auth_context(
        request,
        get_current_user_fn=get_current_user,
        get_google_oauth_config_fn=get_google_oauth_config,
        get_facebook_oauth_config_fn=get_facebook_oauth_config,
    )


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = uuid.uuid4().hex[:8]
    started = perf_counter()
    try:
        response = await call_next(request)
        duration_ms = round((perf_counter() - started) * 1000, 2)
        logger.info(
            "request_id=%s method=%s path=%s status=%s duration_ms=%s",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms
        )
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception:
        logger.exception(
            "request_id=%s method=%s path=%s unhandled_exception=true",
            request_id,
            request.method,
            request.url.path
        )
        raise


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Hook point for external error trackers (Sentry, Datadog, etc.)
    logger.exception("global_exception path=%s error=%s", request.url.path, str(exc))
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "path": request.url.path}
    )


# ---------------------------
# Load Disease Knowledge Base
# ---------------------------

disease_db = {}
DISEASE_ADVICE_PATH = os.path.join(DATASET_DIR, "disease_advice.json")

if os.path.exists(DISEASE_ADVICE_PATH):
    with open(DISEASE_ADVICE_PATH) as f:
        disease_db = json.load(f)


def get_advice(disease):

    if disease in disease_db:
        return disease_db[disease]

    return {
        "cause": "Unknown disease cause",
        "treatment": "Consult agricultural expert",
        "prevention": "Maintain plant hygiene and monitoring"
    }


def calculate_environmental_risk(temperature_c=None, humidity_pct=None, precipitation_mm=None):

    risk_boost = 0.0
    factors = []

    if temperature_c is None and humidity_pct is None and precipitation_mm is None:
        return 0.0, "Weather unavailable: severity based only on visual model confidence.", factors

    if temperature_c is not None:
        if 18 <= temperature_c <= 32:
            risk_boost += 0.08
            factors.append("temperature in disease-favorable range")
        elif 10 <= temperature_c < 18 or 32 < temperature_c <= 38:
            risk_boost += 0.04
            factors.append("temperature moderately supports disease pressure")
        elif temperature_c < 8 or temperature_c > 42:
            risk_boost += 0.06
            factors.append("temperature stress can increase plant vulnerability")
        else:
            risk_boost += 0.02

    if humidity_pct is not None:
        if humidity_pct >= 85:
            risk_boost += 0.08
            factors.append("high humidity favors fungal/bacterial spread")
        elif humidity_pct >= 70:
            risk_boost += 0.04
            factors.append("moderate humidity supports pathogen activity")
        elif humidity_pct < 35:
            risk_boost += 0.03
            factors.append("low humidity can stress crops and reduce resilience")

    if precipitation_mm is not None:
        if precipitation_mm >= 5:
            risk_boost += 0.06
            factors.append("recent rain can increase leaf wetness and disease transmission")
        elif precipitation_mm > 0:
            risk_boost += 0.03
            factors.append("light rainfall may elevate surface moisture risk")

    if factors:
        risk_reason = "Environmental factors: " + "; ".join(factors) + "."
    else:
        risk_reason = "Environmental conditions show limited additional disease pressure."

    return min(0.25, risk_boost), risk_reason, factors


def derive_severity_from_score(score):
    if score >= 0.75:
        return "High"
    if score >= 0.45:
        return "Moderate"
    if score > 0:
        return "Low"
    return "None"


def _resolve_static_path(*parts):
    return os.path.join(STATIC_DIR, *parts)


def _public_static_path(*parts):
    return "/" + "/".join(("static", *parts))


def _normalize_within_days(value, default=30):
    try:
        normalized = int(value)
        return normalized if normalized >= 1 else default
    except (TypeError, ValueError):
        return default


def _validate_upload(file: UploadFile, request: Optional[Request] = None):
    filename = file.filename or ""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    if request is not None:
        content_length = request.headers.get("content-length")
        try:
            if content_length and int(content_length) > MAX_FILE_SIZE:
                raise HTTPException(status_code=413, detail="Uploaded file is too large")
        except ValueError:
            pass


def _contains_human_face(image_bgr):
    try:
        cascade_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        face_cascade = cv2.CascadeClassifier(cascade_path)
        if face_cascade.empty():
            return False
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        img_h, img_w = gray.shape[:2]
        min_dim = min(img_h, img_w)
        min_size = max(48, int(min_dim * 0.12))
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.08,
            minNeighbors=7,
            minSize=(min_size, min_size)
        )
        if len(faces) == 0:
            return False

        total_px = float(img_h * img_w) or 1.0
        ycrcb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2YCrCb)
        hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)

        for (x, y, w, h) in faces:
            area_ratio = float(w * h) / total_px
            if area_ratio < 0.015:
                continue

            aspect_ratio = float(w) / float(h or 1)
            if not 0.75 <= aspect_ratio <= 1.45:
                continue

            x2 = min(img_w, x + w)
            y2 = min(img_h, y + h)
            roi_ycrcb = ycrcb[y:y2, x:x2]
            roi_hsv = hsv[y:y2, x:x2]
            if roi_ycrcb.size == 0 or roi_hsv.size == 0:
                continue

            skin_mask_ycrcb = cv2.inRange(roi_ycrcb, (0, 133, 77), (255, 173, 127))
            skin_mask_hsv = cv2.inRange(roi_hsv, (0, 25, 40), (25, 255, 255))
            skin_mask = cv2.bitwise_and(skin_mask_ycrcb, skin_mask_hsv)
            skin_ratio = float(np.count_nonzero(skin_mask)) / float(skin_mask.size)
            if skin_ratio >= 0.08:
                return True
        return False
    except Exception:
        return False


def _has_leaf_like_region(image_bgr):
    """
    Heuristic validation to reject non-leaf photos before disease inference.
    Accepts green/yellow/brown leaf-like regions with minimum coverage.
    """
    try:
        hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
        mask_green = cv2.inRange(hsv, (25, 30, 25), (95, 255, 255))
        mask_yellow = cv2.inRange(hsv, (15, 30, 25), (35, 255, 255))
        mask_brown = cv2.inRange(hsv, (5, 40, 20), (20, 255, 210))
        mask = cv2.bitwise_or(mask_green, cv2.bitwise_or(mask_yellow, mask_brown))

        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        h, w = mask.shape[:2]
        total_px = float(h * w)
        covered_ratio = float(np.count_nonzero(mask)) / total_px if total_px else 0.0
        if covered_ratio < 0.05:
            return False

        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        if num_labels <= 1:
            return False
        largest_area = int(stats[1:, cv2.CC_STAT_AREA].max())
        largest_ratio = largest_area / total_px if total_px else 0.0
        return largest_ratio >= 0.03
    except Exception:
        return True


def _draw_boxes_with_visible_labels(image_bgr, results, class_names):
    """
    Draw detections while keeping label text fully inside image bounds.
    """
    annotated = image_bgr.copy()
    boxes = getattr(results, "boxes", None)
    if boxes is None or len(boxes) == 0:
        return annotated

    img_h, img_w = annotated.shape[:2]
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.8
    font_thickness = 2
    pad_x = 6
    pad_y = 5
    box_color = (0, 255, 80)
    text_color = (10, 10, 10)
    label_bg = (60, 255, 140)

    for i in range(len(boxes)):
        x1, y1, x2, y2 = map(int, boxes.xyxy[i])
        x1 = max(0, min(x1, img_w - 1))
        y1 = max(0, min(y1, img_h - 1))
        x2 = max(0, min(x2, img_w - 1))
        y2 = max(0, min(y2, img_h - 1))
        cv2.rectangle(annotated, (x1, y1), (x2, y2), box_color, 3)

        cls_id = int(boxes.cls[i]) if hasattr(boxes, "cls") else -1
        conf = float(boxes.conf[i]) if hasattr(boxes, "conf") else 0.0
        cls_name = class_names.get(cls_id, str(cls_id)) if isinstance(class_names, dict) else str(cls_id)
        label = f"{cls_name} {conf:.2f}"

        (text_w, text_h), baseline = cv2.getTextSize(label, font, font_scale, font_thickness)
        tag_w = text_w + (pad_x * 2)
        tag_h = text_h + (pad_y * 2)

        # Prefer above the box; if not enough room, place inside below top edge.
        tag_x1 = max(0, min(x1, img_w - tag_w))
        above_y1 = y1 - tag_h - 2
        if above_y1 >= 0:
            tag_y1 = above_y1
        else:
            tag_y1 = min(max(0, y1 + 2), max(0, img_h - tag_h))
        tag_x2 = min(img_w, tag_x1 + tag_w)
        tag_y2 = min(img_h, tag_y1 + tag_h)

        cv2.rectangle(annotated, (tag_x1, tag_y1), (tag_x2, tag_y2), label_bg, -1)
        text_x = tag_x1 + pad_x
        text_y = min(img_h - 2, tag_y1 + pad_y + text_h)
        cv2.putText(annotated, label, (text_x, text_y), font, font_scale, text_color, font_thickness, cv2.LINE_AA)

    return annotated


def fetch_weather(lat, lon):
    return field_service.fetch_weather(lat, lon)


def fetch_location_label(lat, lon):
    return field_service.fetch_location_label(lat, lon)


def _haversine_km(lat1, lon1, lat2, lon2):
    return field_service.haversine_km(lat1, lon1, lat2, lon2)


def _read_alert_cases(path=None):
    return history_service.read_cases(path or ALERTS_DB_PATH, _read_json_file)


def _write_alert_cases(path_or_cases, cases=None):
    alerts_path = ALERTS_DB_PATH if cases is None else path_or_cases
    alerts_cases = path_or_cases if cases is None else cases
    history_service.write_cases(alerts_path, alerts_cases, 1500, _write_json_file)


def _read_history_cases():
    return history_service.read_cases(HISTORY_DB_PATH, _read_json_file)


def _write_history_cases(cases):
    history_service.write_cases(HISTORY_DB_PATH, cases, 5000, _write_json_file)


def _read_shared_links():
    return history_service.read_links(SHARED_LINKS_DB_PATH, _read_json_file)


def _write_shared_links(data):
    history_service.write_links(SHARED_LINKS_DB_PATH, data, _write_json_file)


def create_shared_history_link(content_bytes, extension, media_type, within_days):
    return history_service.create_shared_history_link(
        content_bytes=content_bytes,
        extension=extension,
        media_type=media_type,
        within_days=within_days,
        static_dir=STATIC_DIR,
        shared_links_path=SHARED_LINKS_DB_PATH,
        shared_links_lock=shared_links_lock,
        read_links_fn=_read_shared_links,
        write_links_fn=_write_shared_links,
    )


def log_prediction_history(case):
    return history_service.log_prediction_history(
        case=case,
        history_path=HISTORY_DB_PATH,
        history_lock=history_lock,
        read_cases_fn=_read_history_cases,
        write_cases_fn=_write_history_cases,
    )


def summarize_prediction_history(device_id, within_days=30):
    return history_service.summarize_prediction_history(
        device_id=device_id,
        within_days=within_days,
        get_filtered_history_cases_fn=get_filtered_history_cases,
    )


def get_filtered_history_cases(device_id, within_days=30):
    return history_service.get_filtered_history_cases(
        device_id=device_id,
        within_days=within_days,
        history_path=HISTORY_DB_PATH,
        history_lock=history_lock,
        read_cases_fn=_read_history_cases,
    )


def build_history_csv_content(cases):
    return history_service.build_history_csv_content(cases)


def build_history_pdf_bytes(cases, within_days):
    return history_service.build_history_pdf_bytes(cases, within_days)


def log_local_alert_case(lat, lon, disease, severity, confidence):
    return field_service.log_local_alert_case(
        lat=lat,
        lon=lon,
        disease=disease,
        severity=severity,
        confidence=confidence,
        alerts_path=ALERTS_DB_PATH,
        alerts_lock=alerts_lock,
        read_alert_cases_fn=_read_alert_cases,
        write_alert_cases_fn=_write_alert_cases,
    )


def summarize_local_hotspot(lat, lon, radius_km=25, within_hours=168):
    return field_service.summarize_local_hotspot(
        lat=lat,
        lon=lon,
        alerts_path=ALERTS_DB_PATH,
        alerts_lock=alerts_lock,
        read_alert_cases_fn=_read_alert_cases,
        radius_km=radius_km,
        within_hours=within_hours,
    )


def fetch_nearby_stores(lat, lon, radius_m=6000, limit=8):
    return field_service.fetch_nearby_stores(lat, lon, radius_m=radius_m, limit=limit)


def build_chat_reply(
    message,
    disease="Unknown",
    severity="None",
    confidence=0.0,
    temperature_c=None,
    humidity_pct=None,
    precipitation_mm=None,
    risk_note=None
):
    return diagnosis_service.build_chat_reply(
        message=message,
        disease=disease,
        severity=severity,
        confidence=confidence,
        temperature_c=temperature_c,
        humidity_pct=humidity_pct,
        precipitation_mm=precipitation_mm,
        risk_note=risk_note,
        get_advice_fn=get_advice,
        calculate_environmental_risk_fn=calculate_environmental_risk,
    )


def build_treatment_plan(disease, severity, risk_note=None):
    return diagnosis_service.build_treatment_plan(disease, severity, risk_note=risk_note)


# ---------------------------
# Generate PDF Report
# ---------------------------

def generate_report(
    image_path,
    disease,
    confidence,
    severity,
    cause,
    treatment,
    prevention,
    location_name=None,
    temperature_c=None,
    humidity_pct=None,
    precipitation_mm=None,
    risk_note=None,
    risk_score=None
):
    return report_service.generate_report(
        image_path=image_path,
        disease=disease,
        confidence=confidence,
        severity=severity,
        cause=cause,
        treatment=treatment,
        prevention=prevention,
        resolve_static_path_fn=_resolve_static_path,
        public_static_path_fn=_public_static_path,
        location_name=location_name,
        temperature_c=temperature_c,
        humidity_pct=humidity_pct,
        precipitation_mm=precipitation_mm,
        risk_note=risk_note,
        risk_score=risk_score,
    )


@app.get("/api/auth/me")
async def auth_me(request: Request):
    return {
        "user": get_current_user(request),
        "oauth_providers": {
            "google": bool(get_google_oauth_config()),
            "facebook": bool(get_facebook_oauth_config())
        }
    }


@app.post("/api/auth/register")
async def auth_register(payload: dict):
    name = str(payload.get("name", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))

    if len(name) < 2:
        return JSONResponse(status_code=400, content={"error": "Name must be at least 2 characters"})
    if not EMAIL_REGEX.match(email):
        return JSONResponse(status_code=400, content={"error": "Enter a valid email address"})
    if len(password) < 6:
        return JSONResponse(status_code=400, content={"error": "Password must be at least 6 characters"})

    with users_lock:
        users = _read_users()
        if any(user.get("email") == email for user in users):
            return JSONResponse(status_code=409, content={"error": "An account with this email already exists"})

        hashed = _hash_password(password)
        user = {
            "id": uuid.uuid4().hex,
            "name": name,
            "email": email,
            "password_hash": hashed["hash"],
            "password_salt": hashed["salt"],
            "auth_provider": "password",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        users.append(user)
        _write_users(users)

    token, expires_at = _create_auth_session(user["id"])
    response = JSONResponse(content={"user": _serialize_user(user)})
    response.set_cookie(
        AUTH_COOKIE_NAME,
        token,
        httponly=True,
        samesite="lax",
        max_age=int((expires_at - datetime.now(timezone.utc)).total_seconds())
    )
    return response


@app.post("/api/auth/login")
async def auth_login(payload: dict):
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    user = _find_user_by_email(email)

    if not user:
        return JSONResponse(status_code=401, content={"error": "No account found for this email"})
    if user.get("auth_provider") != "password":
        return JSONResponse(status_code=400, content={"error": f"This account uses {user.get('auth_provider', 'social')} sign-in"})
    if not _verify_password(password, user.get("password_hash", ""), user.get("password_salt", "")):
        return JSONResponse(status_code=401, content={"error": "Incorrect password"})

    token, expires_at = _create_auth_session(user["id"])
    response = JSONResponse(content={"user": _serialize_user(user)})
    response.set_cookie(
        AUTH_COOKIE_NAME,
        token,
        httponly=True,
        samesite="lax",
        max_age=int((expires_at - datetime.now(timezone.utc)).total_seconds())
    )
    return response


@app.post("/api/auth/logout")
async def auth_logout(request: Request):
    token = request.cookies.get(AUTH_COOKIE_NAME)
    _clear_auth_session(token)
    response = JSONResponse(content={"ok": True})
    response.delete_cookie(AUTH_COOKIE_NAME)
    return response


@app.get("/api/auth/oauth/{provider}")
async def auth_oauth_placeholder(provider: str):
    provider = provider.lower()
    if provider == "google" and get_google_oauth_config():
        return JSONResponse(content={"message": "Google sign-in is configured. Use /api/auth/oauth/google/start to begin the flow."})
    if provider == "facebook" and get_facebook_oauth_config():
        return JSONResponse(content={"message": "Facebook sign-in is configured. Use /api/auth/oauth/facebook/start to begin the flow."})
    return JSONResponse(
        status_code=501,
        content={
            "error": f"{provider.title()} sign-in is not configured yet.",
            "hint": "Add provider client ID, secret, and redirect URI on the backend to enable OAuth."
        }
    )


@app.get("/api/auth/oauth/google/start")
async def auth_google_start():
    config = get_google_oauth_config()
    if not config:
        return JSONResponse(
            status_code=501,
            content={"error": "Google sign-in is not configured", "hint": "Set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI"}
        )

    state = secrets.token_urlsafe(24)
    query = urlparse.urlencode({
        "client_id": config["client_id"],
        "redirect_uri": config["redirect_uri"],
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "offline",
        "prompt": "select_account"
    })
    response = RedirectResponse(url=f"https://accounts.google.com/o/oauth2/v2/auth?{query}", status_code=302)
    response.set_cookie(
        OAUTH_STATE_COOKIE_NAME,
        state,
        httponly=True,
        samesite="lax",
        max_age=600
    )
    return response


@app.get("/api/auth/oauth/google/callback")
async def auth_google_callback(request: Request, code: str = "", state: str = "", error: str = ""):
    if error:
        return RedirectResponse(url=f"/?auth_error={urlparse.quote(error)}", status_code=302)

    expected_state = request.cookies.get(OAUTH_STATE_COOKIE_NAME)
    if not code or not state or not expected_state or not hmac.compare_digest(state, expected_state):
        response = RedirectResponse(url="/?auth_error=google_state_invalid", status_code=302)
        response.delete_cookie(OAUTH_STATE_COOKIE_NAME)
        return response

    config = get_google_oauth_config()
    if not config:
        response = RedirectResponse(url="/?auth_error=google_not_configured", status_code=302)
        response.delete_cookie(OAUTH_STATE_COOKIE_NAME)
        return response

    try:
        token_data = exchange_google_code_for_tokens(
            code=code,
            redirect_uri=config["redirect_uri"],
            client_id=config["client_id"],
            client_secret=config["client_secret"]
        )
        access_token = token_data.get("access_token", "")
        if not access_token:
            raise ValueError("Missing Google access token")

        userinfo = fetch_google_userinfo(access_token)
        email = str(userinfo.get("email", "")).strip().lower()
        if not email:
            raise ValueError("Google account did not return an email address")

        user = _upsert_oauth_user(
            email=email,
            name=userinfo.get("name") or userinfo.get("given_name") or "Google User",
            provider="google",
            provider_user_id=userinfo.get("sub")
        )
        session_token, expires_at = _create_auth_session(user["id"])

        response = RedirectResponse(url="/?auth=google_success", status_code=302)
        response.set_cookie(
            AUTH_COOKIE_NAME,
            session_token,
            httponly=True,
            samesite="lax",
            max_age=int((expires_at - datetime.now(timezone.utc)).total_seconds())
        )
        response.delete_cookie(OAUTH_STATE_COOKIE_NAME)
        return response
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
        logger.warning("google_oauth_callback_failed error=%s", str(exc))
        response = RedirectResponse(url="/?auth_error=google_login_failed", status_code=302)
        response.delete_cookie(OAUTH_STATE_COOKIE_NAME)
        return response


@app.get("/api/auth/oauth/facebook/start")
async def auth_facebook_start():
    config = get_facebook_oauth_config()
    if not config:
        return JSONResponse(
            status_code=501,
            content={"error": "Facebook sign-in is not configured", "hint": "Set FACEBOOK_CLIENT_ID, FACEBOOK_CLIENT_SECRET, FACEBOOK_REDIRECT_URI"}
        )

    state = secrets.token_urlsafe(24)
    query = urlparse.urlencode({
        "client_id": config["client_id"],
        "redirect_uri": config["redirect_uri"],
        "state": state,
        "scope": "email,public_profile",
        "response_type": "code"
    })
    response = RedirectResponse(url=f"https://www.facebook.com/v19.0/dialog/oauth?{query}", status_code=302)
    response.set_cookie(
        OAUTH_STATE_COOKIE_NAME,
        state,
        httponly=True,
        samesite="lax",
        max_age=600
    )
    return response


@app.get("/api/auth/oauth/facebook/callback")
async def auth_facebook_callback(request: Request, code: str = "", state: str = "", error: str = ""):
    if error:
        return RedirectResponse(url=f"/?auth_error={urlparse.quote(error)}", status_code=302)

    expected_state = request.cookies.get(OAUTH_STATE_COOKIE_NAME)
    if not code or not state or not expected_state or not hmac.compare_digest(state, expected_state):
        response = RedirectResponse(url="/?auth_error=facebook_state_invalid", status_code=302)
        response.delete_cookie(OAUTH_STATE_COOKIE_NAME)
        return response

    config = get_facebook_oauth_config()
    if not config:
        response = RedirectResponse(url="/?auth_error=facebook_not_configured", status_code=302)
        response.delete_cookie(OAUTH_STATE_COOKIE_NAME)
        return response

    try:
        token_data = exchange_facebook_code_for_tokens(
            code=code,
            redirect_uri=config["redirect_uri"],
            client_id=config["client_id"],
            client_secret=config["client_secret"]
        )
        access_token = token_data.get("access_token", "")
        if not access_token:
            raise ValueError("Missing Facebook access token")

        userinfo = fetch_facebook_userinfo(access_token)
        email = str(userinfo.get("email", "")).strip().lower()
        if not email:
            raise ValueError("Facebook account did not return an email address")

        user = _upsert_oauth_user(
            email=email,
            name=userinfo.get("name") or "Facebook User",
            provider="facebook",
            provider_user_id=userinfo.get("id")
        )
        session_token, expires_at = _create_auth_session(user["id"])

        response = RedirectResponse(url="/?auth=facebook_success", status_code=302)
        response.set_cookie(
            AUTH_COOKIE_NAME,
            session_token,
            httponly=True,
            samesite="lax",
            max_age=int((expires_at - datetime.now(timezone.utc)).total_seconds())
        )
        response.delete_cookie(OAUTH_STATE_COOKIE_NAME)
        return response
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
        logger.warning("facebook_oauth_callback_failed error=%s", str(exc))
        response = RedirectResponse(url="/?auth_error=facebook_login_failed", status_code=302)
        response.delete_cookie(OAUTH_STATE_COOKIE_NAME)
        return response


# ---------------------------
# Home Page
# ---------------------------

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):

    return templates.TemplateResponse(
        request,
        "index.html",
        build_auth_context(request)
    )


@app.get("/requirements", response_class=HTMLResponse)
async def requirements(request: Request):

    return templates.TemplateResponse(
        request,
        "requirements.html",
        build_auth_context(request)
    )


# ---------------------------
# Prediction Route
# ---------------------------

@app.post("/predict", response_class=HTMLResponse)
async def predict(
    request: Request,
    file: UploadFile = File(...),
    user_lat: str = Form(default=""),
    user_lon: str = Form(default=""),
    user_temp: str = Form(default=""),
    user_humidity: str = Form(default=""),
    user_precipitation: str = Form(default=""),
    user_location: str = Form(default=""),
    device_id: str = Form(default="")
):
    _validate_upload(file, request)

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Uploaded file is too large")

    if contents is None or len(contents) == 0:
        return templates.TemplateResponse(
            request,
            "index.html",
            {"error": "Invalid image uploaded", **build_auth_context(request)}
        )

    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    user_latitude = None
    user_longitude = None
    try:
        if user_lat and user_lon:
            user_latitude = float(user_lat)
            user_longitude = float(user_lon)
    except (TypeError, ValueError):
        user_latitude = None
        user_longitude = None

    if img is None:
        return templates.TemplateResponse(
            request,
            "index.html",
            {"error": "Could not read image", **build_auth_context(request)}
        )

    if _contains_human_face(img):
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "error": "Human face detected in the image. Please upload a clear close-up of a plant leaf only.",
                **build_auth_context(request)
            }
        )

    if not _has_leaf_like_region(img):
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "error": "Leaf not detected clearly. Please capture only the leaf in good lighting and try again.",
                **build_auth_context(request)
            }
        )

    # ---------------------------
    # YOLO Detection
    # ---------------------------
    temperature_c = diagnosis_service.parse_optional_float(user_temp)
    humidity_pct = diagnosis_service.parse_optional_float(user_humidity)
    precipitation_mm = diagnosis_service.parse_optional_float(user_precipitation)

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

    # ---------------------------
    # Return results
    # ---------------------------

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            **{k: v for k, v in prediction_context.items() if k != "results"},
            **build_auth_context(request)
        }
    )


# ---------------------------
# Live Video Detection
# ---------------------------

@app.post("/detect_video")
async def detect_video(file: UploadFile = File(...)):
    _validate_upload(file)

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Uploaded file is too large")

    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return Response(status_code=400)

    return Response(
        content=diagnosis_service.render_video_detection(img, model, _draw_boxes_with_visible_labels),
        media_type="image/jpeg"
    )


@app.post("/api/field-insights")
async def field_insights(payload: dict):
    lat = payload.get("lat")
    lon = payload.get("lon")

    try:
        lat = float(lat)
        lon = float(lon)
    except (TypeError, ValueError):
        return JSONResponse(status_code=400, content={"error": "Invalid location coordinates"})

    weather = fetch_weather(lat, lon)
    location_name = fetch_location_label(lat, lon)
    stores = fetch_nearby_stores(lat, lon)
    risk_boost, risk_reason, risk_factors = calculate_environmental_risk(
        temperature_c=weather.get("temperature_c"),
        humidity_pct=weather.get("humidity_pct"),
        precipitation_mm=weather.get("precipitation_mm")
    )
    hotspot = summarize_local_hotspot(lat, lon)

    return {
        "location": location_name,
        "weather": weather,
        "stores": stores,
        "environment": {
            "risk_boost": round(risk_boost, 3),
            "risk_reason": risk_reason,
            "risk_factors": risk_factors
        },
        "hotspot": hotspot
    }


@app.post("/api/chat")
async def chat(payload: dict):
    message = payload.get("message", "")
    disease = payload.get("disease", "Unknown")
    severity = payload.get("severity", "None")
    confidence = payload.get("confidence", 0.0)
    temperature_c = payload.get("temperature_c")
    humidity_pct = payload.get("humidity_pct")
    precipitation_mm = payload.get("precipitation_mm")
    risk_note = payload.get("risk_note")
    lang = str(payload.get("lang", "en")).lower()

    confidence = diagnosis_service.parse_optional_float(confidence) or 0.0
    temperature_c = diagnosis_service.parse_optional_float(temperature_c)
    humidity_pct = diagnosis_service.parse_optional_float(humidity_pct)
    precipitation_mm = diagnosis_service.parse_optional_float(precipitation_mm)

    if not str(message).strip():
        return JSONResponse(status_code=400, content={"error": "Message cannot be empty"})

    answer = build_chat_reply(
        message=message,
        disease=disease,
        severity=severity,
        confidence=confidence,
        temperature_c=temperature_c,
        humidity_pct=humidity_pct,
        precipitation_mm=precipitation_mm,
        risk_note=risk_note
    )

    if lang == "hi":
        answer = f"हिंदी सहायक: {answer}"
    return {"answer": answer}


@app.post("/api/treatment-plan")
async def treatment_plan(payload: dict):
    disease = payload.get("disease", "Unknown")
    severity = payload.get("severity", "None")
    risk_note = payload.get("risk_note")
    return {"plan": build_treatment_plan(disease, severity, risk_note=risk_note)}


@app.post("/api/history-summary")
async def history_summary(request: Request, payload: dict):
    _check_admin_access(request, payload)
    device_id = str(payload.get("device_id", "")).strip()
    within_days = _normalize_within_days(payload.get("within_days", 30))

    summary = summarize_prediction_history(device_id=device_id, within_days=within_days)
    return {"summary": summary}


@app.post("/api/history-export/csv")
async def history_export_csv(request: Request, payload: dict):
    _check_admin_access(request, payload)
    device_id = str(payload.get("device_id", "")).strip()
    within_days = _normalize_within_days(payload.get("within_days", 30))

    cases = get_filtered_history_cases(device_id=device_id, within_days=within_days)
    content = build_history_csv_content(cases)
    filename = f"plantai_history_{within_days}d.csv"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=content, media_type="text/csv", headers=headers)


@app.post("/api/history-export/pdf")
async def history_export_pdf(request: Request, payload: dict):
    _check_admin_access(request, payload)
    device_id = str(payload.get("device_id", "")).strip()
    within_days = _normalize_within_days(payload.get("within_days", 30))

    cases = get_filtered_history_cases(device_id=device_id, within_days=within_days)
    pdf_bytes = build_history_pdf_bytes(cases, within_days=within_days)
    filename = f"plantai_history_{within_days}d.pdf"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)


@app.post("/api/history-share")
async def history_share(request: Request, payload: dict):
    _check_admin_access(request, payload)
    device_id = str(payload.get("device_id", "")).strip()
    within_days = _normalize_within_days(payload.get("within_days", 30))
    export_kind = str(payload.get("kind", "csv")).lower()

    cases = get_filtered_history_cases(device_id=device_id, within_days=within_days)
    if export_kind == "pdf":
        content = build_history_pdf_bytes(cases, within_days=within_days)
        extension = "pdf"
        media_type = "application/pdf"
    else:
        content = build_history_csv_content(cases).encode("utf-8")
        extension = "csv"
        media_type = "text/csv"

    share_id, expires_at = create_shared_history_link(
        content_bytes=content,
        extension=extension,
        media_type=media_type,
        within_days=within_days
    )
    return {
        "share_path": f"/shared/history/{share_id}",
        "expires_at": expires_at,
        "kind": export_kind
    }


@app.get("/shared/history/{share_id}")
async def get_shared_history(request: Request, share_id: str):
    with shared_links_lock:
        links = _read_shared_links()
        meta = links.get(share_id)

    if not meta:
        return Response(content="Shared link not found", status_code=404)

    try:
        exp = datetime.fromisoformat(meta.get("expires_at", ""))
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return Response(content="Shared link invalid", status_code=400)

    if exp <= datetime.now(timezone.utc):
        return Response(content="Shared link has expired", status_code=410)

    file_path = meta.get("file_path")
    if not file_path or not os.path.exists(file_path):
        return Response(content="Shared export file is unavailable", status_code=404)

    with open(file_path, "rb") as f:
        content = f.read()

    headers = {"Content-Disposition": f'inline; filename="{meta.get("filename", "history_export")}"'}
    return Response(content=content, media_type=meta.get("media_type", "application/octet-stream"), headers=headers)

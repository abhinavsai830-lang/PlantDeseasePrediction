import os
import sys
import tempfile
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from fastapi.testclient import TestClient

TEST_ROOT = Path(tempfile.mkdtemp(prefix="plantai-tests-"))
os.environ["PLANTAI_STATIC_DIR"] = str(TEST_ROOT / "static")
os.environ["PLANTAI_DATASET_DIR"] = str(TEST_ROOT / "dataset")
os.environ["PLANTAI_ALERTS_DB_PATH"] = str(TEST_ROOT / "dataset" / "local_alerts.json")
os.environ["PLANTAI_HISTORY_DB_PATH"] = str(TEST_ROOT / "dataset" / "prediction_history.json")
os.environ["PLANTAI_SHARED_LINKS_DB_PATH"] = str(TEST_ROOT / "dataset" / "shared_links.json")
os.environ["PLANTAI_USERS_DB_PATH"] = str(TEST_ROOT / "dataset" / "users.json")
os.environ["PLANTAI_AUTH_SESSIONS_DB_PATH"] = str(TEST_ROOT / "dataset" / "auth_sessions.json")
os.environ["TEST_MODE"] = "true"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run  # noqa: E402
from run import app  # noqa: E402


client = TestClient(app)


def _dummy_image_bytes():
    img = np.full((220, 220, 3), 255, dtype=np.uint8)
    cv2.circle(img, (110, 110), 48, (0, 180, 0), -1)
    ok, buffer = cv2.imencode(".jpg", img)
    assert ok
    return BytesIO(buffer.tobytes())


def _non_leaf_image_bytes():
    # Blue-heavy image with no leaf-like region for validation guardrail.
    img = np.full((220, 220, 3), (220, 60, 30), dtype=np.uint8)
    ok, buffer = cv2.imencode(".jpg", img)
    assert ok
    return BytesIO(buffer.tobytes())


def _green_leaf_like_image():
    img = np.full((240, 240, 3), (35, 120, 35), dtype=np.uint8)
    cv2.ellipse(img, (120, 120), (65, 110), 15, 0, 360, (60, 170, 70), -1)
    return img


def _skin_like_face_image():
    img = np.full((240, 240, 3), 255, dtype=np.uint8)
    cv2.ellipse(img, (120, 120), (55, 70), 0, 0, 360, (120, 170, 210), -1)
    return img


def _damaged_leaf_like_image():
    img = np.full((260, 260, 3), (35, 120, 35), dtype=np.uint8)
    cv2.ellipse(img, (130, 130), (75, 110), 0, 0, 360, (55, 165, 70), -1)
    cv2.ellipse(img, (145, 135), (34, 58), 18, 0, 360, (45, 70, 95), -1)
    cv2.ellipse(img, (110, 110), (20, 30), -20, 0, 360, (55, 95, 150), -1)
    return img


def test_home_page_loads():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "PlantAI" in resp.text
    assert "History" in resp.text


def test_predict_flow_renders_results():
    files = {"file": ("leaf.jpg", _dummy_image_bytes(), "image/jpeg")}
    data = {"device_id": "test_device_smoke"}
    resp = client.post("/predict", files=files, data=data)
    assert resp.status_code == 200
    assert "Detection Results" in resp.text
    assert "Your Crops Dashboard" in resp.text


def test_predict_rejects_non_leaf_images():
    files = {"file": ("not_leaf.jpg", _non_leaf_image_bytes(), "image/jpeg")}
    data = {"device_id": "test_device_smoke"}
    resp = client.post("/predict", files=files, data=data)
    assert resp.status_code == 200
    assert "Leaf not detected clearly" in resp.text


def test_face_guard_ignores_leaf_false_positive_candidates():
    class DummyCascade:
        def empty(self):
            return False

        def detectMultiScale(self, *args, **kwargs):
            return np.array([[40, 30, 120, 160]])

    with patch.object(run.cv2, "CascadeClassifier", return_value=DummyCascade()):
        assert run._contains_human_face(_green_leaf_like_image()) is False


def test_face_guard_blocks_skin_tone_face_candidates():
    class DummyCascade:
        def empty(self):
            return False

        def detectMultiScale(self, *args, **kwargs):
            return np.array([[60, 40, 120, 150]])

    with patch.object(run.cv2, "CascadeClassifier", return_value=DummyCascade()):
        assert run._contains_human_face(_skin_like_face_image()) is True


def test_healthy_class_does_not_map_confidence_to_high_severity():
    context = run.diagnosis_service.analyze_prediction(
        image_bgr=np.full((220, 220, 3), (40, 180, 40), dtype=np.uint8),
        model=run._DummyModel(),
        draw_boxes_fn=run._draw_boxes_with_visible_labels,
        resolve_static_path_fn=run._resolve_static_path,
        public_static_path_fn=run._public_static_path,
        calculate_environmental_risk_fn=run.calculate_environmental_risk,
        derive_severity_fn=run.derive_severity_from_score,
        fetch_location_label_fn=run.fetch_location_label,
        log_local_alert_case_fn=lambda **kwargs: None,
        log_prediction_history_fn=lambda payload: None,
        get_advice_fn=lambda disease: {
            "cause": "Healthy leaf.",
            "treatment": "No treatment required.",
            "prevention": "Normal care only.",
        },
        generate_report_fn=lambda *args, **kwargs: "/static/report_test.pdf",
        temperature_c=None,
        humidity_pct=None,
        precipitation_mm=None,
        logger=None,
    )
    assert context["severity"] == "None"
    assert context["severity_display"] == "Healthy"
    assert context["environmental_risk_index"] == 0.0
    assert "healthy leaf" in context["risk_reason"].lower()


def test_healthy_class_with_visible_damage_gets_severity():
    context = run.diagnosis_service.analyze_prediction(
        image_bgr=_damaged_leaf_like_image(),
        model=run._DummyModel(),
        draw_boxes_fn=run._draw_boxes_with_visible_labels,
        resolve_static_path_fn=run._resolve_static_path,
        public_static_path_fn=run._public_static_path,
        calculate_environmental_risk_fn=run.calculate_environmental_risk,
        derive_severity_fn=run.derive_severity_from_score,
        fetch_location_label_fn=run.fetch_location_label,
        log_local_alert_case_fn=lambda **kwargs: None,
        log_prediction_history_fn=lambda payload: None,
        get_advice_fn=lambda disease: {
            "cause": "Healthy leaf.",
            "treatment": "No treatment required.",
            "prevention": "Normal care only.",
        },
        generate_report_fn=lambda *args, **kwargs: "/static/report_test.pdf",
        temperature_c=None,
        humidity_pct=None,
        precipitation_mm=None,
        logger=None,
    )
    assert context["severity"] in {"Low", "Moderate", "High"}
    assert context["severity_display"] == context["severity"]
    assert "visible leaf damage" in context["risk_reason"].lower()


def test_history_summary_api():
    payload = {"device_id": "test_device_smoke", "within_days": 30}
    resp = client.post("/api/history-summary", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert "summary" in body
    assert "severity_counts" in body["summary"]


def test_field_insights_api_returns_payload_without_crashing():
    resp = client.post("/api/field-insights", json={"lat": 17.385, "lon": 78.4867})
    assert resp.status_code == 200
    body = resp.json()
    assert "location" in body
    assert "weather" in body
    assert "stores" in body
    assert "hotspot" in body


def test_chat_api():
    payload = {"message": "what is the cause?", "disease": "Tomato_Blight"}
    resp = client.post("/api/chat", json=payload)
    assert resp.status_code == 200
    assert "answer" in resp.json()


def test_auth_register_login_logout_flow():
    email = f"tester_{os.getpid()}@example.com"

    register_resp = client.post(
        "/api/auth/register",
        json={"name": "Tester", "email": email, "password": "secret123"}
    )
    assert register_resp.status_code == 200
    assert register_resp.json()["user"]["email"] == email

    me_resp = client.get("/api/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["user"]["email"] == email

    logout_resp = client.post("/api/auth/logout")
    assert logout_resp.status_code == 200

    me_after_logout = client.get("/api/auth/me")
    assert me_after_logout.status_code == 200
    assert me_after_logout.json()["user"] is None

    login_resp = client.post(
        "/api/auth/login",
        json={"email": email, "password": "secret123"}
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["user"]["name"] == "Tester"


def test_google_oauth_start_redirects_when_configured():
    with patch.object(run, "get_google_oauth_config", return_value={
        "client_id": "google-client-id",
        "client_secret": "google-secret",
        "redirect_uri": "http://testserver/api/auth/oauth/google/callback"
    }):
        resp = client.get("/api/auth/oauth/google/start", follow_redirects=False)
        assert resp.status_code == 302
        assert "accounts.google.com" in resp.headers["location"]
        assert run.OAUTH_STATE_COOKIE_NAME in client.cookies


def test_google_oauth_callback_creates_session():
    with patch.object(run, "get_google_oauth_config", return_value={
        "client_id": "google-client-id",
        "client_secret": "google-secret",
        "redirect_uri": "http://testserver/api/auth/oauth/google/callback"
    }):
        start_resp = client.get("/api/auth/oauth/google/start", follow_redirects=False)
        assert start_resp.status_code == 302
        state = client.cookies.get(run.OAUTH_STATE_COOKIE_NAME)
        assert state

        with patch.object(run, "exchange_google_code_for_tokens", return_value={"access_token": "access-token"}), \
             patch.object(run, "fetch_google_userinfo", return_value={
                 "sub": "google-user-123",
                 "email": "google_user@example.com",
                 "name": "Google Tester"
             }):
            callback_resp = client.get(
                "/api/auth/oauth/google/callback",
                params={"code": "oauth-code", "state": state},
                follow_redirects=False
            )

        assert callback_resp.status_code == 302
        assert callback_resp.headers["location"] == "/?auth=google_success"

        me_resp = client.get("/api/auth/me")
        assert me_resp.status_code == 200
        assert me_resp.json()["user"]["email"] == "google_user@example.com"


def test_facebook_oauth_start_redirects_when_configured():
    with patch.object(run, "get_facebook_oauth_config", return_value={
        "client_id": "facebook-client-id",
        "client_secret": "facebook-secret",
        "redirect_uri": "http://testserver/api/auth/oauth/facebook/callback"
    }):
        resp = client.get("/api/auth/oauth/facebook/start", follow_redirects=False)
        assert resp.status_code == 302
        assert "facebook.com" in resp.headers["location"]
        assert run.OAUTH_STATE_COOKIE_NAME in client.cookies


def test_facebook_oauth_callback_creates_session():
    with patch.object(run, "get_facebook_oauth_config", return_value={
        "client_id": "facebook-client-id",
        "client_secret": "facebook-secret",
        "redirect_uri": "http://testserver/api/auth/oauth/facebook/callback"
    }):
        start_resp = client.get("/api/auth/oauth/facebook/start", follow_redirects=False)
        assert start_resp.status_code == 302
        state = client.cookies.get(run.OAUTH_STATE_COOKIE_NAME)
        assert state

        with patch.object(run, "exchange_facebook_code_for_tokens", return_value={"access_token": "facebook-token"}), \
             patch.object(run, "fetch_facebook_userinfo", return_value={
                 "id": "facebook-user-123",
                 "email": "facebook_user@example.com",
                 "name": "Facebook Tester"
             }):
            callback_resp = client.get(
                "/api/auth/oauth/facebook/callback",
                params={"code": "oauth-code", "state": state},
                follow_redirects=False
            )

        assert callback_resp.status_code == 302
        assert callback_resp.headers["location"] == "/?auth=facebook_success"

        me_resp = client.get("/api/auth/me")
        assert me_resp.status_code == 200
        assert me_resp.json()["user"]["email"] == "facebook_user@example.com"


def test_predict_rejects_oversized_upload():
    with patch.object(run, "MAX_FILE_SIZE", 32):
        files = {"file": ("leaf.jpg", BytesIO(b"x" * 64), "image/jpeg")}
        resp = client.post("/predict", files=files, data={"device_id": "test_device_smoke"})
    assert resp.status_code == 413
    assert resp.json()["detail"] == "Uploaded file is too large"


def test_shared_history_download_does_not_require_admin_auth():
    share_id, _ = run.create_shared_history_link(b"Timestamp,Disease\n", "csv", "text/csv", within_days=7)
    with patch.object(run, "REQUIRE_ADMIN_AUTH", True):
        resp = client.get(f"/shared/history/{share_id}")
    assert resp.status_code == 200
    assert resp.text.startswith("Timestamp,Disease")

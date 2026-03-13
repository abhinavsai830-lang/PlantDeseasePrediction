import uuid
from datetime import datetime, timezone

import cv2
import numpy as np


def parse_optional_float(value):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def is_healthy_prediction(disease, advice=None):
    disease_text = str(disease or "").strip().lower()
    cause_text = str((advice or {}).get("cause", "")).strip().lower()
    treatment_text = str((advice or {}).get("treatment", "")).strip().lower()

    if "healthy" in disease_text:
        return True
    if cause_text.startswith("healthy leaf"):
        return True
    if "no treatment required" in treatment_text:
        return True
    return False


def estimate_leaf_damage_ratio(image_bgr):
    try:
        hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)

        leaf_green = cv2.inRange(hsv, (25, 25, 25), (100, 255, 255))
        leaf_yellow = cv2.inRange(hsv, (15, 20, 25), (35, 255, 255))
        leaf_brown = cv2.inRange(hsv, (5, 35, 15), (22, 255, 210))
        leaf_mask = cv2.bitwise_or(leaf_green, cv2.bitwise_or(leaf_yellow, leaf_brown))

        kernel = np.ones((5, 5), np.uint8)
        leaf_mask = cv2.morphologyEx(leaf_mask, cv2.MORPH_OPEN, kernel)
        leaf_mask = cv2.morphologyEx(leaf_mask, cv2.MORPH_CLOSE, kernel)

        leaf_pixels = float(np.count_nonzero(leaf_mask))
        if leaf_pixels < 500:
            return 0.0

        damage_brown = cv2.inRange(hsv, (5, 45, 10), (25, 255, 185))
        damage_yellow = cv2.inRange(hsv, (12, 35, 40), (38, 255, 235))
        damage_dark = cv2.inRange(hsv, (0, 0, 0), (180, 120, 85))
        damage_mask = cv2.bitwise_or(damage_brown, cv2.bitwise_or(damage_yellow, damage_dark))
        damage_mask = cv2.bitwise_and(damage_mask, leaf_mask)

        damage_pixels = float(np.count_nonzero(damage_mask))
        return damage_pixels / leaf_pixels
    except Exception:
        return 0.0


def build_chat_reply(
    message,
    disease,
    severity,
    confidence,
    temperature_c,
    humidity_pct,
    precipitation_mm,
    risk_note,
    get_advice_fn,
    calculate_environmental_risk_fn,
):
    m = (message or "").strip().lower()
    advice = get_advice_fn(disease)
    temp_text = f"{temperature_c:.1f} C" if isinstance(temperature_c, (int, float)) else "unknown"
    humidity_text = f"{humidity_pct:.0f}%" if isinstance(humidity_pct, (int, float)) else "unknown"
    rain_text = f"{precipitation_mm:.1f} mm" if isinstance(precipitation_mm, (int, float)) else "unknown"

    if any(word in m for word in ["treat", "treatment", "medicine", "spray", "cure"]):
        return f"For {disease}, recommended action: {advice['treatment']}"
    if any(word in m for word in ["prevent", "prevention", "avoid", "future"]):
        return f"Prevention guidance: {advice['prevention']}"
    if any(word in m for word in ["cause", "why", "reason"]):
        return f"Likely cause: {advice['cause']}"
    if any(word in m for word in ["severity", "serious", "danger"]):
        return (
            f"Current severity is {severity} with model confidence {confidence:.2f}. "
            f"Weather context: {temp_text}, humidity {humidity_text}, rainfall {rain_text}."
        )
    if any(word in m for word in ["temperature", "weather", "climate", "heat", "humidity", "rain"]):
        risk_boost, reason, _ = calculate_environmental_risk_fn(temperature_c, humidity_pct, precipitation_mm)
        return f"Weather context: temp {temp_text}, humidity {humidity_text}, rainfall {rain_text}. Risk modifier: +{risk_boost:.2f}. {reason}"
    if any(word in m for word in ["next", "action", "priority", "urgent"]):
        return (
            f"Priority actions: 1) follow treatment immediately, 2) remove severely infected leaves, "
            f"3) monitor nearby plants daily for 7 days. {risk_note or ''}".strip()
        )

    return (
        f"I can help with diagnosis details for {disease}. Ask about cause, treatment, prevention, "
        f"severity interpretation, weather impact, or immediate action priorities."
    )


def build_treatment_plan(disease, severity, risk_note=None):
    emergency = severity == "High"
    plan = [
        {"day": "Day 1", "task": f"Confirm symptoms on multiple leaves and isolate most affected {disease} plants."},
        {"day": "Day 2", "task": "Apply recommended treatment dose in the early morning/evening."},
        {"day": "Day 3", "task": "Check spread progression and remove severely damaged leaves."},
        {"day": "Day 4", "task": "Recheck moisture control, drainage, and airflow around crop canopy."},
        {"day": "Day 5", "task": "Inspect nearby plants for early-stage symptoms and start preventive spray if needed."},
        {"day": "Day 6", "task": "Review treatment response and compare lesion growth with Day 1 photos."},
        {"day": "Day 7", "task": "Finalize follow-up decision: continue, rotate treatment, or escalate to expert."},
    ]
    if emergency:
        plan.insert(1, {"day": "Day 1 (Urgent)", "task": "Start first treatment within 12-24 hours to reduce spread risk."})
    if risk_note:
        plan.append({"day": "Weather Note", "task": risk_note})
    return plan


def generate_heatmap(image_bgr, results, resolve_static_path_fn, public_static_path_fn, logger=None):
    try:
        heatmap = np.zeros(image_bgr.shape[:2], dtype=np.float32)
        if results.boxes is not None and len(results.boxes) > 0:
            for box in results.boxes:
                conf = float(box.conf[0])
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                heatmap[y1:y2, x1:x2] += conf

        heatmap = cv2.normalize(heatmap, None, 0, 255, cv2.NORM_MINMAX)
        heatmap = np.uint8(heatmap)
        heatmap_color = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
        overlay = cv2.addWeighted(image_bgr, 0.6, heatmap_color, 0.4, 0)

        filename = f"{uuid.uuid4()}_heatmap.jpg"
        path = resolve_static_path_fn(filename)
        cv2.imwrite(path, overlay)
        return public_static_path_fn(filename)
    except Exception as exc:
        if logger:
            logger.warning("heatmap_generation_failed error=%s", str(exc))
        return None


def analyze_prediction(
    image_bgr,
    model,
    draw_boxes_fn,
    resolve_static_path_fn,
    public_static_path_fn,
    calculate_environmental_risk_fn,
    derive_severity_fn,
    fetch_location_label_fn,
    log_local_alert_case_fn,
    log_prediction_history_fn,
    get_advice_fn,
    generate_report_fn,
    user_location="",
    user_latitude=None,
    user_longitude=None,
    temperature_c=None,
    humidity_pct=None,
    precipitation_mm=None,
    device_id="",
    logger=None,
):
    results = model(image_bgr)[0]
    annotated = draw_boxes_fn(image_bgr, results, model.names)

    image_filename = f"{uuid.uuid4()}.jpg"
    image_path = resolve_static_path_fn(image_filename)
    cv2.imwrite(image_path, annotated)

    disease = "Unknown"
    confidence = 0.0
    if results.boxes is not None and len(results.boxes) > 0:
        best = results.boxes.conf.argmax()
        cls = int(results.boxes.cls[best])
        conf = float(results.boxes.conf[best])
        disease = model.names[cls]
        confidence = round(conf, 2)

    advice = get_advice_fn(disease)
    healthy_prediction = is_healthy_prediction(disease, advice=advice)
    damage_ratio = estimate_leaf_damage_ratio(image_bgr)

    risk_boost, risk_reason, risk_factors = calculate_environmental_risk_fn(
        temperature_c=temperature_c,
        humidity_pct=humidity_pct,
        precipitation_mm=precipitation_mm,
    )
    if healthy_prediction and damage_ratio < 0.08:
        adjusted_risk_score = 0.0
        environmental_risk_index = 0.0
        severity = "None"
        severity_display = "Healthy"
        risk_reason = "Model indicates a healthy leaf. No disease severity detected."
        risk_factors = []
    else:
        if healthy_prediction:
            if damage_ratio >= 0.22:
                adjusted_risk_score = 0.78
            elif damage_ratio >= 0.14:
                adjusted_risk_score = 0.58
            else:
                adjusted_risk_score = 0.32
            environmental_risk_index = round(adjusted_risk_score * 100, 1)
            severity = derive_severity_fn(adjusted_risk_score)
            severity_display = severity
            risk_reason = (
                f"Healthy class predicted, but visible leaf damage covers about {damage_ratio * 100:.0f}% "
                "of the detected foliage area."
            )
            risk_factors = ["visual lesion or stress pattern detected"]
        else:
            adjusted_risk_score = min(1.0, confidence + risk_boost)
            environmental_risk_index = round(adjusted_risk_score * 100, 1)
            severity = derive_severity_fn(adjusted_risk_score)
            severity_display = severity

    location_name = user_location or None
    if not location_name and user_latitude is not None and user_longitude is not None:
        try:
            location_name = fetch_location_label_fn(user_latitude, user_longitude)
        except (TypeError, ValueError):
            location_name = None

    if severity in ("High", "Moderate") and user_latitude is not None and user_longitude is not None:
        log_local_alert_case_fn(
            lat=user_latitude,
            lon=user_longitude,
            disease=disease,
            severity=severity,
            confidence=confidence,
        )

    log_prediction_history_fn({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "device_id": device_id or "",
        "disease": disease,
        "severity": severity,
        "confidence": confidence,
        "location_name": location_name,
        "lat": user_latitude,
        "lon": user_longitude,
        "temperature_c": temperature_c,
        "humidity_pct": humidity_pct,
        "precipitation_mm": precipitation_mm,
        "risk_reason": risk_reason,
        "environmental_risk_index": environmental_risk_index,
    })

    cause = advice["cause"]
    treatment = advice["treatment"]
    prevention = advice["prevention"]

    heatmap_file = generate_heatmap(
        image_bgr,
        results,
        resolve_static_path_fn=resolve_static_path_fn,
        public_static_path_fn=public_static_path_fn,
        logger=logger,
    )
    report_path = generate_report_fn(
        image_path,
        disease,
        confidence,
        severity,
        cause,
        treatment,
        prevention,
        location_name=location_name,
        temperature_c=temperature_c,
        humidity_pct=humidity_pct,
        precipitation_mm=precipitation_mm,
        risk_note=risk_reason,
        risk_score=environmental_risk_index,
    )

    return {
        "orig_path": public_static_path_fn(image_filename),
        "heatmap": heatmap_file,
        "disease": disease,
        "confidence": confidence,
        "severity": severity,
        "severity_display": severity_display,
        "suggestion": treatment,
        "cause": cause,
        "treatment": treatment,
        "prevention": prevention,
        "report_path": report_path,
        "location_name": location_name,
        "temperature_c": temperature_c,
        "humidity_pct": humidity_pct,
        "precipitation_mm": precipitation_mm,
        "risk_reason": risk_reason,
        "risk_factors": risk_factors,
        "environmental_risk_index": environmental_risk_index,
        "user_lat": user_latitude,
        "user_lon": user_longitude,
        "results": results,
    }


def render_video_detection(image_bgr, model, draw_boxes_fn):
    results = model(image_bgr)[0]
    annotated = draw_boxes_fn(image_bgr, results, model.names)
    _, buffer = cv2.imencode(".jpg", annotated)
    return buffer.tobytes()

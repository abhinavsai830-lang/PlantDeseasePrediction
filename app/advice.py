def generate_advice(disease, confidence):
    if confidence < 0.6:
        severity = "Low"
    elif confidence < 0.85:
        severity = "Moderate"
    else:
        severity = "High"

    suggestion = f"The model detected {disease} with {confidence:.2f} confidence. "

    if severity == "High":
        suggestion += "Immediate treatment recommended."
    elif severity == "Moderate":
        suggestion += "Monitor and apply preventive care."
    else:
        suggestion += "Confidence low. Consider re-uploading image."

    return severity, suggestion

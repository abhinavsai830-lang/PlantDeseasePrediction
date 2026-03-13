import json
import os


def read_json_file(path, default_value):
    if not os.path.exists(path):
        return default_value
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(default_value, list) and isinstance(data, list):
            return data
        if isinstance(default_value, dict) and isinstance(data, dict):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return default_value


def write_json_file(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=True)

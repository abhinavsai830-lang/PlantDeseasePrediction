import base64
import hashlib
import hmac
import json
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from urllib import parse as urlparse
from urllib import request as urlrequest

from fastapi import HTTPException, Request


def parse_basic_auth(auth_header):
    if not auth_header or not auth_header.startswith("Basic "):
        return None, None
    try:
        token = auth_header.split(" ", 1)[1].strip()
        decoded = base64.b64decode(token).decode("utf-8")
        username, password = decoded.split(":", 1)
        return username, password
    except Exception:
        return None, None


def check_admin_access(
    request: Request,
    require_admin_auth: bool,
    admin_api_token: str,
    admin_username: str,
    admin_password: str,
    payload=None,
):
    if not require_admin_auth:
        return

    payload = payload or {}
    token_candidates = [
        request.headers.get("x-admin-token"),
        request.query_params.get("token"),
        payload.get("admin_token"),
    ]

    if admin_api_token and any(t == admin_api_token for t in token_candidates if t):
        return

    user, pwd = parse_basic_auth(request.headers.get("authorization"))
    if admin_password and user == admin_username and pwd == admin_password:
        return

    raise HTTPException(status_code=401, detail="Admin authentication required")


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120000,
    ).hex()
    return {"salt": salt, "hash": password_hash}


def verify_password(password, password_hash, salt):
    candidate = hash_password(password, salt=salt)["hash"]
    return hmac.compare_digest(candidate, password_hash)


def serialize_user(user):
    return {
        "id": user["id"],
        "name": user.get("name") or "Farmer",
        "email": user["email"],
        "auth_provider": user.get("auth_provider", "password"),
        "created_at": user.get("created_at"),
    }


def find_user_by_email(email, read_users, users_lock):
    normalized = (email or "").strip().lower()
    with users_lock:
        for user in read_users():
            if user.get("email") == normalized:
                return user
    return None


def upsert_oauth_user(email, name, provider, read_users, write_users, users_lock, provider_user_id=None):
    normalized = (email or "").strip().lower()
    display_name = (name or "").strip() or normalized.split("@")[0] or "Farmer"
    with users_lock:
        users = read_users()
        for user in users:
            if user.get("email") == normalized:
                user["name"] = display_name
                user["auth_provider"] = provider
                if provider_user_id:
                    user["provider_user_id"] = provider_user_id
                write_users(users)
                return user

        user = {
            "id": uuid.uuid4().hex,
            "name": display_name,
            "email": normalized,
            "password_hash": "",
            "password_salt": "",
            "auth_provider": provider,
            "provider_user_id": provider_user_id or "",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        users.append(user)
        write_users(users)
        return user


def create_auth_session(user_id, auth_session_days, read_auth_sessions, write_auth_sessions, auth_sessions_lock):
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=auth_session_days)
    with auth_sessions_lock:
        sessions = read_auth_sessions()
        sessions[token] = {
            "user_id": user_id,
            "created_at": now.isoformat(),
            "expires_at": expires_at.isoformat(),
        }
        write_auth_sessions(sessions)
    return token, expires_at


def prune_and_get_session(token, read_auth_sessions, write_auth_sessions, auth_sessions_lock):
    if not token:
        return None

    now = datetime.now(timezone.utc)
    active_session = None
    with auth_sessions_lock:
        sessions = read_auth_sessions()
        cleaned = {}
        for session_token, meta in sessions.items():
            try:
                expires_at = datetime.fromisoformat(meta.get("expires_at", ""))
                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=timezone.utc)
            except (TypeError, ValueError):
                continue
            if expires_at > now:
                cleaned[session_token] = meta
                if session_token == token:
                    active_session = meta
        if cleaned != sessions:
            write_auth_sessions(cleaned)
    return active_session


def clear_auth_session(token, read_auth_sessions, write_auth_sessions, auth_sessions_lock):
    if not token:
        return
    with auth_sessions_lock:
        sessions = read_auth_sessions()
        if token in sessions:
            sessions.pop(token, None)
            write_auth_sessions(sessions)


def get_current_user(request: Request, auth_cookie_name, prune_and_get_session_fn, read_users, users_lock):
    token = request.cookies.get(auth_cookie_name)
    session_meta = prune_and_get_session_fn(token)
    if not session_meta:
        return None

    user_id = session_meta.get("user_id")
    with users_lock:
        for user in read_users():
            if user.get("id") == user_id:
                return serialize_user(user)
    return None


def get_google_oauth_config():
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI", "").strip()
    if not all([client_id, client_secret, redirect_uri]):
        return None
    return {
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
    }


def get_facebook_oauth_config():
    client_id = os.getenv("FACEBOOK_CLIENT_ID", "").strip()
    client_secret = os.getenv("FACEBOOK_CLIENT_SECRET", "").strip()
    redirect_uri = os.getenv("FACEBOOK_REDIRECT_URI", "").strip()
    if not all([client_id, client_secret, redirect_uri]):
        return None
    return {
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
    }


def exchange_google_code_for_tokens(code, redirect_uri, client_id, client_secret):
    payload = urlparse.urlencode({
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode("utf-8")
    req = urlrequest.Request(
        "https://oauth2.googleapis.com/token",
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urlrequest.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_google_userinfo(access_token):
    req = urlrequest.Request(
        "https://openidconnect.googleapis.com/v1/userinfo",
        headers={"Authorization": f"Bearer {access_token}", "User-Agent": "PlantAI/1.0"},
    )
    with urlrequest.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def exchange_facebook_code_for_tokens(code, redirect_uri, client_id, client_secret):
    query = urlparse.urlencode({
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "code": code,
    })
    req = urlrequest.Request(
        f"https://graph.facebook.com/v19.0/oauth/access_token?{query}",
        headers={"User-Agent": "PlantAI/1.0"},
    )
    with urlrequest.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_facebook_userinfo(access_token):
    query = urlparse.urlencode({
        "fields": "id,name,email",
        "access_token": access_token,
    })
    req = urlrequest.Request(
        f"https://graph.facebook.com/me?{query}",
        headers={"User-Agent": "PlantAI/1.0"},
    )
    with urlrequest.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_auth_context(request: Request, get_current_user_fn, get_google_oauth_config_fn, get_facebook_oauth_config_fn):
    return {
        "auth_user": get_current_user_fn(request),
        "oauth_providers": {
            "google": bool(get_google_oauth_config_fn()),
            "facebook": bool(get_facebook_oauth_config_fn()),
        },
    }

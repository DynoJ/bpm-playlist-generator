# playlist_gen/Spotify/spotify_helper.py
import requests
from flask import session, redirect, url_for
from functools import wraps
import os
import base64
import json


def make_spotify_request(method, url, headers=None, data=None, params=None, json_data=None):
    """
    Make a Spotify API request and handle token expiration.
    If expired, attempt to refresh token, else redirect to login.
    """
    if headers is None:
        headers = {"Authorization": f"Bearer {session.get('spotify_access_token')}", "Content-Type": "application/json"}

    response = requests.request(method, url, headers=headers, data=data, params=params, json=json_data)

    if response.status_code == 401:
        # Token expired or invalid
        refreshed = refresh_spotify_token()
        if refreshed:
            headers["Authorization"] = f"Bearer {session.get('spotify_access_token')}"
            response = requests.request(method, url, headers=headers, data=data, params=params, json=json_data)
            if response.status_code == 401:
                session.clear()
                return redirect(url_for("main.launch"))
        else:
            session.clear()
            return redirect(url_for("main.launch"))

    return response


def refresh_spotify_token():
    """
    Attempt to refresh the Spotify access token using the stored refresh token.
    Returns True if refreshed, False otherwise.
    """
    refresh_token = session.get("spotify_refresh_token")
    if not refresh_token:
        return False

    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    token_url = "https://accounts.spotify.com/api/token"
    auth_str = f"{client_id}:{client_secret}"
    b64_auth = base64.b64encode(auth_str.encode()).decode()

    headers = {
        "Authorization": f"Basic {b64_auth}",
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token
    }

    response = requests.post(token_url, headers=headers, data=data)
    if response.status_code != 200:
        return False

    tokens = response.json()
    access_token = tokens.get("access_token")
    if access_token:
        session["spotify_access_token"] = access_token
        return True
    return False


def require_spotify_session(f):
    """
    Decorator to ensure Spotify session exists.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("spotify_access_token") or not session.get("spotify_user_id"):
            return redirect(url_for("main.launch"))
        return f(*args, **kwargs)

    return decorated_function

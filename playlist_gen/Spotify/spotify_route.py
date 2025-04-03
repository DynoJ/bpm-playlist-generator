# playlist_gen/spotify_routes.py
import os
import requests
import base64
import urllib.parse
from dotenv import load_dotenv
from flask import Blueprint, session, redirect, request, url_for
from flask_login import login_user
from firebase_admin import firestore

spotify_bp = Blueprint("spotify", __name__)
db = firestore.client()

load_dotenv()
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:5000/spotify/callback")

@spotify_bp.route("/login")
def login():
    """Redirect user to Spotify's authorization page."""
    scope = "user-read-email playlist-modify-private playlist-modify-public"
    state = "someRandomState123"  # For real usage, generate a random state
    session["spotify_auth_state"] = state

    params = {
        "client_id": CLIENT_ID,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": scope,
        "state": state
    }

    url = "https://accounts.spotify.com/authorize?" + urllib.parse.urlencode(params)
    return redirect(url)

@spotify_bp.route("/callback")
def callback():
    """Exchange the authorization code for an access token and refresh token."""
    code = request.args.get("code")
    state = request.args.get("state")

    # Verify state
    if not state or state != session.get("spotify_auth_state"):
        return "State mismatch. Potential CSRF attack.", 400

    # Clear the stored state
    session.pop("spotify_auth_state", None)

    # Exchange code for token
    token_url = "https://accounts.spotify.com/api/token"
    auth_str = f"{CLIENT_ID}:{CLIENT_SECRET}"
    b64_auth = base64.b64encode(auth_str.encode()).decode()

    headers = {
        "Authorization": f"Basic {b64_auth}",
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI
    }

    resp = requests.post(token_url, headers=headers, data=data)
    if resp.status_code != 200:
        return f"Failed to get token. {resp.text}", 400
    
    tokens = resp.json()
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    # Get the current user profile from Spotify
    profile_resp = requests.get(
        "https://api.spotify.com/v1/me",
        headers={"Authorization": f"Bearer {access_token}"}
    )

    if profile_resp.status_code != 200:
        return f"Failed to get user profile. {profile_resp.text}", 400

    profile_data = profile_resp.json()
    spotify_user_id = profile_data["id"]
    display_name = profile_data.get("display_name", "NoName")

    # Store tokens in session (or just store them in Firestore)
    session["spotify_access_token"] = access_token
    session["spotify_refresh_token"] = refresh_token
    session["spotify_user_id"] = spotify_user_id

    # Save or update user in Firestore (if you want to store more fields, do that here)
    user_doc_ref = db.collection("users").document(spotify_user_id)
    user_doc_ref.set({
        "display_name": display_name,
        # store tokens if you want, or keep them just in session
        # "access_token": access_token,
        # "refresh_token": refresh_token,
    }, merge=True)

    # Now log them in via Flask-Login
    from playlist_gen.__init__ import create_app
    app = create_app()
    with app.app_context():
        from playlist_gen.__init__ import User
        user_obj = User.get(spotify_user_id)
        if user_obj:
            login_user(user_obj)

    # Redirect to your "home" or intensity page
    return redirect(url_for("main.home"))
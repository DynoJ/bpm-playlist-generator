# playlist_gen/spotify_routes.py
import os
import requests
import base64
#import json
import urllib.parse
from dotenv import load_dotenv
from flask import Blueprint, session, redirect, request, url_for
from flask_login import login_user
from firebase_admin import firestore
import json
spotify_bp = Blueprint("spotify", __name__)
db = firestore.client()

load_dotenv()
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:5000/spotify/callback")

@spotify_bp.route("/create_playlist", methods=["POST"])
def create_playlist():
    try:
        data = request.get_json()
        
        new_playlist_id = 42
        redirect_url = url_for("spotify.show_playlist", playlist_id=new_playlist_id)
        return (
            json.dumps({"redirect_url": redirect_url}),
            200,
            {"Content-Type": "application/json"}
        )
    except Exception as e:
        return (
            json.dumps({"error": str(e)}),
            400,
            {"Content-Type": "application/json"}
        )

@spotify_bp.route("/playlist/<int:playlist_id>")
def show_playlist(playlist_id):
    return f"Showing playlist with ID: {playlist_id}"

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
        "state": state,
        "show_dialog": "true"  # Forces the Spotify login prompt even if the user is already logged in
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
        return "State mismatch. Potential CSRF attack.", 400 # This returns won't return or do anything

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
        return f"Failed to get user profile. {profile_resp.text}", 400 # This returns won't return or do anything

    profile_data = profile_resp.json()
    spotify_user_id = profile_data["id"]
    display_name = profile_data.get("display_name", "NoName")

    # Store tokens and user ID in session
    session["spotify_access_token"] = access_token
    session["spotify_refresh_token"] = refresh_token
    session["spotify_user_id"] = spotify_user_id

    # Save or update user in Firestore
    user_doc_ref = db.collection("users").document(spotify_user_id)
    user_doc_ref.set({
        "display_name": display_name,
    }, merge=True)

    # Redirect to the home (intensity) page
    return redirect(url_for("main.home"))

logout_bp = Blueprint("logout_bp", __name__)

@logout_bp.route("/logout")
def logout():
    """Logs the user out by clearing the Spotify session info."""
    session.clear()
    return redirect(url_for("main.launch"))
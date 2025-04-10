# playlist_gen/spotify_routes.py
import os
import requests
import base64
import urllib.parse
from urllib.parse import urlencode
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

def get_songs(intensity):
    # Pick Size
    size = 10
    # Pick Seeds
    seeds = {
        "rest": ["5UFtKaL5KBumqv4tpgdm0p", "7oOOI85fVQvVnK5ynNMdW7"],
        "light": ["6u6zz0L8ibqw6wpXGcJeBj", "1f5cbQtDrykjarZVrShaDI"] ,
        "moderate": ["2zEu6YR2jdj4oIaJit71ME", "6zSLy6mrBrMlzaIn9UDw6o"],
        "high": ["71Ea3kcgqRafSYJmGXchko", "4CzhtKifG867Lu5DNQVBSA"], 
        "max": ["54MXF9I8s3DuiQo3g0gZ5k", ""], 
    }
    # Creating the Request
    fseeds = ",".join(seeds[intensity])
    query = f"size={size}&seeds={fseeds}"
    url = "https://api.reccobeats.com/v1/track/recommendation?"
    headers = {
        'Accept': 'application/json'
    }
    params = {}
    if intensity == "rest":
        params = {
            "danceability": .5,
            "energy": .5
        }
    if intensity == "light":
        params = {
            "danceability": .3,
            "energy": .3,
        }
    if intensity == "moderate":
        params = {
            "danceability": .5,
            "energy": .5
        }
    if intensity == "high":
        params = {
            "danceability": .5,
            "energy": .5
        }
    if intensity == "max":
        params = {
            "danceability": .5,
            "energy": .5
        }
    params = urlencode(params)
    req = url + query + '&' + params 
    resp = requests.get(req, headers=headers)
    print("Request url: " + req)
    #
    songs = resp.json() 
    track_ids = []
    #songjson = json.dumps(songs, indent=4, sort_keys=True)
    for track in songs.get("content", []):
        ref = track.get("href", "")
        if "track/" in ref:
            id = ref.split("track/")[-1]
            track_ids.append(id)
    spotify_uris = [f"spotify:track:{track_id}" for track_id in track_ids]
    return spotify_uris 

@spotify_bp.route("/create_playlist", methods=["POST"])
def create_playlist():
    USER_ID = session["spotify_user_id"]
    ACCESS_TOKEN = session["spotify_access_token"]
    intensity_type = request.form.get("intensity")
    track_ids = get_songs(intensity_type.lower())
    #track_list = list(track_ids)
    create_url = f"https://api.spotify.com/v1/users/{USER_ID}/playlists"
    #get_all_playlists = f"http://api.spotify.com/v1/users/{USER_ID}/playlists"
    # Initial Playlist Request Information
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"  
    }
    payload = {
        "name": f"{intensity_type} Playlist",
        "description": f"Playlist made for {intensity_type}",
    }
    response = requests.post(create_url, headers=headers, data=json.dumps(payload))
    playlist = response.json() 
    #playlist_print = json.dumps(playlist, indent=4, sort_keys=True)
    #print(playlist_print)
    if response.status_code not in (200,201):
        print("Error creating playlist:", response.status_code, response.text)
        return "ERROR CREATING PLAYLIST"
    else:
        print("Playlist created successfully!")
        # add songs
        playlist_id = playlist['id']
        url = f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks"
        headers = {
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }
        payload = {
            "uris": list(track_ids)
           }
        response = requests.post(url, headers=headers, data=json.dumps(payload))
        songs = response.json() 
        #songs = json.dumps(playlist, indent=4, sort_keys=True)
        #print(songs)
        if response.status_code in (200, 201):
            print("Tracks added successfully!")
        else:
            print("Error adding tracks:", response.status_code, response.text)
    
    # (playlist['external_urls']['spotify'])
    return redirect(playlist['external_urls']['spotify'])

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
    if not state: # or state != session.get("spotify_auth_state"):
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
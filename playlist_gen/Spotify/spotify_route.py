# playlist_gen/Spotify/spotify_route.py
import math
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
logout_bp = Blueprint("logout_bp", __name__)

db = firestore.client()

import os
from dotenv import load_dotenv
load_dotenv()
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:5000/spotify/callback")

def get_songs(intensity, song_count):
    
    size = song_count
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
    user_doc = db.collection("users").document(USER_ID).get()
    user_data = user_doc.to_dict() if user_doc.exists else {}
    song_count = int(user_data.get("song_count", 10))
    if song_count not in [10, 20, 30, 40, 50]:
        song_count = 10
    track_ids = get_songs(intensity_type.lower(), song_count)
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
        "show_dialog": "true"
    }
    url = "https://accounts.spotify.com/authorize?" + urllib.parse.urlencode(params)
    return redirect(url)

@logout_bp.route("/logout")
def logout():
    """Logs the user out by clearing the Spotify session info."""
    session.clear()
    return redirect(url_for("main.launch"))

@spotify_bp.route("/callback")
def callback():
    """Exchange the authorization code for an access token and refresh token."""
    code = request.args.get("code")
    state = request.args.get("state")

    # Verify state
    if not state:
        return "State mismatch. Potential CSRF attack.", 400

    # Clear the stored state
    session.pop("spotify_auth_state", None)

    # Prepare token exchange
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

    # Request token
    resp = requests.post(token_url, headers=headers, data=data)
    if resp.status_code != 200:
        return f"Failed to get token. {resp.text}", 400

    tokens = resp.json()
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    # Get user profile info
    profile_resp = requests.get(
        "https://api.spotify.com/v1/me",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    if profile_resp.status_code != 200:
        return f"Failed to get user profile. {profile_resp.text}", 400

    profile_data = profile_resp.json()
    spotify_user_id = profile_data["id"]
    display_name = profile_data.get("display_name", "NoName")

    # Store in session
    session["spotify_access_token"] = access_token
    session["spotify_refresh_token"] = refresh_token
    session["spotify_user_id"] = spotify_user_id

    # 🔥 Read existing Firestore data
    user_ref = db.collection("users").document(spotify_user_id)
    user_doc = user_ref.get()
    existing_data = user_doc.to_dict() if user_doc.exists else {}

    # Prepare merged data
    user_data = {
        "spotify_user_id": spotify_user_id,
        "display_name": display_name,
        "access_token": access_token,
        "refresh_token": refresh_token,
        "song_count": existing_data.get("song_count", 10),
        "age": existing_data.get("age", None)
    }

    # Save to Firestore
    user_ref.set(user_data, merge=True)

    print(f"User {spotify_user_id} stored in Firestore.")

    return redirect(url_for("main.home"))

@spotify_bp.route("/generate_playlist/<level>")
def generate_playlist(level):
    """
    Generate a new playlist based on the selected intensity.
    This logic was moved from routes.py to here.
    """
    spotify_user_id = session.get("spotify_user_id")
    access_token = session.get("spotify_access_token")
    if not spotify_user_id or not access_token:
        return redirect(url_for("main.launch"))

    level = level.lower()
    bpm_ranges = {
        "rest": {"min": 100, "max": 120},
        "light": {"min": 120, "max": 140},
        "moderate": {"min": 140, "max": 160},
        "high": {"min": 160, "max": 180},
        "max": {"min": 180, "max": 200},
    }
    if level not in bpm_ranges:
        return "Invalid intensity level", 400
    bpm_range = bpm_ranges[level]

    # Retrieve desired playlist duration (in minutes) from Firestore, defaulting to 30 minutes if not set
    user_doc = db.collection("users").document(spotify_user_id).get()
    user_data = {}
    if user_doc.exists:
        user_data = user_doc.to_dict()
    desired_duration = int(user_data.get("duration", 30))
    desired_duration_ms = desired_duration * 60 * 1000

    accumulated_duration = 0
    track_uris = []
    max_attempts = 5
    attempts = 0
    while accumulated_duration < desired_duration_ms and attempts < max_attempts:
        attempts += 1
        recommendations_url = "https://api.spotify.com/v1/recommendations"
        params = {
            "seed_genres": "pop,rock,hip-hop,r&b,country",
            "min_tempo": bpm_range["min"],
            "max_tempo": bpm_range["max"],
            "limit": 20
        }
        rec_response = requests.get(recommendations_url, headers={
            "Authorization": f"Bearer {access_token}"
        }, params=params)
        if rec_response.status_code != 200:
            return f"Failed to get recommendations: {rec_response.text}", 400
        rec_data = rec_response.json()
        tracks = rec_data.get("tracks", [])
        for track in tracks:
            track_duration = track.get("duration_ms", 0)
            if accumulated_duration + track_duration <= desired_duration_ms:
                track_uris.append(track["uri"])
                accumulated_duration += track_duration
            if accumulated_duration >= desired_duration_ms:
                break

    if not track_uris:
        return "Could not generate a playlist within the desired duration", 400

    create_playlist_url = "https://api.spotify.com/v1/me/playlists"
    playlist_data = {
        "name": f"{level.capitalize()} BPM Playlist",
        "description": f"Playlist generated for {level} intensity with BPM range {bpm_range['min']}-{bpm_range['max']}. Target duration: {desired_duration} minutes.",
        "public": False
    }
    create_response = requests.post(create_playlist_url, headers={
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }, json=playlist_data)
    if create_response.status_code != 201:
        return f"Failed to create playlist: {create_response.text}", 400
    playlist = create_response.json()
    playlist_id = playlist["id"]

    add_tracks_url = f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks"
    add_response = requests.post(add_tracks_url, headers={
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }, json={"uris": track_uris})
    if add_response.status_code not in [200, 201]:
        return f"Failed to add tracks: {add_response.text}", 400

    db.collection("users").document(spotify_user_id).set({"last_playlist_id": playlist_id}, merge=True)
    return redirect(url_for("main.home"))
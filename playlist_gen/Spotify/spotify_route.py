# playlist_gen/Spotify/spotify_route.py
import math
import requests
import base64
import urllib.parse
from urllib.parse import urlencode
from dotenv import load_dotenv
from flask import Blueprint, session, redirect, request, url_for
from firebase_admin import firestore
import json
import os
from playlist_gen.Spotify.spotify_helper import make_spotify_request, require_spotify_session

spotify_bp = Blueprint("spotify", __name__)
logout_bp = Blueprint("logout_bp", __name__)

db = firestore.client()
load_dotenv()
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:5000/spotify/callback")

def get_songs(intensity, song_count):
    size = song_count
    seeds = {
        "rest": ["3SKH53SPQbEnZR4cJPVaz2", "7BqBn9nzAq8spo5e7cZ0dJ", "7fBv7CLKzipRk6EC6TWHOB", "5N3hjp1WNayUPZrA8kJmJP", "2fXwCWkh6YG5zU1IyvQrbs"],
        "light": ["6ztstiyZL6FXzh4aG46ZPD", "7tqhbajSfrz2F7E1Z75ASX", "6IPwKM3fUUzlElbvKw2sKl", "1CS7Sd1u5tWkstBhpssyjP", "4wCmqSrbyCgxEXROQE6vtV"],
        "moderate": ["7KXjTSCq5nL1LoYtL7XAwS", "42VsgItocQwOQC3XWZ8JNA", "40riOy7x9W7GXjyGp4pjAv", "0RUGuh2uSNFJpGMSsD1F5C", "5sdQOyqq2IDhvmx2lHOpwd"],
        "high": ["0WSa1sucoNRcEeULlZVQXj", "3hql0mbMMRqo3V3XfrTu73", "44NRdYQw7P0GWuiunRv3hr", "0gmbgwZ8iqyMPmXefof8Yf", "7EZC6E7UjZe63f1jRmkWxt"],
        "max": ["1qGmxIGEuBEkj7bft72Kh0", "0FCY8j3JRrZ2ynRUdMK9pS", "08mG3Y1vljYA6bvDt4Wqkj", "2OMqSRS11ly56zg9u5za6c"]
    }
    fseeds = ",".join(seeds[intensity])
    query = f"size={size}&seeds={fseeds}"
    url = "https://api.reccobeats.com/v1/track/recommendation?"
    headers = {'Accept': 'application/json'}

    params = {}
    if intensity == "rest":
        params = {"danceability": 0, "energy": 0}
    if intensity == "light":
        params = {"danceability": .25, "energy": .25}
    if intensity == "moderate":
        params = {"danceability": .5, "energy": .5}
    if intensity == "high":
        params = {"danceability": .75, "energy": .75}
    if intensity == "max":
        params = {"danceability": 1, "energy": 1}
    params = urlencode(params)

    req = url + query + '&' + params
    resp = requests.get(req, headers=headers)
    songs = resp.json()
    track_ids = []
    for track in songs.get("content", []):
        ref = track.get("href", "")
        if "track/" in ref:
            track_ids.append(ref.split("track/")[-1])
    return [f"spotify:track:{track_id}" for track_id in track_ids]

@spotify_bp.route("/create_playlist", methods=["POST"])
@require_spotify_session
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

    create_url = f"https://api.spotify.com/v1/users/{USER_ID}/playlists"
    payload = {
        "name": f"{intensity_type} Playlist",
        "description": f"Playlist made for {intensity_type}"
    }

    response = make_spotify_request("POST", create_url, json_data=payload)
    if isinstance(response, requests.Response):
        if response.status_code not in (200, 201):
            print("Error creating playlist:", response.status_code, response.text)
            return "ERROR CREATING PLAYLIST"
    else:
        return response  # Redirect if token expired

    playlist = response.json()
    playlist_id = playlist['id']

    add_tracks_url = f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks"
    payload = {"uris": track_ids}

    response = make_spotify_request("POST", add_tracks_url, json_data=payload)
    if isinstance(response, requests.Response):
        if response.status_code in (200, 201):
            print("Tracks added successfully!")
        else:
            print("Error adding tracks:", response.status_code, response.text)
    else:
        return response  # Redirect if token expired

    return redirect(playlist['external_urls']['spotify'])

@spotify_bp.route("/login")
def login():
    scope = "user-read-email playlist-modify-private playlist-modify-public"
    state = "someRandomState123"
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
    session.clear()
    return redirect(url_for("main.launch"))

@spotify_bp.route("/callback")
def callback():
    code = request.args.get("code")
    state = request.args.get("state")

    if not state:
        return "State mismatch. Potential CSRF attack.", 400

    session.pop("spotify_auth_state", None)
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

    profile_resp = requests.get(
        "https://api.spotify.com/v1/me",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    if profile_resp.status_code != 200:
        return f"Failed to get user profile. {profile_resp.text}", 400

    profile_data = profile_resp.json()
    spotify_user_id = profile_data["id"]
    display_name = profile_data.get("display_name", "NoName")

    session["spotify_access_token"] = access_token
    session["spotify_refresh_token"] = refresh_token
    session["spotify_user_id"] = spotify_user_id

    user_ref = db.collection("users").document(spotify_user_id)
    user_doc = user_ref.get()
    existing_data = user_doc.to_dict() if user_doc.exists else {}

    user_data = {
        "spotify_user_id": spotify_user_id,
        "display_name": display_name,
        "access_token": access_token,
        "refresh_token": refresh_token,
        "song_count": existing_data.get("song_count", 10),
        "age": existing_data.get("age", None)
    }

    user_ref.set(user_data, merge=True)

    print(f"User {spotify_user_id} stored in Firestore.")

    return redirect(url_for("main.home"))

@spotify_bp.route("/generate_playlist/<level>")
@require_spotify_session
def generate_playlist(level):
    spotify_user_id = session.get("spotify_user_id")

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

    user_doc = db.collection("users").document(spotify_user_id).get()
    user_data = user_doc.to_dict() if user_doc.exists else {}
    desired_duration = int(user_data.get("duration", 30)) * 60 * 1000

    accumulated_duration = 0
    track_uris = []
    attempts = 0
    max_attempts = 5

    while accumulated_duration < desired_duration and attempts < max_attempts:
        attempts += 1
        recommendations_url = "https://api.spotify.com/v1/recommendations"
        params = {
            "seed_genres": "pop,rock,hip-hop,r&b,country",
            "min_tempo": bpm_range["min"],
            "max_tempo": bpm_range["max"],
            "limit": 20
        }
        rec_response = make_spotify_request("GET", recommendations_url, params=params)

        if isinstance(rec_response, requests.Response):
            rec_data = rec_response.json()
        else:
            return rec_response

        tracks = rec_data.get("tracks", [])
        for track in tracks:
            duration = track.get("duration_ms", 0)
            if accumulated_duration + duration <= desired_duration:
                track_uris.append(track["uri"])
                accumulated_duration += duration
            if accumulated_duration >= desired_duration:
                break

    if not track_uris:
        return "Could not generate a playlist within the desired duration", 400

    create_playlist_url = "https://api.spotify.com/v1/me/playlists"
    playlist_data = {
        "name": f"{level.capitalize()} BPM Playlist",
        "description": f"Playlist generated for {level} intensity with BPM range {bpm_range['min']}-{bpm_range['max']}. Target duration: {desired_duration // 60000} minutes.",
        "public": False
    }

    create_response = make_spotify_request("POST", create_playlist_url, json_data=playlist_data)
    if isinstance(create_response, requests.Response):
        playlist = create_response.json()
    else:
        return create_response

    add_tracks_url = f"https://api.spotify.com/v1/playlists/{playlist['id']}/tracks"
    add_response = make_spotify_request("POST", add_tracks_url, json_data={"uris": track_uris})

    if isinstance(add_response, requests.Response):
        db.collection("users").document(spotify_user_id).set({"last_playlist_id": playlist["id"]}, merge=True)
        return redirect(url_for("main.home"))
    else:
        return add_response
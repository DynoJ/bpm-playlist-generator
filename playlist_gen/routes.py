from flask import Blueprint, render_template, session, redirect, url_for, request, abort
from firebase_admin import firestore
from playlist_gen.Spotify.spotify_helper import require_spotify_session
from datetime import date

def calculate_age_from_birthdate(birthdate_str):
    birthdate = date.fromisoformat(birthdate_str)
    today = date.today()
    return today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))

def calculate_bpm_ranges(age=None):
    # Default to age 25 if not provided
    target_age = int(age) if age else 25

    if 20 <= target_age <= 30:
        # Hardcoded "golden range" for 20–30 years old
        ranges = [
            {"name": "Rest", "bpm_range": "100-120 BPM", "class": "rest", "image": "Rest.png"},
            {"name": "Light", "bpm_range": "120-140 BPM", "class": "light", "image": "Light.png"},
            {"name": "Moderate", "bpm_range": "140-160 BPM", "class": "moderate", "image": "Moderate.png"},
            {"name": "High", "bpm_range": "160-180 BPM", "class": "high", "image": "High.png"},
            {"name": "Max", "bpm_range": "180-200 BPM", "class": "max", "image": "Max.png"},
        ]
        return ranges
    else:
        # For all other ages, calculate dynamically
        target_age = int(round(target_age / 5) * 5)
        max_hr = 220 - target_age

        def round_bpm(value):
            return int(round(value / 5) * 5)

        ranges = [
            {"name": "Rest", "bpm_range": f"{round_bpm(max_hr * 0.5)}-{round_bpm(max_hr * 0.6)} BPM", "class": "rest", "image": "Rest.png"},
            {"name": "Light", "bpm_range": f"{round_bpm(max_hr * 0.6)}-{round_bpm(max_hr * 0.7)} BPM", "class": "light", "image": "Light.png"},
            {"name": "Moderate", "bpm_range": f"{round_bpm(max_hr * 0.7)}-{round_bpm(max_hr * 0.8)} BPM", "class": "moderate", "image": "Moderate.png"},
            {"name": "High", "bpm_range": f"{round_bpm(max_hr * 0.8)}-{round_bpm(max_hr * 0.9)} BPM", "class": "high", "image": "High.png"},
            {"name": "Max", "bpm_range": f"{round_bpm(max_hr * 0.9)}-{round_bpm(max_hr)} BPM", "class": "max", "image": "Max.png"},
        ]

        return ranges

main = Blueprint("main", __name__)
db = firestore.client()

@main.route("/", methods=["GET"])
def launch():
    """Landing page. Redirects logged-in users to home."""
    spotify_user_id = session.get("spotify_user_id")
    if spotify_user_id:
        return redirect(url_for("main.home"))
    return render_template("launch.html")

@main.route("/home", methods=["GET"])
@require_spotify_session
def home():
    """Home page that displays intensity options."""
    spotify_user_id = session.get("spotify_user_id")
    if not spotify_user_id:
        return redirect(url_for("main.launch"))
    
    user_doc = db.collection("users").document(spotify_user_id).get()
    user_data = user_doc.to_dict()

    user_birthdate = user_data.get("birthdate") if user_data else None
    user_age = calculate_age_from_birthdate(user_birthdate) if user_birthdate else None
    intensities = calculate_bpm_ranges(age=user_age)

    return render_template("intensity.html", intensities=intensities, user_data=user_data)

@main.route("/intensity/<page_name>", methods=["GET"])
@require_spotify_session
def intensity_page(page_name):
    allowed_names = ["rest", "light", "moderate", "high", "max"]
    if page_name not in allowed_names:
        return abort(404, description="URL was not found.")
    spotify_user_id = session.get("spotify_user_id")
    if not spotify_user_id:
        return redirect(url_for("main.launch"))
    return render_template("intensity_page.html", page_name=page_name)

@main.route("/intensity/<page_name>/playlist", methods=["GET"])
@require_spotify_session
def playlist(page_name):
    
    spotify_user_id = session.get("spotify_user_id")
    if not spotify_user_id:
        return redirect(url_for("main.launch"))
    return render_template("playlist_page.html", page_name=page_name)

@main.route("/settings")
@require_spotify_session
def settings_page():
    spotify_user_id = session.get("spotify_user_id")
    if not spotify_user_id:
        return redirect(url_for("main.launch"))
    
    user_doc = db.collection("users").document(spotify_user_id).get()
    user_data = {}
    if user_doc.exists:
        user_data = user_doc.to_dict()
    return render_template("settings.html", user_data=user_data)

@main.route("/update_preferences", methods=["POST"])
@require_spotify_session
def update_preferences():
    """
    Update the user's preferences (age and number of songs).
    Age is saved only once; song count can be updated anytime.
    After updating, redirect the user to the home (intensity) page.
    """
    spotify_user_id = session.get("spotify_user_id")
    if not spotify_user_id:
        return redirect(url_for("main.launch"))
    
    birthdate = request.form.get("birthdate")  # Expect format YYYY-MM-DD
    song_count = int(request.form.get("song_count", 10))
    if song_count not in [10, 20, 30, 40, 50]:
        song_count = 10  # Safety fallback

    user_ref = db.collection("users").document(spotify_user_id)
    user_doc = user_ref.get()
    current_data = {}
    if user_doc.exists:
        current_data = user_doc.to_dict()

    updates = {}
    # Only update birthdate if it's not already set
    if "birthdate" not in current_data or not current_data.get("birthdate"):
        updates["birthdate"] = birthdate
    updates["song_count"] = song_count

    user_ref.set(updates, merge=True)
    return redirect(url_for("main.home"))
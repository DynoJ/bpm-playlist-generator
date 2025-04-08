# playlist_gen/routes.py
from flask import Blueprint, render_template, session, redirect, url_for, request, abort
from firebase_admin import firestore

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
def home():
    spotify_user_id = session.get("spotify_user_id")
    if not spotify_user_id:
        return redirect(url_for("main.launch"))
    
    intensities = [
        {"name": "Rest", "image": "Rest.png", "bpm_range": "100-120 BPM", "class": "rest"},
        {"name": "Light", "image": "Light.png", "bpm_range": "120-140 BPM", "class": "light"},
        {"name": "Moderate", "image": "Moderate.png", "bpm_range": "140-160 BPM", "class": "moderate"},
        {"name": "High", "image": "High.png", "bpm_range": "160-180 BPM", "class": "high"},
        {"name": "Max", "image": "Max.png", "bpm_range": "180-200 BPM", "class": "max"},
    ]
    user_doc = db.collection("users").document(spotify_user_id).get()
    user_data = user_doc.to_dict()
    return render_template("intensity.html", intensities=intensities, user_data = user_data)

@main.route("/intensity/<page_name>", methods=["GET"])
def intensity_page(page_name):
    allowed_names = ["rest", "light", "moderate", "high", "max"]
    if page_name not in allowed_names:
        return abort(404, description="URL was not found.")
    spotify_user_id = session.get("spotify_user_id")
    if not spotify_user_id:
        return redirect(url_for("main.launch"))
    return render_template("intensity_page.html", page_name=page_name)

@main.route("/intensity/<page_name>/playlist", methods=["GET"])
def playlist(page_name):
    
    spotify_user_id = session.get("spotify_user_id")
    if not spotify_user_id:
        return redirect(url_for("main.launch"))
    return render_template("playlist_page.html", page_name=page_name)

@main.route("/settings")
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
def update_preferences():
    """Update user's age (if not set) and playlist duration in Firestore, then redirect to the intensity page."""
    spotify_user_id = session.get("spotify_user_id")
    if not spotify_user_id:
        return redirect(url_for("main.launch"))
    
    # Grab form data
    age = request.form.get("age")
    duration = request.form.get("duration")
    
    user_ref = db.collection("users").document(spotify_user_id)
    user_doc = user_ref.get()
    current_data = {}
    if user_doc.exists:
        current_data = user_doc.to_dict()
    
    updates = {}
    # Only update age if it's not already set
    if "age" not in current_data or not current_data["age"]:
        updates["age"] = age
    # Duration can be updated anytime
    updates["duration"] = duration

    user_ref.set(updates, merge=True)
    return redirect(url_for("main.home"))
# playlist_gen/routes.py
from flask import Blueprint, render_template, session, redirect, url_for

main = Blueprint("main", __name__)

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

    return render_template("intensity.html", intensities=intensities)

@main.route("/intensity/<page_name>", methods=["GET"])
def intensity_page(page_name):
    allowed_names = ["rest", "light", "moderate", "high", "max"]
    if page_name not in allowed_names:
        return redirect(url_for("main.home"))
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
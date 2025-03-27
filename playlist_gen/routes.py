# playlist_gen/routes.py
from flask import Blueprint, render_template, session, redirect, url_for

main = Blueprint("main", __name__)

@main.route("/", methods=["GET"])
def launch():
    """Landing page. Redirects logged-in users to home."""
    uid = session.get("uid")
    if uid:
        return redirect(url_for("main.home"))
    return render_template("launch.html")

@main.route("/home", methods=["GET"])
def home():
    uid = session.get("uid")
    if not uid:
        return redirect(url_for("main.launch"))
    
    intensities = [
        {"name": "Rest", "image": "Rest.png", "bpm_range": "100-120 BPM", "class": "rest"},
        {"name": "Light", "image": "Light.png", "bpm_range": "120-140 BPM", "class": "light"},
        {"name": "Moderate", "image": "Moderate.png", "bpm_range": "140-160 BPM", "class": "moderate"},
        {"name": "High", "image": "High.png", "bpm_range": "160-180 BPM", "class": "high"},
        {"name": "Max", "image": "Max.png", "bpm_range": "180-200 BPM", "class": "max"},
    ]

    return render_template("intensity.html", intensities=intensities)


#   intensity.html(Implementing later)
'''
@main.route('/intensity')
def intensity_page():
    intensities = [
        {"name": "Rest", "image": "Rest.png", "bpm_range": "100-120 BPM", "class": "rest"},
        {"name": "Light", "image": "Light.png", "bpm_range": "120-140 BPM", "class": "light"},
        {"name": "Moderate", "image": "Moderate.png", "bpm_range": "140-160 BPM", "class": "moderate"},
        {"name": "High", "image": "High.png", "bpm_range": "160-180 BPM", "class": "high"},
        {"name": "Max", "image": "Max.png", "bpm_range": "180-200 BPM", "class": "max"},
    ]
    return render_template("intensity.html", intensities=intensities)

@main.route('/intensity/<intensity>')
def intensity(intensity):
    # Handle the logic based on the intensity selection.
    # For now, just render a template or redirect.
    return f"You selected: {intensity.capitalize()}"
'''
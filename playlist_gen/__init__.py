# playlist_gen/__init__.py

import os
import firebase_admin
from firebase_admin import credentials, firestore, storage
from flask import Flask, session
from flask_login import LoginManager, UserMixin

def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("SECRET_KEY", "development key")
    
    # Initialize Firebase Admin if not already done
    if not firebase_admin._apps:
        cred = credentials.Certificate("firebase_credentials.json")
        firebase_admin.initialize_app(cred, {
            "storageBucket": "bpm-playlists.appspot.com"
        })

    db = firestore.client()
    bucket = storage.bucket()

    # Optionally keep Flask-Login if you want a @login_required approach
    # for certain routes. But we’re no longer using email/password auth.
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "spotify.login"  # We'll redirect to Spotify's login if user not authenticated

    # Define a minimal user model for Flask-Login
    class User(UserMixin):
        """User model for Flask-Login, keyed by Spotify ID in Firestore."""
        def __init__(self, user_id, display_name=None):
            self.id = user_id        # required by Flask-Login
            self.display_name = display_name
        
        @staticmethod
        def get(user_id):
            """Fetch user from Firestore by Spotify ID."""
            doc_ref = db.collection("users").document(user_id).get()
            if doc_ref.exists:
                user_data = doc_ref.to_dict()
                return User(
                    user_id=user_id,
                    display_name=user_data.get("display_name")
                )
            return None

    @login_manager.user_loader
    def load_user(user_id):
        """Given an ID (Spotify ID), return a User object."""
        return User.get(user_id)

    # Register your 'main' blueprint (home, intensity, etc.)
    from playlist_gen.routes import main
    app.register_blueprint(main)

    # 2. Register the new Spotify blueprint
    from playlist_gen.Spotify.spotify_route import spotify_bp
    app.register_blueprint(spotify_bp, url_prefix="/spotify")

    return app
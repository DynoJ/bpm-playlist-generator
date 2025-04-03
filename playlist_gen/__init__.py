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

    # Initialize Flask-Login if needed
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "spotify.login"  # Redirect to Spotify's login if user not authenticated

    # Minimal user model for Flask-Login keyed by Spotify ID
    class User(UserMixin):
        def __init__(self, user_id, display_name=None):
            self.id = user_id  # Required by Flask-Login
            self.display_name = display_name
        
        @staticmethod
        def get(user_id):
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
        return User.get(user_id)

    # Register your main blueprint (home, intensity, etc.)
    from playlist_gen.routes import main
    app.register_blueprint(main)

    # Register the Spotify blueprint
    from playlist_gen.Spotify.spotify_route import spotify_bp
    app.register_blueprint(spotify_bp, url_prefix="/spotify")

    # Optionally disable the old email/password auth endpoints:
    # from playlist_gen.Users.users_route import users_blueprint
    # app.register_blueprint(users_blueprint, url_prefix="/users")

    return app
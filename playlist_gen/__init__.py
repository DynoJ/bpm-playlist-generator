# playlist_gen/__init__.py
import firebase_admin
from firebase_admin import credentials, firestore, storage, auth
from flask import Flask
from flask_login import LoginManager, UserMixin

def create_app():
    """Initialize the Flask app and Firebase Admin SDK"""
    app = Flask(__name__)
    
    # Secret keys for session handling
    app.secret_key = "development key"
    app.config["SECRET_KEY"] = "LongAndRandomSecretKey"

    # --- Initialize Firebase Admin SDK ---
    if not firebase_admin._apps:
        cred = credentials.Certificate("firebase_credentials.json")
        firebase_admin.initialize_app(cred, {
            "storageBucket": "bpm-playlists.appspot.com"
        })

    # Initialize Firestore and Storage globally
    db = firestore.client()
    bucket = storage.bucket()

    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "users.login"  # Redirects to login page if user isn't authenticated

    class User(UserMixin):
        """User model for Flask-Login"""
        def __init__(self, user_id, username, email, is_verified):
            self.id = user_id
            self.username = username
            self.email = email
            self.is_verified = is_verified

        @staticmethod
        def get(user_id):
            """Fetch the user from Firestore by their UID"""
            user_doc = db.collection("users").document(user_id).get()

            if user_doc.exists:
                user_data = user_doc.to_dict()
                return User(
                    user_id=user_id,
                    username=user_data.get("username"),
                    email=user_data.get("email"),
                    is_verified=user_data.get("is_verified", False)
                )
            return None

    @login_manager.user_loader
    def load_user(user_id):
        """Load user from Firestore for Flask-Login"""
        return User.get(user_id)

    # --- Register Blueprints ---
    from playlist_gen.routes import main
    app.register_blueprint(main)

    from playlist_gen.Users.users_route import users_blueprint
    app.register_blueprint(users_blueprint, url_prefix="/users")

    return app
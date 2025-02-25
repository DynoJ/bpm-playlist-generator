# playlist_gen/__init__.py
from flask import Flask
from playlist_gen.SignUp.signUp_route import signUp_bp

def create_app():
    """Factory function that creates and returns the Flask app."""
    app = Flask(__name__)
    app.secret_key = "development key"
    app.config["SECRET_KEY"] = "LongAndRandomSecretKey"

    # Import the routes file AFTER creating 'app'
    from playlist_gen import routes
    # If routes uses a Blueprint (main), register it:
    app.register_blueprint(routes.main)  
    app.register_blueprint(signUp_bp, url_prefix="/auth")
    

    return app
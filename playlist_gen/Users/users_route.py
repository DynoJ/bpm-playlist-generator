# playlist_gen/Users/users_route.py

from flask import Blueprint, redirect, url_for, session
from flask_login import logout_user

users_blueprint = Blueprint('users', __name__)

@users_blueprint.route('/logout')
def logout():
    """Clear session and log out user."""
    session.clear()
    logout_user()
    return redirect(url_for('main.launch'))
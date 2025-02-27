# playlist_gen/Users/users_route.py
from flask import (
    Blueprint, render_template, redirect, url_for, request, flash, session
)
from firebase_admin import firestore, auth
from flask_login import logout_user
import bcrypt
import datetime

# Import Flask-WTF forms
from .users_form import RegistrationForm, LoginForm

# Create blueprint
users_blueprint = Blueprint('users', __name__)

# Firestore references
db = firestore.client()

@users_blueprint.route('/signUp', methods=['GET', 'POST'])
def register():
    """Create a new user with email and password, then redirect to home."""
    form = RegistrationForm()

    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data
        username = form.username.data

        try:
            # Create user in Firebase Auth
            user_record = auth.create_user(email=email, password=password)

            # Hash password for Firestore
            hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            user_data = {
                'username': username,
                'email': email,
                'password': hashed_password.decode('utf-8'),
                'created_at': datetime.datetime.now(datetime.timezone.utc)
            }
            db.collection('users').document(user_record.uid).set(user_data)

            # Set session info
            session['uid'] = user_record.uid
            session['username'] = username

            flash('Account created successfully! Redirecting to home.', 'success')
            return redirect(url_for('main.home'))

        except Exception as e:
            flash(f'Error creating account: {str(e)}', 'danger')

    elif request.method == 'POST':
        flash('Sign-up form validation failed. Check your inputs.', 'danger')

    return render_template('signUp.html', form=form)

@users_blueprint.route('/login', methods=['GET', 'POST'])
def login():
    """Login user with email and password, then redirect to home."""
    form = LoginForm()
    if request.method == 'POST' and form.validate_on_submit():
        email = form.email.data
        password = form.password.data

        try:
            query = db.collection('users').where('email', '==', email).get()
            if not query:
                flash("Invalid email or password.", 'danger')
                return render_template('login.html', form=form)

            user_doc = query[0]
            user_data = user_doc.to_dict()

            if bcrypt.checkpw(password.encode('utf-8'), user_data['password'].encode('utf-8')):
                # Store session
                session['uid'] = user_doc.id
                session['username'] = user_data['username']

                flash('Logged in successfully! Redirecting to home.', 'success')
                return redirect(url_for('main.home'))
            else:
                flash("Invalid email or password.", 'danger')

        except Exception as e:
            flash(f"An error occurred: {str(e)}", 'danger')

    return render_template('login.html', form=form)

@users_blueprint.route('/logout')
def logout():
    """Clear session and log out user."""
    session.clear()
    logout_user()
    return redirect(url_for('main.launch'))
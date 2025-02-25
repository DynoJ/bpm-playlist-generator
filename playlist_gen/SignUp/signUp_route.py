from flask import Blueprint, render_template, redirect, url_for, request, flash, session

signUp_bp = Blueprint("signUp", __name__, template_folder="templates")

@signUp_bp.route("/signup", methods=["GET", "POST"])
def signup():
    # Existing sign-up code ...
    return render_template("signUp.html")

@signUp_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        # 1. Validate the user's credentials
        # 2. If successful, set session['uid'] = user_id
        # 3. Redirect to a home page or wherever
        flash("Logged in successfully!", "success")
        return redirect(url_for("main.home"))  # Or some other page

    return render_template("login.html")
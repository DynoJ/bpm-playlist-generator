from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Email, EqualTo, Length

class RegistrationForm(FlaskForm):
    username = StringField("Username", validators=[
        InputRequired("Please enter your username."),
        Length(min=3, message="Username must be at least 3 characters long.")
    ])
    email = StringField("Email", validators=[
        InputRequired("Please enter your email address."),
        Email(message="Please enter a valid email address.")
    ])
    password = PasswordField("Password", validators=[
        InputRequired("Please enter a password."),
        Length(min=6, message="Password should be at least 6 characters long.")
    ])
    confirm_password = PasswordField("Confirm Password", validators=[
        InputRequired("Please confirm your password."),
        EqualTo("password", message="Passwords must match.")
    ])
    submit = SubmitField("Register")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[
        InputRequired(),
        Email(message="Enter a valid email")
    ])
    password = PasswordField("Password", validators=[InputRequired()])
    submit = SubmitField("Login")
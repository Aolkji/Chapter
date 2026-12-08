from flask import Blueprint, render_template
 
from flask_login import current_user
 
main = Blueprint("main", __name__)
 
 
@main.route("/")
def index():
    # Logged out: landing page. Logged in: your clubs.
    if current_user.is_authenticated:
        return render_template("index.html", clubs=current_user.clubs)
    return render_template("index.html")
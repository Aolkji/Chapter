from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user

from models import db, Club, ClubMember

clubs = Blueprint("clubs", __name__)


def get_member_club_or_404(club_id):
    """Load a club, but act like it doesn't exist if you're not a member.
    That way outsiders can't even tell a private club is there."""
    club = db.get_or_404(Club, club_id)
    if not club.has_member(current_user):
        abort(404)
    return club


# CREATE a club: you become its owner
@clubs.route("/clubs/new", methods=["GET", "POST"])
@login_required
def create_club():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip() or None

        if not name:
            flash("Club name is required.", "error")
            return render_template("club_form.html", name=name, description=description)

        club = Club(name=name, description=description, created_by=current_user)
        db.session.add(club)
        db.session.add(ClubMember(user=current_user, club=club, role="owner"))
        db.session.commit()

        flash(f'"{club.name}" was created. Share the invite link to add members.', "success")
        return redirect(url_for("clubs.club_detail", club_id=club.id))

    return render_template("club_form.html")


# A club's page: its books, members, and invite link (members only)
@clubs.route("/clubs/<int:club_id>")
@login_required
def club_detail(club_id):
    club = get_member_club_or_404(club_id)
    invite_link = url_for("clubs.join_club", code=club.invite_code, _external=True)
    return render_template("club_detail.html", club=club, invite_link=invite_link)


# JOIN with an invite link: shows a confirm page, the button does the joining
@clubs.route("/join/<code>", methods=["GET", "POST"])
@login_required
def join_club(code):
    club = Club.query.filter_by(invite_code=code.strip().upper()).first()

    if not club:
        flash("That invite link isn't valid.", "error")
        return redirect(url_for("main.index"))

    if club.has_member(current_user):
        flash(f'You\'re already in "{club.name}".', "success")
        return redirect(url_for("clubs.club_detail", club_id=club.id))

    if request.method == "POST":
        db.session.add(ClubMember(user=current_user, club=club, role="member"))
        db.session.commit()
        flash(f'Welcome to "{club.name}"!', "success")
        return redirect(url_for("clubs.club_detail", club_id=club.id))

    return render_template("join_club.html", club=club)


# JOIN by typing the code into the box on the homepage
@clubs.route("/join", methods=["POST"])
@login_required
def join_with_code():
    code = request.form.get("code", "").strip()
    if not code:
        flash("Enter an invite code.", "error")
        return redirect(url_for("main.index"))
    return redirect(url_for("clubs.join_club", code=code))

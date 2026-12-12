from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, jsonify
from flask_login import login_required, current_user

from models import db, Book
from google_books import search_books, find_cover
from routes.club_routes import get_member_club_or_404

books = Blueprint("books", __name__)


def read_book_form():
    """Pull the book fields out of the submitted form and check them."""
    data = {
        "title": request.form.get("title", "").strip(),
        "author": request.form.get("author", "").strip(),
        "genre": request.form.get("genre", "").strip() or None,
        "cover_image": request.form.get("cover_image", "").strip() or None,
    }

    errors = []
    if not data["title"]:
        errors.append("Title is required.")
    if not data["author"]:
        errors.append("Author is required.")

    return data, errors


def get_member_book_or_404(book_id):
    """Load a book, but only if you're in the club it belongs to."""
    book = db.get_or_404(Book, book_id)
    if not book.club.has_member(current_user):
        abort(404)
    return book


# CREATE: show the form (GET) and save a new book (POST)
@books.route("/clubs/<int:club_id>/books/add", methods=["GET", "POST"])
@login_required
def add_book(club_id):
    club = get_member_club_or_404(club_id)

    if request.method == "POST":
        data, errors = read_book_form()

        if errors:
            for error in errors:
                flash(error, "error")
            # Re-show the form with what they already typed
            return render_template("book_form.html", book=data, club=club, mode="add")

        # No cover pasted/picked? Try to grab one from Google Books
        if not data["cover_image"]:
            data["cover_image"] = find_cover(data["title"], data["author"])

        book = Book(**data, club=club, added_by=current_user)
        db.session.add(book)
        db.session.commit()

        flash(f'"{book.title}" was added to {club.name}.', "success")
        return redirect(url_for("books.book_detail", book_id=book.id))

    return render_template("book_form.html", book={}, club=club, mode="add")


# READ: one book's detail page
@books.route("/books/<int:book_id>")
@login_required
def book_detail(book_id):
    book = get_member_book_or_404(book_id)
    return render_template("book_detail.html", book=book)


# UPDATE: show the form filled in (GET) and save changes (POST)
@books.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
@login_required
def edit_book(book_id):
    book = get_member_book_or_404(book_id)

    if request.method == "POST":
        data, errors = read_book_form()

        if errors:
            for error in errors:
                flash(error, "error")
            data["id"] = book.id
            return render_template("book_form.html", book=data, club=book.club, mode="edit")

        if not data["cover_image"]:
            data["cover_image"] = find_cover(data["title"], data["author"])

        for field, value in data.items():
            setattr(book, field, value)
        db.session.commit()

        flash(f'"{book.title}" was updated.', "success")
        return redirect(url_for("books.book_detail", book_id=book.id))

    return render_template("book_form.html", book=book, club=book.club, mode="edit")


# SEARCH: used by the book form to look up books + covers on Google Books
@books.route("/api/books/search")
@login_required
def search_google_books():
    query = request.args.get("q", "").strip()
    return jsonify(search_books(query))


# DELETE: POST only, so a link click or page visit can't delete a book
@books.route("/books/<int:book_id>/delete", methods=["POST"])
@login_required
def delete_book(book_id):
    book = get_member_book_or_404(book_id)
    club_id = book.club_id
    title = book.title

    db.session.delete(book)
    db.session.commit()

    flash(f'"{title}" was deleted.', "success")
    return redirect(url_for("clubs.club_detail", club_id=club_id))
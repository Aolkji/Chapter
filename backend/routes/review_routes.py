from flask import Blueprint, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user

from models import db, Book, Review

reviews = Blueprint("reviews", __name__)


def get_member_book_or_404(book_id):
    """Load a book, but only if you're in the club it belongs to."""
    book = db.get_or_404(Book, book_id)
    if not book.club.has_member(current_user):
        abort(404)
    return book


# CREATE or UPDATE: one review per person per book.
# If you already reviewed this book, submitting again updates your review.
@reviews.route("/books/<int:book_id>/reviews", methods=["POST"])
@login_required
def save_review(book_id):
    book = get_member_book_or_404(book_id)

    # Rating must be a whole number from 1 to 5
    try:
        rating = int(request.form.get("rating", ""))
    except ValueError:
        rating = 0
    content = request.form.get("content", "").strip() or None

    if rating < 1 or rating > 5:
        flash("Pick a rating from 1 to 5 stars.", "error")
        return redirect(url_for("books.book_detail", book_id=book.id) + "#reviews")

    review = Review.query.filter_by(book_id=book.id, user_id=current_user.id).first()

    if review:
        review.rating = rating
        review.content = content
        flash("Your review was updated.", "success")
    else:
        review = Review(rating=rating, content=content, book=book, user=current_user)
        db.session.add(review)
        flash("Thanks! Your review was posted.", "success")

    db.session.commit()
    return redirect(url_for("books.book_detail", book_id=book.id) + "#reviews")


# DELETE: you can only delete your own review
@reviews.route("/reviews/<int:review_id>/delete", methods=["POST"])
@login_required
def delete_review(review_id):
    review = db.get_or_404(Review, review_id)

    if review.user_id != current_user.id:
        abort(403)

    book_id = review.book_id
    db.session.delete(review)
    db.session.commit()

    flash("Your review was deleted.", "success")
    return redirect(url_for("books.book_detail", book_id=book_id) + "#reviews")
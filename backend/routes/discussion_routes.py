from flask import Blueprint, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user

from models import db, Book, Discussion

discussions = Blueprint("discussions", __name__)


def get_member_book_or_404(book_id):
    """Load a book, but only if you're in the club it belongs to."""
    book = db.get_or_404(Book, book_id)
    if not book.club.has_member(current_user):
        abort(404)
    return book


def back_to_thread(book_id, chapter, anchor):
    """Go back to the book page with this chapter's section open."""
    ch = chapter if chapter is not None else "general"
    return redirect(url_for("books.book_detail", book_id=book_id, ch=ch) + anchor)


# CREATE: a new comment for a chapter, or a reply if parent_id is sent
@discussions.route("/books/<int:book_id>/discussions", methods=["POST"])
@login_required
def add_post(book_id):
    book = get_member_book_or_404(book_id)
    content = request.form.get("content", "").strip()
    parent_id = request.form.get("parent_id", type=int)

    if parent_id is not None:
        # A reply: must point at a comment on this same book, and uses its chapter
        parent = db.session.get(Discussion, parent_id)
        if not parent or parent.book_id != book.id:
            abort(400)
        chapter = parent.chapter
    else:
        # A new comment: blank chapter means General (whole-book) discussion
        chapter = request.form.get("chapter", type=int)
        if chapter is not None and chapter < 1:
            flash("Chapter must be 1 or higher (or leave it blank for General).", "error")
            return back_to_thread(book.id, None, "#discussion")

    if not content:
        flash("Write something before posting.", "error")
        return back_to_thread(book.id, chapter, "#discussion")

    post = Discussion(content=content, book=book, user=current_user,
                      parent_id=parent_id, chapter=chapter)
    db.session.add(post)
    db.session.commit()

    flash("Reply posted." if parent_id else "Comment posted.", "success")
    return back_to_thread(book.id, chapter, f"#post-{post.id}")


# DELETE: only your own post (its replies are deleted with it)
@discussions.route("/discussions/<int:post_id>/delete", methods=["POST"])
@login_required
def delete_post(post_id):
    post = db.get_or_404(Discussion, post_id)

    if post.user_id != current_user.id:
        abort(403)

    book_id = post.book_id
    chapter = post.chapter
    db.session.delete(post)
    db.session.commit()

    flash("Your post was deleted.", "success")
    return back_to_thread(book_id, chapter, "#discussion")
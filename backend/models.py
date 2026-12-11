import secrets
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # One user -> many reviews / discussion posts
    reviews = db.relationship("Review", back_populates="user", cascade="all, delete-orphan")
    discussions = db.relationship("Discussion", back_populates="user", cascade="all, delete-orphan")
    memberships = db.relationship("ClubMember", back_populates="user", cascade="all, delete-orphan")

    @property
    def clubs(self):
        # Every club this user belongs to
        return [m.club for m in self.memberships]

    def set_password(self, password):
        # Store a hash, never the plain password
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username}>"


def make_invite_code():
    # Short random code for invite links, e.g. "X7K2QPMA"
    return secrets.token_urlsafe(6).upper().replace("-", "A").replace("_", "B")


class Club(db.Model):
    __tablename__ = "clubs"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    invite_code = db.Column(db.String(20), unique=True, nullable=False, default=make_invite_code)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_by = db.relationship("User")

    # One club -> many members / books
    members = db.relationship("ClubMember", back_populates="club", cascade="all, delete-orphan")
    books = db.relationship("Book", back_populates="club", cascade="all, delete-orphan")

    def has_member(self, user):
        # True if this user belongs to the club
        if not user.is_authenticated:
            return False
        return any(m.user_id == user.id for m in self.members)

    def __repr__(self):
        return f"<Club {self.name}>"


class ClubMember(db.Model):
    """Links users to clubs (a user can be in many clubs, a club has many users)."""
    __tablename__ = "club_members"

    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(20), default="member")  # "owner" or "member"
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey("clubs.id"), nullable=False)

    user = db.relationship("User", back_populates="memberships")
    club = db.relationship("Club", back_populates="members")

    # A user can only join the same club once
    __table_args__ = (
        db.UniqueConstraint("user_id", "club_id", name="one_membership_per_club"),
    )

    def __repr__(self):
        return f"<ClubMember user={self.user_id} club={self.club_id}>"


class Book(db.Model):
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(150), nullable=False)
    genre = db.Column(db.String(80))
    cover_image = db.Column(db.String(500))  # URL (e.g. from Google Books API)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Every book belongs to one club; only that club's members can see it
    club_id = db.Column(db.Integer, db.ForeignKey("clubs.id"), nullable=False)
    club = db.relationship("Club", back_populates="books")

    added_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    added_by = db.relationship("User")

    # One book -> many reviews / discussion posts
    reviews = db.relationship("Review", back_populates="book", cascade="all, delete-orphan")
    discussions = db.relationship("Discussion", back_populates="book", cascade="all, delete-orphan")

    def average_rating(self):
        if not self.reviews:
            return None
        return round(sum(r.rating for r in self.reviews) / len(self.reviews), 1)

    def discussion_groups(self):
        """Top level discussion posts grouped by chapters: General at First Post, then Chapter 1, Chapter 2, etc.
        Returns a list of(chapter ,[posts])"""
        groups = {}
        for post in self.discussions:
            if post.parent_id is None:
                groups.setdefault(post.chapter, []).append(post)
        order = sorted(groups, key=lambda ch: (ch is not None, ch or 0))
        return [(ch, sorted(groups[ch], key=lambda p: p.created_at)) for ch in order]
    def __repr__(self):
        return f"<Book {self.title}>"


class Review(db.Model):
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    content = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)

    user = db.relationship("User", back_populates="reviews")
    book = db.relationship("Book", back_populates="reviews")

    # Keep ratings between 1 and 5 at the database level
    __table_args__ = (
        db.CheckConstraint("rating >= 1 AND rating <= 5", name="rating_range"),
    )

    def __repr__(self):
        return f"<Review {self.rating}/5 book={self.book_id}>"


class Discussion(db.Model):
    __tablename__ = "discussions"

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    chapter = db.Column(db.Integer, nullable=True)  # NULL = general discussion, otherwise chapter number

    # Self-referencing foreign key: NULL = top-level comment, otherwise a reply
    parent_id = db.Column(db.Integer, db.ForeignKey("discussions.id"), nullable=True)

    user = db.relationship("User", back_populates="discussions")
    book = db.relationship("Book", back_populates="discussions")
    replies = db.relationship(
        "Discussion",
        backref=db.backref("parent", remote_side=[id]),
        cascade="all, delete-orphan",
    )

    def thread_size(self):
        """Count this post and all its replies (and their replies, etc.)"""
        return 1 + sum(reply.thread_size() for reply in self.replies)

    def __repr__(self):
        return f"<Discussion {self.id} parent={self.parent_id}>"
# ChapterChat

*A Chapter at a Time*

ChapterChat is built on the idea that book clubs shouldn't need to be online at the same time to talk about what they're reading. Where the usual workaround is a live call or a chat app's disappearing message feed, ChapterChat gives each book club its own private, asynchronous space: track what the club is reading, rate and review books, and hold ongoing, chapter-by-chapter discussions that anyone in the club can catch up on whenever they have time.

## Features

- **Private clubs**: create a book club and invite members with a link or code. Only members can see a club's books, reviews, and discussions; outsiders get a "Not Found" page even if they guess the URL.
- **Books**: add, edit, and delete books (title, author, genre, cover image). Every book belongs to one club.
- **Book search & covers**: search Google Books right from the add/edit form and click a result to fill in the title, author, genre, and cover. If the cover field is left blank, the app finds a cover automatically when the book is saved. If Google Books is unavailable (bad key or daily quota reached), it falls back to Open Library, which is free and needs no key.
- **Reviews & Ratings**: rate a book 1–5 stars and leave a written review. One review per member per book (posting again updates it), and the book shows its average rating.
- **Chapter Discussions**: threaded discussions organized by chapter, plus a General section for whole-book talk. Replies can be nested, stay in their chapter, and each chapter is collapsed by default so members who haven't reached it yet avoid spoilers.
- **Users**: register, log in, and log out. Passwords are hashed, and adding, editing, or deleting anything requires an account.

### Planned (post-MVP)

- Search/filter a club's books by genre or rating
- Expanded profile pages (reading history, review activity)
- Deployment on Render

## Tech Stack

**Backend**
- Python
- Flask (web framework, app factory + blueprints)
- Flask-SQLAlchemy (ORM for all database reads and writes)
- Flask-Login (session management)
- Werkzeug (password hashing)
- Requests (calls to the book APIs)

**External APIs**
- Google Books API (book search and cover images)
- Open Library Search + Covers API (fallback, no key required)

**Database**
- SQLite (development)
- PostgreSQL (optional, for deployment, via `DATABASE_URL`)

**Frontend**
- HTML / CSS
- Jinja2 (Flask's server-side templating)

## Architecture

The project is split into a `backend/` folder (Flask app, models, and routes) and a `frontend/` folder (Jinja templates and CSS). Each feature has its own route blueprint: `auth`, `clubs`, `books`, `reviews`, and `discussions`.

**Database: six tables linked by foreign keys**
- `Users`: accounts (username, email, password hash)
- `Clubs`: each club has a unique invite code
- `ClubMembers`: links users to clubs (a user can be in many clubs); a user can only join a club once
- `Books`: every book belongs to one club and records who added it
- `Reviews`: 1–5 star ratings (enforced by a database check constraint) with optional text
- `Discussions`: comments with a `chapter` number (empty = General) and a self-referencing `parent_id` for nested replies

**Privacy:** every book, review, and discussion route first checks that the logged-in user is a member of the book's club. Non-members get a 404, so private clubs stay hidden.

**Book covers:** `backend/google_books.py` handles all book lookups. It searches Google Books first (cleaning up the cover URLs to `https`), and if Google returns an error, it retries without the API key and then falls back to Open Library. The form talks to it through a small JSON endpoint, `/api/books/search?q=...`, and a lookup failure never crashes the app; the book is simply saved without a cover.

**Threaded discussions:** comments are stored flat. The app groups top-level comments by chapter and renders each one with its replies recursively, so replies can nest several levels deep.

## Project Structure

```
Chapter/
├── backend/
│   ├── app.py
│   ├── models.py
│   ├── google_books.py      # book search + covers (Google Books, Open Library fallback)
│   └── routes/
│       ├── main_routes.py
│       ├── auth_routes.py
│       ├── club_routes.py
│       ├── books_routes.py
│       ├── review_routes.py
│       └── discussion_routes.py
├── frontend/
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── club_form.html
│   │   ├── club_detail.html
│   │   ├── join_club.html
│   │   ├── book_form.html
│   │   └── book_detail.html
│   └── static/css/style.css
├── instance/            # SQLite database (created automatically, not committed)
├── .env                 # secrets (not committed)
├── requirements.txt
└── README.md
```

## Setup

**Prerequisites:** Python 3.11+, pip, and Git.

```
git clone https://github.com/Aolkji/Chapter.git
cd Chapter
```

### Backend (Flask)

```
python -m venv venv
venv\Scripts\activate                       # Mac/Linux: source venv/bin/activate
python -m pip install -r requirements.txt
python backend/app.py                       # starts the dev server at http://127.0.0.1:5000
```

**Environment variables:** create a `.env` file in the project root:

```
SECRET_KEY=your-secret-key-here
GOOGLE_BOOKS_API_KEY=your-google-books-api-key
```

Generate a key with `python -c "import secrets; print(secrets.token_hex(16))"`. `GOOGLE_BOOKS_API_KEY` is optional: get one from Google Cloud Console (enable the **Books API**, then create an API key). Without it, searches still work through Google's shared limit or Open Library. `DATABASE_URL` is optional; without it, the app uses a local SQLite file in `instance/`. `.env` and `instance/` are gitignored; never commit them.

**Database:** all tables are created automatically the first time the app runs.

**Troubleshooting (Windows):** if the app fails to start with `ImportError: DLL load failed ... An Application Control policy has blocked this file`, Windows Smart App Control is blocking SQLAlchemy's compiled extensions. Rename them so SQLAlchemy uses its pure-Python fallback (run from the project root):

```
Get-ChildItem venv\Lib\site-packages\sqlalchemy -Recurse -Filter *.pyd | Rename-Item -NewName { $_.Name + ".blocked" }
```

### Try it out

1. Sign up and create a club.
2. Copy the club's invite link.
3. Open an incognito window, sign up as a second user, and paste the link to join.
4. Add a book: type a title in **Search Google Books**, click a result to fill in the form and cover, then save.
5. Leave reviews from both accounts, and start a discussion in Chapter 1.

## Status

The MVP is complete: user accounts, private clubs with invite links, full book CRUD, ratings and reviews, and chapter-based threaded discussions all work and are restricted to club members. Book search and automatic cover images (Google Books with an Open Library fallback) are also done. Next up are search/filter for a club's books and deployment.

## Roadmap

| Phase | Milestone | Status |
|---|---|---|
| Proof of Concept | Flask + database connected, basic Book CRUD | ✅ Done |
| Prototype | User authentication (register, login, sessions) | ✅ Done |
| Pilot | Private clubs with invites; ratings & reviews | ✅ Done |
| MVP | Chapter-based threaded discussions | ✅ Done |
| MDP | Google Books API search & covers | ✅ Done |
| MDP | Search/filter, deployment, testing | 🔜 Next |

## Author

**Emmanuel Athias**
Computer Science, Brooklyn College
[github.com/Aolkji](https://github.com/Aolkji)
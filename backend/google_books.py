"""Small helper for the Google Books API: search books and grab cover images."""
import os

import requests

API_URL = "https://www.googleapis.com/books/v1/volumes"


def _clean_cover_url(url):
    """Google returns http:// thumbnails with a fake page-curl; make them https and clean."""
    if not url:
        return None
    url = url.replace("http://", "https://", 1)
    url = url.replace("&edge=curl", "")
    return url


def _to_result(item):
    """Turn one Google Books 'volume' into the fields our Book model uses."""
    info = item.get("volumeInfo", {})
    images = info.get("imageLinks", {})
    cover = images.get("thumbnail") or images.get("smallThumbnail")
    categories = info.get("categories") or []
    return {
        "title": info.get("title", ""),
        "author": ", ".join(info.get("authors", [])),
        "genre": categories[0] if categories else "",
        "cover_image": _clean_cover_url(cover),
    }


def search_books(query, max_results=5):
    """Search Google Books. Returns a list of dicts (empty list if anything fails)."""
    if not query:
        return []

    params = {"q": query, "maxResults": max_results, "printType": "books"}
    api_key = (os.environ.get("GOOGLE_BOOKS_API_KEY") or "").strip().strip('"').strip("'")

    # Try with the key first; if Google rejects it, try again without a key
    attempts = [dict(params, key=api_key), params] if api_key else [params]
    for attempt in attempts:
        try:
            resp = requests.get(API_URL, params=attempt, timeout=8)
        except requests.RequestException as e:
            print(f"[Google Books] request failed: {e}")
            return []
        if resp.status_code == 200:
            try:
                items = resp.json().get("items", [])
            except ValueError:
                return []
            return [_to_result(item) for item in items]
        # Shows the real reason (bad key, API not enabled, quota) in the terminal
        print(f"[Google Books] HTTP {resp.status_code} (key={'yes' if 'key' in attempt else 'no'}): {resp.text[:300]}")

    # Google failed (bad key / quota) -- fall back to Open Library (free, no key)
    return search_open_library(query, max_results)


def search_open_library(query, max_results=5):
    """Backup search using Open Library. Covers come from covers.openlibrary.org."""
    # Strip Google-only syntax like intitle:"..." inauthor:"..."
    plain = query.replace("intitle:", "").replace("inauthor:", "").replace('"', "")
    params = {"q": plain, "limit": max_results, "fields": "title,author_name,subject,cover_i"}
    try:
        resp = requests.get("https://openlibrary.org/search.json", params=params, timeout=8)
        resp.raise_for_status()
        docs = resp.json().get("docs", [])
    except (requests.RequestException, ValueError) as e:
        print(f"[Open Library] request failed: {e}")
        return []

    results = []
    for d in docs:
        cover_id = d.get("cover_i")
        subjects = d.get("subject") or []
        results.append({
            "title": d.get("title", ""),
            "author": ", ".join(d.get("author_name", [])),
            "genre": subjects[0] if subjects else "",
            "cover_image": f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg" if cover_id else None,
        })
    return results


def find_cover(title, author=None):
    """Best-guess cover URL for a title/author, or None."""
    query = f'intitle:"{title}"'
    if author:
        query += f' inauthor:"{author}"'

    for result in search_books(query, max_results=5):
        if result["cover_image"]:
            return result["cover_image"]
    return None

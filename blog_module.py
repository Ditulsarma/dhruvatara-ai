"""
ধ্ৰুৱতৰা AI - Blog Module (Dhrubatara Ai Blog CMS, SEO & Image Storage)
Manages blog posts, per-post SEO metadata, previous posts sidebar queries,
inline/cover/header images stored in SQLite, and admin header banner configuration.
"""

from html.parser import HTMLParser
from html import escape
import math
import re
import sqlite3
import unicodedata

from config import DB_PATH


ALLOWED_TAGS = {
    "p", "br", "hr", "h2", "h3", "h4", "h5", "h6",
    "strong", "b", "em", "i", "u", "s", "mark",
    "ul", "ol", "li", "blockquote", "pre", "code",
    "a", "img", "figure", "figcaption",
    "table", "thead", "tbody", "tr", "th", "td",
    "div", "span",
}

VOID_TAGS = {"br", "hr", "img"}

ALLOWED_ATTRS = {
    "a": {"href", "title", "target", "rel"},
    "img": {"src", "alt", "title", "width", "height", "loading", "decoding"},
    "div": {"class"},
    "span": {"class"},
    "p": {"class"},
    "figure": {"class"},
    "figcaption": {"class"},
    "table": {"class"},
    "th": {"colspan", "rowspan"},
    "td": {"colspan", "rowspan"},
}


class _SafeHTMLSanitizer(HTMLParser):
    """Strip unsafe tags/event handlers while preserving clean blog formatting and images."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in ("script", "style", "iframe", "object", "embed", "svg"):
            self.skip_depth += 1
            return
        if self.skip_depth or t not in ALLOWED_TAGS:
            return
        allowed = ALLOWED_ATTRS.get(t, set())
        cleaned = []
        for k, v in attrs:
            kl = (k or "").lower()
            if kl not in allowed or kl.startswith("on"):
                continue
            val = (v or "").strip()
            if kl in ("href", "src"):
                low = re.sub(r"\s+", "", val).lower()
                if low.startswith("javascript:") or low.startswith("vbscript:") or low.startswith("data:text/html"):
                    continue
            cleaned.append(f'{kl}="{escape(val, quote=True)}"')
        if t == "a" and not any(a.startswith("rel=") for a in cleaned):
            cleaned.append('rel="noopener noreferrer"')
        if t == "img" and not any(a.startswith("loading=") for a in cleaned):
            cleaned.append('loading="lazy"')
        attr_str = (" " + " ".join(cleaned)) if cleaned else ""
        self.out.append(f"<{t}{attr_str}>")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("script", "style", "iframe", "object", "embed", "svg"):
            if self.skip_depth > 0:
                self.skip_depth -= 1
            return
        if self.skip_depth or t not in ALLOWED_TAGS or t in VOID_TAGS:
            return
        self.out.append(f"</{t}>")

    def handle_data(self, data):
        if not self.skip_depth:
            self.out.append(escape(data))

    def handle_entityref(self, name):
        if not self.skip_depth:
            self.out.append(f"&{name};")

    def handle_charref(self, name):
        if not self.skip_depth:
            self.out.append(f"&#{name};")


def sanitize_blog_html(raw_html: str) -> str:
    """Sanitize rich HTML post content; convert plain multiline text to paragraphs if untagged."""
    text = (raw_html or "").strip()
    if not text:
        return ""
    if not re.search(r"<(p|div|h[1-6]|ul|ol|blockquote|figure|table|img|br)\b", text, re.I):
        paras = [f"<p>{escape(p.strip()).replace(chr(10), '<br>')}</p>" for p in re.split(r"\n\s*\n", text) if p.strip()]
        return "\n".join(paras)
    sanitizer = _SafeHTMLSanitizer()
    sanitizer.feed(text)
    sanitizer.close()
    return "".join(sanitizer.out)


def strip_html(html_text: str) -> str:
    """Strip HTML tags for plain-text excerpts, SEO descriptions, and reading time."""
    if not html_text:
        return ""
    plain = re.sub(r"<[^>]+>", " ", html_text)
    plain = re.sub(r"\s+", " ", plain).strip()
    return plain


def build_auto_excerpt(html_text: str, max_len: int = 165) -> str:
    """Generate a crisp SEO excerpt/meta description from post body."""
    plain = strip_html(html_text)
    if len(plain) <= max_len:
        return plain
    cut = plain[:max_len].rsplit(" ", 1)[0].strip()
    return (cut or plain[:max_len]) + "..."


def estimate_reading_time(html_text: str) -> int:
    """Estimate reading time in minutes (minimum 1 min)."""
    words = len(strip_html(html_text).split())
    return max(1, math.ceil(words / 180))


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_blog_tables():
    """Ensure blog tables and default header settings exist even on an existing database."""
    conn = _connect()
    try:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS blog_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                slug TEXT UNIQUE NOT NULL,
                excerpt TEXT DEFAULT '',
                content TEXT NOT NULL,
                cover_image TEXT DEFAULT '',
                category TEXT DEFAULT 'Vedic Astrology',
                tags TEXT DEFAULT '',
                author_name TEXT DEFAULT 'Ditul Sarma',
                language TEXT DEFAULT 'all',
                seo_title TEXT DEFAULT '',
                meta_description TEXT DEFAULT '',
                meta_keywords TEXT DEFAULT '',
                focus_keyword TEXT DEFAULT '',
                og_image TEXT DEFAULT '',
                canonical_url TEXT DEFAULT '',
                is_published INTEGER DEFAULT 1,
                views INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS blog_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                mime_type TEXT DEFAULT 'image/png',
                alt_text TEXT DEFAULT '',
                purpose TEXT DEFAULT 'post',
                image_data BLOB NOT NULL,
                width INTEGER DEFAULT 0,
                height INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        for bkey, bval in [
            ('blog_header_image_url', ''),
            ('blog_header_title', 'Dhrubatara Ai Blog'),
            ('blog_header_subtitle', 'Vedic Astrology, KP Paddhati, Panchanga & Numerology Insights'),
            ('blog_header_alt', 'Dhrubatara Ai Blog Header Image'),
        ]:
            conn.execute(
                "INSERT OR IGNORE INTO admin_settings (setting_key, setting_value) VALUES (?, ?)",
                (bkey, bval),
            )
        conn.commit()
    finally:
        conn.close()


def _make_slug_base(text: str) -> str:
    """Create a clean URL slug from post title (ASCII preferred, Unicode safe fallback)."""
    raw = unicodedata.normalize("NFKC", (text or "").strip())
    ascii_part = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii").lower()
    ascii_slug = re.sub(r"[^a-z0-9]+", "-", ascii_part).strip("-")
    if len(ascii_slug) >= 3:
        return ascii_slug[:90]
    # Keep Unicode word characters cleanly for Assamese/Bengali/Hindi titles without ASCII
    uni_slug = re.sub(r"[^\w\u0980-\u09FF\u0900-\u097F-]+", "-", raw.lower(), flags=re.UNICODE)
    uni_slug = re.sub(r"-{2,}", "-", uni_slug).strip("-")
    return uni_slug[:90] or "post"


def generate_unique_slug(requested_slug: str, title: str, exclude_id: int = None) -> str:
    """Generate a unique slug against blog_posts."""
    base = _make_slug_base(requested_slug or title)
    conn = _connect()
    try:
        cand = base
        idx = 2
        while True:
            if exclude_id is not None:
                row = conn.execute(
                    "SELECT id FROM blog_posts WHERE slug = ? AND id != ?",
                    (cand, int(exclude_id)),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT id FROM blog_posts WHERE slug = ?",
                    (cand,),
                ).fetchone()
            if not row:
                return cand
            cand = f"{base}-{idx}"
            idx += 1
    finally:
        conn.close()


def _enrich_post(row) -> dict:
    """Normalize a blog_posts row dict with reading time & auto SEO fallbacks."""
    d = dict(row)
    d["reading_time"] = estimate_reading_time(d.get("content", ""))
    d["reading_time_min"] = d["reading_time"]
    d["content_html"] = d.get("content", "")
    d["cover_image_url"] = d.get("cover_image", "")
    d["published_at"] = d.get("created_at", "")
    d["plain_excerpt"] = (d.get("excerpt") or "").strip() or build_auto_excerpt(d.get("content", ""), 180)
    d["effective_seo_title"] = (d.get("seo_title") or "").strip() or f"{d['title']} | Dhrubatara Ai Blog"
    d["effective_meta_description"] = (d.get("meta_description") or "").strip() or build_auto_excerpt(d.get("content", ""), 160)
    d["tag_list"] = [t.strip() for t in (d.get("tags") or "").split(",") if t.strip()]
    return d


def get_published_posts(category: str = None, search: str = None, limit: int = 24, offset: int = 0) -> list:
    """Fetch published blog posts filtered by optional category and search query."""
    ensure_blog_tables()
    conn = _connect()
    try:
        where = ["is_published = 1"]
        params = []
        if category and category.strip().lower() != "all":
            where.append("LOWER(category) = LOWER(?)")
            params.append(category.strip())
        if search and search.strip():
            q = f"%{search.strip()}%"
            where.append("(title LIKE ? OR excerpt LIKE ? OR content LIKE ? OR tags LIKE ? OR meta_keywords LIKE ?)")
            params.extend([q, q, q, q, q])
        sql = f"SELECT * FROM blog_posts WHERE {' AND '.join(where)} ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?"
        params.extend([int(limit), int(offset)])
        rows = conn.execute(sql, params).fetchall()
        return [_enrich_post(r) for r in rows]
    finally:
        conn.close()


def count_published_posts(category: str = None, search: str = None) -> int:
    """Return total published post count for pagination/filter display."""
    ensure_blog_tables()
    conn = _connect()
    try:
        where = ["is_published = 1"]
        params = []
        if category and category.strip().lower() != "all":
            where.append("LOWER(category) = LOWER(?)")
            params.append(category.strip())
        if search and search.strip():
            q = f"%{search.strip()}%"
            where.append("(title LIKE ? OR excerpt LIKE ? OR content LIKE ? OR tags LIKE ? OR meta_keywords LIKE ?)")
            params.extend([q, q, q, q, q])
        row = conn.execute(f"SELECT COUNT(*) AS c FROM blog_posts WHERE {' AND '.join(where)}", params).fetchone()
        return int(row["c"]) if row else 0
    finally:
        conn.close()


def get_all_posts_admin() -> list:
    """Return all blog posts (published and drafts) ordered newest first."""
    ensure_blog_tables()
    conn = _connect()
    try:
        rows = conn.execute("SELECT * FROM blog_posts ORDER BY created_at DESC, id DESC").fetchall()
        return [_enrich_post(r) for r in rows]
    finally:
        conn.close()


def get_post_by_slug(slug: str, published_only: bool = True):
    """Fetch a single post by URL slug."""
    ensure_blog_tables()
    conn = _connect()
    try:
        if published_only:
            row = conn.execute(
                "SELECT * FROM blog_posts WHERE slug = ? AND is_published = 1",
                (slug,),
            ).fetchone()
        else:
            row = conn.execute("SELECT * FROM blog_posts WHERE slug = ?", (slug,)).fetchone()
        return _enrich_post(row) if row else None
    finally:
        conn.close()


def get_post_by_id(post_id: int):
    """Fetch a single post by integer ID."""
    ensure_blog_tables()
    conn = _connect()
    try:
        row = conn.execute("SELECT * FROM blog_posts WHERE id = ?", (int(post_id),)).fetchone()
        return _enrich_post(row) if row else None
    finally:
        conn.close()


def increment_post_views(post_id: int):
    """Increment post view counter cleanly."""
    conn = _connect()
    try:
        conn.execute("UPDATE blog_posts SET views = COALESCE(views, 0) + 1 WHERE id = ?", (int(post_id),))
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


def get_previous_posts(exclude_id: int = None, limit: int = 12) -> list:
    """Return previous/recent published posts for the blog sidebar."""
    ensure_blog_tables()
    conn = _connect()
    try:
        if exclude_id is not None:
            rows = conn.execute(
                "SELECT id, title, slug, cover_image, category, created_at FROM blog_posts WHERE is_published = 1 AND id != ? ORDER BY created_at DESC, id DESC LIMIT ?",
                (int(exclude_id), int(limit)),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, title, slug, cover_image, category, created_at FROM blog_posts WHERE is_published = 1 ORDER BY created_at DESC, id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["cover_image_url"] = d.get("cover_image", "")
            d["published_at"] = d.get("created_at", "")
            out.append(d)
        return out
    finally:
        conn.close()


def get_adjacent_posts(post_id: int) -> dict:
    """Return previous (older) and next (newer) published posts relative to post_id."""
    ensure_blog_tables()
    conn = _connect()
    try:
        older = conn.execute(
            "SELECT id, title, slug FROM blog_posts WHERE is_published = 1 AND id < ? ORDER BY id DESC LIMIT 1",
            (int(post_id),),
        ).fetchone()
        newer = conn.execute(
            "SELECT id, title, slug FROM blog_posts WHERE is_published = 1 AND id > ? ORDER BY id ASC LIMIT 1",
            (int(post_id),),
        ).fetchone()
        return {
            "prev": dict(older) if older else None,
            "next": dict(newer) if newer else None,
        }
    finally:
        conn.close()


def get_blog_categories() -> list:
    """Return distinct published categories with counts."""
    ensure_blog_tables()
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT category, COUNT(*) AS count FROM blog_posts WHERE is_published = 1 AND category != '' GROUP BY category ORDER BY count DESC, category ASC"
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["cover_image_url"] = d.get("cover_image", "")
            d["published_at"] = d.get("created_at", "")
            out.append(d)
        return out
    finally:
        conn.close()


def _extract_post_fields(data: dict, exclude_id: int = None) -> tuple:
    """Validate and normalize post payload for create/update."""
    title = (data.get("title") or "").strip()
    if not title:
        return None, "Post title is required."
    raw_content = data.get("content_html") if data.get("content_html") is not None else (data.get("content") or "")
    content = sanitize_blog_html(raw_content)
    if not content:
        return None, "Post content is required."

    slug = generate_unique_slug((data.get("slug") or "").strip(), title, exclude_id=exclude_id)
    excerpt = (data.get("excerpt") or "").strip() or build_auto_excerpt(content, 180)
    raw_cover = data.get("cover_image_url") if data.get("cover_image_url") is not None else (data.get("cover_image") or "")
    cover_image = raw_cover.strip()
    category = (data.get("category") or "Vedic Astrology").strip() or "Vedic Astrology"
    tags = (data.get("tags") or "").strip()
    author_name = (data.get("author_name") or "Ditul Sarma").strip() or "Ditul Sarma"
    language = (data.get("language") or "all").strip() or "all"
    seo_title = (data.get("seo_title") or "").strip() or f"{title} | Dhrubatara Ai Blog"
    meta_description = (data.get("meta_description") or "").strip() or build_auto_excerpt(excerpt or content, 160)
    meta_keywords = (data.get("meta_keywords") or "").strip() or tags or category
    focus_keyword = (data.get("focus_keyword") or "").strip()
    og_image = (data.get("og_image") or "").strip() or cover_image
    canonical_url = (data.get("canonical_url") or "").strip()
    raw_pub = data.get("is_published", 1)
    is_published = 1 if str(raw_pub).lower() in ("1", "true", "yes", "on") else 0

    return {
        "title": title,
        "slug": slug,
        "excerpt": excerpt,
        "content": content,
        "cover_image": cover_image,
        "category": category,
        "tags": tags,
        "author_name": author_name,
        "language": language,
        "seo_title": seo_title,
        "meta_description": meta_description,
        "meta_keywords": meta_keywords,
        "focus_keyword": focus_keyword,
        "og_image": og_image,
        "canonical_url": canonical_url,
        "is_published": is_published,
    }, None


def create_blog_post(data: dict) -> tuple:
    """Create a new blog post and return (True, post_dict) or (False, error_msg)."""
    ensure_blog_tables()
    fields, err = _extract_post_fields(data)
    if err:
        return False, err
    conn = _connect()
    try:
        cur = conn.execute(
            '''
            INSERT INTO blog_posts (
                title, slug, excerpt, content, cover_image, category, tags,
                author_name, language, seo_title, meta_description, meta_keywords,
                focus_keyword, og_image, canonical_url, is_published
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            (
                fields["title"], fields["slug"], fields["excerpt"], fields["content"],
                fields["cover_image"], fields["category"], fields["tags"],
                fields["author_name"], fields["language"], fields["seo_title"],
                fields["meta_description"], fields["meta_keywords"], fields["focus_keyword"],
                fields["og_image"], fields["canonical_url"], fields["is_published"],
            ),
        )
        conn.commit()
        new_id = cur.lastrowid
        row = conn.execute("SELECT * FROM blog_posts WHERE id = ?", (new_id,)).fetchone()
        return True, _enrich_post(row)
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def update_blog_post(post_id: int, data: dict) -> tuple:
    """Update an existing blog post by ID (supports partial updates) and return (True, post_dict) or (False, error_msg)."""
    ensure_blog_tables()
    existing = get_post_by_id(post_id)
    if not existing:
        return False, "Post not found."
    merged = dict(existing)
    payload = data or {}
    merged.update(payload)
    if "content" in payload and "content_html" not in payload:
        merged["content_html"] = payload["content"]
    if "cover_image" in payload and "cover_image_url" not in payload:
        merged["cover_image_url"] = payload["cover_image"]
    fields, err = _extract_post_fields(merged, exclude_id=post_id)
    if err:
        return False, err
    conn = _connect()
    try:
        conn.execute(
            '''
            UPDATE blog_posts SET
                title = ?, slug = ?, excerpt = ?, content = ?, cover_image = ?,
                category = ?, tags = ?, author_name = ?, language = ?,
                seo_title = ?, meta_description = ?, meta_keywords = ?,
                focus_keyword = ?, og_image = ?, canonical_url = ?,
                is_published = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            ''',
            (
                fields["title"], fields["slug"], fields["excerpt"], fields["content"],
                fields["cover_image"], fields["category"], fields["tags"],
                fields["author_name"], fields["language"], fields["seo_title"],
                fields["meta_description"], fields["meta_keywords"], fields["focus_keyword"],
                fields["og_image"], fields["canonical_url"], fields["is_published"],
                int(post_id),
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM blog_posts WHERE id = ?", (int(post_id),)).fetchone()
        return True, _enrich_post(row)
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def delete_blog_post(post_id: int) -> bool:
    """Delete a blog post by ID."""
    ensure_blog_tables()
    conn = _connect()
    try:
        cur = conn.execute("DELETE FROM blog_posts WHERE id = ?", (int(post_id),))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def save_blog_image(filename: str, mime_type: str, image_data: bytes, alt_text: str = "", purpose: str = "post", width: int = 0, height: int = 0) -> int:
    """Persist an uploaded or created blog/header image in SQLite and return its ID."""
    ensure_blog_tables()
    conn = _connect()
    try:
        cur = conn.execute(
            '''
            INSERT INTO blog_images (filename, mime_type, alt_text, purpose, image_data, width, height)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''',
            (filename, mime_type or "image/png", alt_text or "", purpose or "post", image_data, int(width or 0), int(height or 0)),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def get_blog_image(image_id: int):
    """Fetch binary image row from blog_images by ID."""
    ensure_blog_tables()
    conn = _connect()
    try:
        row = conn.execute("SELECT * FROM blog_images WHERE id = ?", (int(image_id),)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_blog_images(purpose: str = None, limit: int = 60) -> list:
    """List metadata of uploaded blog/header images (without binary payload)."""
    ensure_blog_tables()
    conn = _connect()
    try:
        if purpose:
            rows = conn.execute(
                "SELECT id, filename, mime_type, alt_text, purpose, width, height, created_at FROM blog_images WHERE purpose = ? ORDER BY id DESC LIMIT ?",
                (purpose, int(limit)),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, filename, mime_type, alt_text, purpose, width, height, created_at FROM blog_images ORDER BY id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["url"] = f"/api/blog/images/{d['id']}"
            out.append(d)
        return out
    finally:
        conn.close()


def delete_blog_image(image_id: int) -> bool:
    """Delete an image from blog_images and clear active header URL if pointing to it."""
    ensure_blog_tables()
    conn = _connect()
    try:
        url = f"/api/blog/images/{int(image_id)}"
        conn.execute(
            "UPDATE admin_settings SET setting_value = '' WHERE setting_key = 'blog_header_image_url' AND setting_value = ?",
            (url,),
        )
        cur = conn.execute("DELETE FROM blog_images WHERE id = ?", (int(image_id),))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def get_blog_header_config() -> dict:
    """Get active blog header banner image URL, title, subtitle, and alt text."""
    ensure_blog_tables()
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT setting_key, setting_value FROM admin_settings WHERE setting_key IN ('blog_header_image_url', 'blog_header_title', 'blog_header_subtitle', 'blog_header_alt')"
        ).fetchall()
        cfg = {r["setting_key"]: r["setting_value"] for r in rows}
        return {
            "image_url": (cfg.get("blog_header_image_url") or "").strip(),
            "title": (cfg.get("blog_header_title") or "Dhrubatara Ai Blog").strip() or "Dhrubatara Ai Blog",
            "subtitle": (cfg.get("blog_header_subtitle") or "Vedic Astrology, KP Paddhati, Panchanga & Numerology Insights").strip(),
            "alt_text": (cfg.get("blog_header_alt") or "Dhrubatara Ai Blog Header Image").strip(),
        }
    finally:
        conn.close()


def set_blog_header_config(image_url: str = None, title: str = None, subtitle: str = None, alt_text: str = None) -> dict:
    """Update blog header image and/or text settings."""
    ensure_blog_tables()
    updates = {}
    if image_url is not None:
        updates["blog_header_image_url"] = image_url.strip()
    if title is not None:
        updates["blog_header_title"] = title.strip() or "Dhrubatara Ai Blog"
    if subtitle is not None:
        updates["blog_header_subtitle"] = subtitle.strip()
    if alt_text is not None:
        updates["blog_header_alt"] = alt_text.strip()

    conn = _connect()
    try:
        for k, v in updates.items():
            conn.execute(
                '''
                INSERT INTO admin_settings (setting_key, setting_value, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value, updated_at = CURRENT_TIMESTAMP
                ''',
                (k, v),
            )
        conn.commit()
    finally:
        conn.close()
    return get_blog_header_config()

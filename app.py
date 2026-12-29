"""
ধ্ৰুৱতৰা AI - মূল এপ্লিকেচন
Dhruvatara AI: Professional Assamese Vedic Astrology Platform
Powered by DhrubataraAi for high-precision calculations.
With Subscription-based User & Admin Panel.
"""

from flask import Flask, Response, render_template, request, send_file, send_from_directory, jsonify, redirect, url_for, session, flash, g, abort
import sqlite3
import swisseph as swe
from datetime import datetime, timedelta
import io
import os
import re
import sys
import subprocess
import tempfile
import gzip
import json
import base64
import secrets
import threading
import time
from urllib.parse import urlencode
from werkzeug.middleware.proxy_fix import ProxyFix
from authlib.integrations.flask_client import OAuth
from seo_helper import (
    build_seo_context,
    generate_sitemap_xml,
    generate_robots_txt,
    MULTILINGUAL_SITEMAP_PATHS,
    PAGE_SEO,
)
from functools import wraps
from werkzeug.utils import secure_filename
from config import DB_PATH

# ─── Multi-language support ───
from translations import get_text, SUPPORTED_LANGUAGES, DEFAULT_LANGUAGE
from lang_utils import (
    detect_language, set_language, get_current_language,
    init_language_for_request, register_template_helpers
)
from prediction_i18n import (
    get_lagna_phala_i18n, get_lagna_phala_html_i18n,
    get_your_nature_i18n, get_your_nature_html_i18n,
    get_your_characteristics_i18n, get_your_characteristics_html_i18n,
    get_rashi_phala_i18n, get_rashi_phala_html_i18n,
    get_nakshatra_phala_i18n, get_nakshatra_phala_html_i18n,
    get_antardasha_phala_i18n, get_important_antardasha_phala_i18n,
    get_planet_name_i18n, get_rashi_name_i18n, get_house_name_i18n,
    get_nakshatra_name_i18n, get_kundli_rashi_name_i18n,
    get_karakattwa_i18n, get_sade_sati_phase_name_i18n,
    get_dwadash_html_i18n, get_graha_bichar_html_i18n,
    translate_dosha_result, translate_yoga_result,
    get_dosha_labels, get_yoga_labels,
    get_shani_sare_sati_labels, translate_shani_sare_sati_data,
)
from shani_sare_sati_i18n import get_shani_sare_sati_analysis_html
from sade_sati_engine import get_sade_sati_report, render_sade_sati_html
from dasha_i18n import localize_dasha_hierarchy
from yoga_labels_data import YOGA_LABELS
# Inject YOGA_LABELS into prediction_i18n module namespace
import prediction_i18n
prediction_i18n.YOGA_LABELS = YOGA_LABELS

from panchanga import get_full_panchanga, get_rashi_lord
from expert_engine import generate_expert_report, normalize_lang
from expert_a4_html import build_expert_a4_html, build_expert_section_html
from panchanga_data import get_panchanga_with_times, get_all_planet_positions
from dosha_engine import get_complete_dosha_analysis
from yoga_engine import get_complete_yoga_analysis
from ai_engine import generate_ai_interpretation
from ai_engine_i18n import generate_ai_interpretation_i18n
from pdf_generator import generate_pdf_report, get_shani_sare_sati_data
from chat_engine import chat_with_ai, PREDEFINED_QUESTIONS
from rashifal_engine import (
    generate_rashifal,
    RASHI_NAMES as RASHIFAL_RASHI_NAMES,
    get_all_daily_rashiphal,
    get_daily_rashiphal_from_json,
    get_all_monthly_rashiphal,
    get_monthly_rashiphal_from_json,
    resolve_rashi_index,
)
from tripap_rista import get_tripap_rista, analyze_tripap_rista, TRIPAP_AGES
from dasha_engine import (
    get_full_dasha_prediction, get_all_maha_antar_predictions,
    get_eng_planet, get_asm_planet, get_planet_details, convert_planet_degrees_to_en,
    get_planet_state, check_bakri_by_degree_diff
)
from sannari_chakra import get_sannari_data, generate_sannari_svg, generate_sannari_html_table
from navatara_chakra import get_navatara_data, generate_navatara_html, generate_navatara_svg
from nakshatra_phala import get_nakshatra_phala, get_nakshatra_phala_html
from lagna_phala import get_lagna_phala, get_lagna_phala_html
from rashi_phala import get_rashi_phala, get_rashi_phala_html
from graha_bichar import get_all_graha_bichar, get_graha_bichar_html
from kundli_chart import draw_kundli_chart, draw_all_styles


def _normalize_pdf_chart_style(raw_style: str) -> str:
    """Return 'north' for North Indian diamond style, defaulting to 'bengali'."""
    val = str(raw_style or "").strip().lower()
    return "north" if val in ("north", "north_indian", "north_traditional", "diamond") else "bengali"
from patrika import generate_patrika_text
from kartari_dosha import generate_kartari_report
from ashtakavarga_engine import get_complete_ashtakavarga, generate_ashtakavarga_html, generate_ashtakavarga_pdf_html
from prastara_ashtakavarga_engine import GeneratePrastaraAshtakavarga, generate_pav_html
from graha_maitri import get_all_maitri_data, build_graha_maitri_pdf_html
from ratna_engine import get_ratna_data, build_ratna_html
from jotok_milan_engine import get_complete_jotok_milan, get_koota_name_asm, get_koota_icon
from jotok_milan_pdf import generate_jotok_milan_pdf
from small_antardasaphal import get_antardasha_phala, get_all_antardasha_phala_for_pdf
from importantantardasa import get_important_antardasha_phala
from dwadash_bhab_phala import get_dwadash_html, get_dwadash_text, get_dwadash_json, get_dwadash_phala
from auth_module import (
    register_user, login_user, login_or_register_google_user, login_admin, verify_email, verify_mobile,
    resend_otp, get_user_features, check_feature_access,
    get_all_feature_definitions, get_all_subscriptions, get_subscription_features,
    get_all_users, get_user_by_id, admin_toggle_user_active,
    admin_set_user_subscription, admin_end_user_subscription, admin_toggle_user_feature,
    admin_remove_user_feature_override, get_user_feature_overrides,
    login_required, admin_required,
    admin_update_subscription, admin_toggle_subscription_feature,
    get_subscription_by_id,
    ist_now, ist_today, sync_expired_subscriptions
)

# ─── Activity Tracking imports ───
from activity_tracker import (
    log_page_visit, log_feature_usage, log_rashifal_usage,
    get_user_rashifal_usage_today, get_user_rashifal_used_rashis_today,
    get_admin_dashboard_stats, get_user_activity_detail,
    get_all_users_activity_summary, get_special_topic_usage,
    start_user_session, end_user_session, end_all_user_sessions,
    can_free_user_login, get_today_session_count
)

# ─── Numerology imports ───
from numerology_engine import get_full_numerology_report
from numerology_pdf import generate_numerology_pdf
from numerology_chat import chat_numerology, NUMEROLOGY_QUESTIONS

# ─── Blog CMS imports ───
from blog_module import (
    ensure_blog_tables,
    get_published_posts,
    count_published_posts,
    get_all_posts_admin,
    get_post_by_slug,
    get_post_by_id,
    increment_post_views,
    get_previous_posts,
    get_adjacent_posts,
    get_blog_categories,
    create_blog_post,
    update_blog_post,
    delete_blog_post,
    save_blog_image,
    get_blog_image,
    list_blog_images,
    delete_blog_image,
    get_blog_header_config,
    set_blog_header_config,
)
try:
    ensure_blog_tables()
except Exception:
    pass

# ─── Helper: Get user subscription badge info ───
def get_user_sub_info(user_id=None):
    """Get subscription name, is_pro flag, and IST midnight expiry info."""
    if user_id is None:
        try:
            user_id = session.get('user_id', 0)
        except RuntimeError:
            user_id = 0
    if not user_id:
        return {
            'name_asm': 'অতিথি',
            'name': 'Guest',
            'is_pro': False,
            'id': 0,
            'expiry_date': None,
            'expiry_display': None,
            'days_left': None,
            'ends_tonight': False,
        }
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        try:
            sync_expired_subscriptions(conn, user_id=user_id)
        except Exception as exc:
            logger.warning(f"Subscription sync skipped in get_user_sub_info: {exc}")
        row = conn.execute(
            "SELECT s.name_asm, s.name, s.id, u.subscription_expiry FROM users u JOIN subscriptions s ON u.subscription_id = s.id WHERE u.id = ?",
            (user_id,)
        ).fetchone()
        if row:
            is_pro = row['id'] > 1
            raw_exp = (row['subscription_expiry'] or '').strip()[:10]
            expiry_date = raw_exp if (is_pro and raw_exp) else None
            expiry_display = None
            days_left = None
            ends_tonight = False
            if expiry_date:
                try:
                    today_ist = ist_today()
                    exp_dt = datetime.strptime(expiry_date, "%Y-%m-%d").date()
                    expiry_display = exp_dt.strftime("%d-%m-%Y")
                    ends_tonight = (exp_dt == today_ist)
                    days_left = max(1, (exp_dt - today_ist).days + 1) if exp_dt >= today_ist else 0
                except ValueError:
                    pass
            try:
                if session.get('user_id') == user_id:
                    session['subscription_id'] = row['id']
                    session['subscription_name'] = row['name_asm']
            except RuntimeError:
                pass
            return {
                'name_asm': row['name_asm'],
                'name': row['name'] or row['name_asm'],
                'is_pro': is_pro,
                'id': row['id'],
                'expiry_date': expiry_date,
                'expiry_display': expiry_display,
                'days_left': days_left,
                'ends_tonight': ends_tonight,
            }
        return {
            'name_asm': 'বিনামূলীয়া',
            'name': 'Free',
            'is_pro': False,
            'id': 1,
            'expiry_date': None,
            'expiry_display': None,
            'days_left': None,
            'ends_tonight': False,
        }
    finally:
        conn.close()

app = Flask(__name__)
app.secret_key = (
    os.environ.get("SESSION_SECRET_KEY")
    or os.environ.get("SECRET_KEY")
    or 'DhruvataraAI_2026_Secure_Secret_Key_8x7k9m2p'
)
# Respect reverse-proxy headers (X-Forwarded-Proto / Host) for Railway HTTPS OAuth redirects
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
if os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('FLASK_SESSION_COOKIE_SECURE', '').lower() == 'true':
    app.config['SESSION_COOKIE_SECURE'] = True

# ─── Google OAuth 2.0 (Authlib) ───
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
GOOGLE_REDIRECT_URI = (
    os.environ.get("GOOGLE_REDIRECT_URI", "").strip()
    or "https://dhrubataraai.com/auth/google/callback"
)

oauth = OAuth(app)
google_oauth = oauth.register(
    name='google',
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'},
)

# ─── Show actual errors in browser (for debugging) ───
app.config['PROPAGATE_EXCEPTIONS'] = True

# ─── Multi-language: Register template helpers ───
register_template_helpers(app)
app.jinja_env.globals['build_seo_context'] = build_seo_context
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 604800

# ─── Canonical URL enforcement (301 www/http, trailing slashes, redundant ?lang=) ───
@app.before_request
def canonicalize_request_url():
    """Enforce single canonical HTTPS apex domain and clean canonical URLs."""
    lower_path = (request.path or "").lower()
    if lower_path.startswith("/private_data") or lower_path.endswith((".db", ".sqlite", ".sqlite3")):
        abort(403)
    if request.method not in ("GET", "HEAD"):
        return None
    path = request.path or "/"
    if path == "/health" or path.startswith(("/static/", "/api/", "/set-language/")):
        return None

    host = (request.host or "").split(":")[0].lower()
    proto = (request.headers.get("X-Forwarded-Proto") or request.scheme or "https").split(",")[0].strip().lower()

    # 1. Production canonical domain & HTTPS 301 redirect (www -> apex, http -> https)
    if host == "www.dhrubataraai.com" or (host == "dhrubataraai.com" and proto == "http"):
        qs = request.query_string.decode("utf-8", "ignore")
        clean_p = path.rstrip("/") or "/" if len(path) > 1 else path
        target = f"https://dhrubataraai.com{clean_p}" + (f"?{qs}" if qs else "")
        return redirect(target, code=301)

    # 2. Strip duplicate trailing slashes on non-root GET paths
    if len(path) > 1 and path.endswith("/"):
        clean_p = path.rstrip("/") or "/"
        qs = request.query_string.decode("utf-8", "ignore")
        return redirect(clean_p + (f"?{qs}" if qs else ""), code=301)

    # 3. Consolidate redundant ?lang=as and untranslated ?lang=* parameters via 301 after saving cookie
    if request.method == "GET" and not path.startswith(("/admin", "/auth/", "/login")):
        lang_param = request.args.get("lang")
        if lang_param and lang_param in SUPPORTED_LANGUAGES:
            clean_p = path.rstrip("/") or "/"
            is_blog_article = clean_p.startswith("/blog/") and len(clean_p) > 6
            if clean_p in PAGE_SEO or is_blog_article:
                if lang_param == "as" or clean_p not in MULTILINGUAL_SITEMAP_PATHS or is_blog_article:
                    set_language(lang_param)
                    rem = [(k, v) for k, v in request.args.items(multi=True) if k != "lang"]
                    qs = urlencode(rem)
                    return redirect(clean_p + (f"?{qs}" if qs else ""), code=301)
    return None

# ─── Multi-language: Before request - detect/set language ───
@app.before_request
def before_request_language():
    """Detect and set language before each request."""
    # Check for language switch via query param
    lang_param = request.args.get('lang', None)
    if lang_param and lang_param in SUPPORTED_LANGUAGES:
        set_language(lang_param)
    # Initialize language for this request
    init_language_for_request()


_LAST_SUB_SWEEP_MONOTONIC = 0.0
_SUB_SWEEP_LOCK = threading.Lock()
_SUB_SWEEPER_STARTED = False


def _run_throttled_sub_sweep(user_id=None, min_interval_sec=45.0):
    """Keep active user session synced and periodically downgrade expired subscriptions in IST."""
    global _LAST_SUB_SWEEP_MONOTONIC
    if user_id:
        try:
            conn = sqlite3.connect(DB_PATH, timeout=15.0)
            conn.row_factory = sqlite3.Row
            try:
                sync_expired_subscriptions(conn, user_id=user_id)
                row = conn.execute(
                    "SELECT u.subscription_id, s.name_asm FROM users u LEFT JOIN subscriptions s ON u.subscription_id = s.id WHERE u.id = ?",
                    (user_id,)
                ).fetchone()
                if row:
                    session['subscription_id'] = row['subscription_id']
                    if row['name_asm']:
                        session['subscription_name'] = row['name_asm']
            finally:
                conn.close()
        except Exception as exc:
            logger.warning(f"User subscription sync skipped: {exc}")
    now_m = time.monotonic()
    if now_m - _LAST_SUB_SWEEP_MONOTONIC >= min_interval_sec:
        if _SUB_SWEEP_LOCK.acquire(blocking=False):
            try:
                _LAST_SUB_SWEEP_MONOTONIC = now_m
                sync_expired_subscriptions()
            except Exception as exc:
                logger.warning(f"Global subscription sweep skipped: {exc}")
            finally:
                _SUB_SWEEP_LOCK.release()


def _start_midnight_sub_sweeper():
    """Start daemon thread that sweeps expired subscriptions every 60s (12:00 AM IST midnight)."""
    global _SUB_SWEEPER_STARTED
    if _SUB_SWEEPER_STARTED:
        return
    if os.environ.get("FLASK_SKIP_SWEEPER") == "1":
        return
    _SUB_SWEEPER_STARTED = True

    def _sweeper_loop():
        while True:
            try:
                sync_expired_subscriptions()
            except Exception as exc:
                logger.warning(f"Background midnight sub sweeper error: {exc}")
            time.sleep(60)

    t = threading.Thread(target=_sweeper_loop, name="MidnightSubSweeper", daemon=True)
    t.start()


@app.before_request
def before_request_sync_subscriptions():
    """Ensure paid subscriptions past IST midnight expiry auto-downgrade cleanly."""
    path = request.path or "/"
    if path == "/health" or path.startswith("/static/"):
        return None
    _start_midnight_sub_sweeper()
    _run_throttled_sub_sweep(user_id=session.get('user_id'), min_interval_sec=45.0)
    return None

# ─── Language switcher route ───
@app.route("/set-language/<lang>")
def set_language_route(lang):
    """Set language and redirect back."""
    if set_language(lang):
        flash(get_text('lang_switched', lang), 'success')
    # Redirect to referrer or home
    referrer = request.referrer
    if referrer:
        return redirect(referrer)
    return redirect(url_for('home'))

# ─── Logging for Railway debugging ───
import logging
import traceback
import sys
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s', stream=sys.stdout)
logger = logging.getLogger(__name__)

# ─── Auto-initialize database on startup ───
try:
    from setup_db import setup_database
    setup_database()
    logger.info("Database initialized successfully")
except Exception as e:
    logger.error(f"Database init failed: {e}")
    logger.error(traceback.format_exc())

# ─── Health check endpoint (no DB needed) ───
@app.route("/health")
def health():
    return "OK", 200

# ─── Traceback debug endpoint ───
@app.route("/traceback")
def show_traceback():
    try:
        places = get_locations()
        return render_template("index.html",
            places=places, timezones=get_all_timezones(),
            user_features=None, feature_defs=[])
    except Exception as e:
        return f"<pre>ERROR: {e}\n\n{traceback.format_exc()}</pre>", 500

# ─── Favicon, Logo & PWA Manifest / Service Worker Routes ───
@app.route("/favicon.ico")
def favicon():
    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "icons", "favicon-64.png")
    if os.path.exists(icon_path):
        return send_file(icon_path, mimetype="image/png")
    return "", 204

@app.route("/logo.png")
@app.route("/Logo.png")
def app_logo():
    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "icons", "icon-192.png")
    if os.path.exists(icon_path):
        return send_file(icon_path, mimetype="image/png")
    return "", 204

@app.route("/manifest.json")
@app.route("/manifest.webmanifest")
def pwa_manifest():
    proto = request.headers.get("X-Forwarded-Proto", request.scheme)
    manifest_url = f"{proto}://{request.host}/manifest.json"
    manifest_data = {
        "id": "/",
        "name": "ধ্ৰুৱতৰা AI — Dhrubatara AI Vedic Astrology",
        "short_name": "ধ্ৰুৱতৰা AI",
        "description": "AI-powered Assamese, Bengali, Hindi & English Vedic Astrology, Kundli, Panchanga & KP Horoscope Platform",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "orientation": "any",
        "background_color": "#FFF8F0",
        "theme_color": "#FF6600",
        "prefer_related_applications": False,
        "related_applications": [
            {"platform": "webapp", "url": manifest_url}
        ],
        "icons": [
            {"src": "/static/icons/icon-192.png?v=3", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "/static/icons/icon-512.png?v=3", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "/static/icons/icon-maskable-512.png?v=3", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    resp = Response(
        json.dumps(manifest_data, ensure_ascii=False),
        mimetype="application/manifest+json",
    )
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp

@app.route("/sw.js")
def pwa_service_worker():
    sw_js = """
const CACHE_NAME = 'dhrubatara-ai-v3';
const ICON_ASSETS = [
    '/static/icons/icon-192.png?v=3',
    '/static/icons/icon-512.png?v=3',
    '/static/icons/apple-touch-icon.png?v=3',
    '/static/icons/favicon-64.png?v=3',
    '/manifest.json'
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => Promise.allSettled(ICON_ASSETS.map((url) => cache.add(url))))
            .then(() => self.skipWaiting())
    );
});

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys()
            .then((keys) => Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))))
            .then(() => self.clients.claim())
    );
});

self.addEventListener('fetch', (event) => {
    const req = event.request;
    if (req.method !== 'GET') return;
    const url = new URL(req.url);
    if (url.origin !== self.location.origin) return;

    if (url.pathname.startsWith('/static/icons/') || url.pathname === '/manifest.json') {
        event.respondWith(
            caches.match(req).then((cached) => cached || fetch(req))
        );
        return;
    }
});
""".strip()
    resp = Response(sw_js, mimetype="application/javascript")
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp

_COMPRESSIBLE_MIMETYPES = frozenset({
    "text/html",
    "text/css",
    "text/plain",
    "text/xml",
    "application/javascript",
    "text/javascript",
    "application/json",
    "application/xml",
    "image/svg+xml",
})


@app.after_request
def optimize_seo_response(response):
    """Apply static asset Cache-Control headers and GZip compression."""
    try:
        path = request.path or ""

        # Static and SEO endpoint cache headers (preserve /sw.js no-cache policy)
        if response.status_code == 200 and path != "/sw.js":
            if path.startswith("/static/") or path in ("/favicon.ico", "/logo.png", "/Logo.png", "/manifest.json"):
                if request.args.get("v"):
                    response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
                elif path.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".svg", ".woff", ".woff2", ".ttf")):
                    response.headers["Cache-Control"] = "public, max-age=604800"
                else:
                    response.headers["Cache-Control"] = "public, max-age=86400"
            elif path in ("/robots.txt", "/sitemap.xml"):
                response.headers["Cache-Control"] = "public, max-age=3600"

        # GZip compression for compressible text/HTML/JSON/XML/CSS/JS/SVG payloads
        accept_encoding = request.headers.get("Accept-Encoding", "").lower()
        mimetype = (response.mimetype or "").lower()
        can_buffer = (not response.is_streamed) or response.direct_passthrough
        if (
            request.method != "HEAD"
            and response.status_code == 200
            and "gzip" in accept_encoding
            and mimetype in _COMPRESSIBLE_MIMETYPES
            and "Content-Encoding" not in response.headers
            and "Content-Range" not in response.headers
            and can_buffer
        ):
            if response.content_length is not None and response.content_length > 10 * 1024 * 1024:
                return response
            if response.direct_passthrough:
                response.direct_passthrough = False
            raw_data = response.get_data()
            if len(raw_data) >= 500:
                compressed = gzip.compress(raw_data, compresslevel=6)
                if len(compressed) < len(raw_data):
                    response.set_data(compressed)
                    response.headers["Content-Encoding"] = "gzip"
                    response.headers["Content-Length"] = str(len(compressed))
                    response.headers.pop("Accept-Ranges", None)
                    response.vary.add("Accept-Encoding")
                    etag = response.headers.get("ETag")
                    if etag and not etag.endswith('-gzip"'):
                        if etag.endswith('"'):
                            response.headers["ETag"] = f'{etag[:-1]}-gzip"'
                        else:
                            response.headers["ETag"] = f'{etag}-gzip'
    except Exception as e:
        logger.warning(f"SEO response optimization skipped: {e}")
    return response


@app.after_request
def inject_pwa_assets(response):
    """Inject PWA head tags and Install App popup into full user-facing HTML pages."""
    try:
        if (
            response.status_code != 200
            or response.mimetype != "text/html"
            or response.direct_passthrough
            or request.path.startswith("/admin")
            or request.path.startswith("/api/")
        ):
            return response
        html = response.get_data(as_text=True)
        if "</head>" not in html or "</body>" not in html:
            return response
        changed = False
        if "/manifest.json" not in html:
            head_snippet = render_template("pwa_head.html")
            html = html.replace("</head>", f"{head_snippet}\n</head>", 1)
            changed = True
        if 'id="pwaInstallOverlay"' not in html:
            popup_snippet = render_template("pwa_install_popup.html")
            parts = html.rsplit("</body>", 1)
            if len(parts) == 2:
                html = f"{parts[0]}\n{popup_snippet}\n</body>{parts[1]}"
                changed = True
        uid = session.get('user_id')
        if uid and 'id="globalSubExpiryBar"' not in html:
            sub_bar_html = render_template(
                "_sub_expiry_bar.html",
                user_sub_info=get_user_sub_info(uid),
                lang=get_current_language(),
            )
            parts = html.rsplit("</body>", 1)
            if len(parts) == 2:
                html = f"{parts[0]}\n{sub_bar_html}\n</body>{parts[1]}"
                changed = True
        if changed:
            response.set_data(html)
    except Exception as e:
        logger.warning(f"PWA injection skipped: {e}")
    return response

# ─── Image Upload Configuration ───
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_astrologer_footer_html(user_id=None):
    """Generate HTML for astrologer details footer. Falls back to admin profile if user has none."""
    if user_id is None:
        user_id = session.get('user_id', 0)
    profile = get_astrologer_profile(user_id)
    if not profile:
        return ""

    lines = []
    inst = profile.get('institution_name', '').strip()
    name = profile.get('astrologer_name', '').strip()
    bio = profile.get('astrologer_bio', '').strip()
    addr = profile.get('address', '').strip()
    mob = profile.get('mobile', '').strip()

    if inst:
        lines.append(f'<div class="astro-footer-line astro-inst">{inst}</div>')
    if name:
        lines.append(f'<div class="astro-footer-line astro-name">{name}</div>')
    if bio:
        lines.append(f'<div class="astro-footer-line astro-bio">{bio}</div>')
    if addr:
        lines.append(f'<div class="astro-footer-line astro-addr">{addr}</div>')
    if mob:
        lines.append(f'<div class="astro-footer-line astro-mob">📞 {mob}</div>')

    if not lines:
        return ""

    return f"""
<div class="astrologer-page-footer">
    {''.join(lines)}
</div>"""

def get_all_images():
    """Get all admin images from DB."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT id, image_key, placement, page_target, filename, mime_type, width, height, alt_text, created_at, updated_at FROM admin_images ORDER BY placement, id"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def get_images_by_placement(placement, page_name=None):
    """Get images for a specific placement, optionally filtered by page."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        if page_name:
            rows = conn.execute(
                "SELECT id, image_key, placement, page_target, filename, mime_type, width, height, alt_text FROM admin_images WHERE placement = ? AND (page_target = 'all' OR page_target LIKE ?) ORDER BY id",
                (placement, f"%{page_name}%")
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, image_key, placement, page_target, filename, mime_type, width, height, alt_text FROM admin_images WHERE placement = ? ORDER BY id",
                (placement,)
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def get_image_data(image_id):
    """Get image binary data by ID."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute("SELECT * FROM admin_images WHERE id = ?", (image_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def save_image_to_db(image_key, placement, page_target, filename, mime_type, width, height, alt_text, image_data):
    """Save or update an image in DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        existing = conn.execute(
            "SELECT id FROM admin_images WHERE image_key = ?", (image_key,)
        ).fetchone()
        if existing:
            conn.execute('''
                UPDATE admin_images SET placement=?, page_target=?, filename=?, mime_type=?, width=?, height=?, alt_text=?, image_data=?, updated_at=CURRENT_TIMESTAMP
                WHERE image_key=?
            ''', (placement, page_target, filename, mime_type, width, height, alt_text, image_data, image_key))
        else:
            conn.execute('''
                INSERT INTO admin_images (image_key, placement, page_target, filename, mime_type, width, height, alt_text, image_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (image_key, placement, page_target, filename, mime_type, width, height, alt_text, image_data))
        conn.commit()
        return True
    except Exception as e:
        print(f"Image save error: {e}")
        return False
    finally:
        conn.close()

def delete_image_from_db(image_id):
    """Delete an image from DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("DELETE FROM admin_images WHERE id = ?", (image_id,))
        conn.commit()
        return True
    finally:
        conn.close()

def update_image_dimensions(image_id, width, height):
    """Update image dimensions."""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("UPDATE admin_images SET width=?, height=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (width, height, image_id))
        conn.commit()
        return True
    finally:
        conn.close()

rasis = ["মেষ", "বৃষ", "মিথুন", "কৰ্কট", "সিংহ", "কন্যা", "তুলা", "বৃশ্চিক", "ধনু", "মকৰ", "কুম্ভ", "মীন"]

# Planet short codes for kundli chart display (single Assamese letters)
PLANET_SHORT = {
    "ৰবি": "ৰ", "চন্দ্ৰ": "চ", "মংগল": "ম", "বুধ": "বু",
    "বৃহস্পতি": "বৃ", "শুক্ৰ": "শু", "শনি": "শ",
    "ৰাহু": "ৰা", "কেতু": "কে", "লগ্ন": "লং"
}

nakshatras = [
    "অশ্বিনী", "ভৰণী", "কৃত্তিকা", "ৰোহিণী", "মৃগশিৰা", "আৰ্দ্ৰা", "পুনৰ্বсу", "পুষ্যা", "অশ্লেষা",
    "মঘা", "পূৰ্বফাল্গুনী", "উত্তৰফাল্গুনী", "হস্তা", "চিত্ৰা", "স্বাতী", "বিশাখা", "অনুৰাধা", "জ্যেষ্ঠা",
    "মূল", "পূৰ্বাষাঢ়া", "উত্তৰাষাঢ়া", "শ্ৰৱণা", "ধনিষ্ঠা", "শতভিষা", "পূৰ্বভাদ্ৰপদ", "উত্তৰভাদ্ৰপদ", "ৰেৱতী"
]
dasa_lords = ["কেতু", "শুক্ৰ", "ৰবি", "চন্দ্ৰ", "মংগল", "ৰাহু", "বৃহস্পতি", "শনি", "বুধ"]
dasa_years = [7, 20, 6, 10, 7, 18, 16, 19, 17]

# Uppercase aliases for template use
RASHIS = rasis
NAKSHATRAS = nakshatras

def get_rasis_i18n(lang='as'):
    """Get rasi names in the specified language."""
    from prediction_i18n import get_panchanga_names_i18n
    return get_panchanga_names_i18n(lang)['RASHI_NAMES']

def get_nakshatras_i18n(lang='as'):
    """Get nakshatra names in the specified language."""
    from prediction_i18n import get_panchanga_names_i18n
    return get_panchanga_names_i18n(lang)['NAKSHATRA_NAMES']

def get_dasa_lords_i18n(lang='as'):
    """Get dasa lord names in the specified language."""
    from prediction_i18n import get_panchanga_names_i18n
    pnames = get_panchanga_names_i18n(lang)
    planet_names = pnames['PLANET_NAMES']
    return [
        planet_names.get('Ketu', 'Ketu'),
        planet_names.get('Venus', 'Venus'),
        planet_names.get('Sun', 'Sun'),
        planet_names.get('Moon', 'Moon'),
        planet_names.get('Mars', 'Mars'),
        planet_names.get('Rahu', 'Rahu'),
        planet_names.get('Jupiter', 'Jupiter'),
        planet_names.get('Saturn', 'Saturn'),
        planet_names.get('Mercury', 'Mercury'),
    ]

def get_planet_short_i18n(lang='as'):
    """Get planet short codes in the specified language."""
    from prediction_i18n import get_panchanga_names_i18n
    pnames = get_panchanga_names_i18n(lang)
    planet_names = pnames['PLANET_NAMES']
    short_map = {}
    for eng_key, name in planet_names.items():
        short_map[name] = name[0] if name else eng_key[0]
    from translations import get_text
    short_map[get_text('planet_lagna', lang)] = get_text('planet_lagna_short', lang)
    return short_map

def get_planet_names_i18n(lang='as'):
    """Get planet name dict (Assamese key -> i18n name)."""
    from prediction_i18n import get_panchanga_names_i18n
    pnames = get_panchanga_names_i18n(lang)
    planet_names = pnames['PLANET_NAMES']
    return {
        "ৰবি": planet_names.get('Sun', 'Sun'),
        "চন্দ্ৰ": planet_names.get('Moon', 'Moon'),
        "মংগল": planet_names.get('Mars', 'Mars'),
        "বুধ": planet_names.get('Mercury', 'Mercury'),
        "বৃহস্পতি": planet_names.get('Jupiter', 'Jupiter'),
        "শুক্ৰ": planet_names.get('Venus', 'Venus'),
        "শনি": planet_names.get('Saturn', 'Saturn'),
        "ৰাহু": planet_names.get('Rahu', 'Rahu'),
        "কেতু": planet_names.get('Ketu', 'Ketu'),
        "লগ্ন": get_text('planet_lagna', lang),
    }

def fmt_date(ymd_str):
    """Convert YYYY-MM-DD to DD/MM/YYYY for display"""
    if not ymd_str or '-' not in str(ymd_str):
        return str(ymd_str)
    y, m, d = str(ymd_str).split('-')
    return f"{d}/{m}/{y}"

def parse_dasha_date(date_str):
    """Parse DD/MM/YYYY dasha date string to datetime object."""
    try:
        d, m, y = date_str.split('/')
        return datetime(int(y), int(m), int(d))
    except (ValueError, AttributeError):
        return datetime(1900, 1, 1)

def filter_future_dasha_predictions(all_predictions):
    """Filter dasha predictions to only include those ending today or later."""
    today = datetime.now()
    future = []
    for dp in all_predictions:
        end_date = parse_dasha_date(dp.get('end', ''))
        if end_date >= today:
            future.append(dp)
    return future

def get_current_antardasha_info(dasa_data):
    """Find the currently running mahadasha and antardasha."""
    today = datetime.now()
    for md in dasa_data:
        md_end = parse_dasha_date(md.get('end', ''))
        md_start = parse_dasha_date(md.get('start', ''))
        if md_start <= today <= md_end:
            for ad in md.get('sub_dasas', []):
                ad_end = parse_dasha_date(ad.get('end', ''))
                ad_start = parse_dasha_date(ad.get('start', ''))
                if ad_start <= today <= ad_end:
                    return {
                        'maha_lord': md['md_lord'],
                        'antar_lord': ad['ad_lord'],
                        'start': ad['start'],
                        'end': ad['end']
                    }
            # If no antardasha matches, return first antardasha of current mahadasha
            if md.get('sub_dasas'):
                ad = md['sub_dasas'][0]
                return {
                    'maha_lord': md['md_lord'],
                    'antar_lord': ad['ad_lord'],
                    'start': ad['start'],
                    'end': ad['end']
                }
    # Fallback: first mahadasha, first antardasha
    if dasa_data and dasa_data[0].get('sub_dasas'):
        return {
            'maha_lord': dasa_data[0]['md_lord'],
            'antar_lord': dasa_data[0]['sub_dasas'][0]['ad_lord'],
            'start': dasa_data[0]['sub_dasas'][0]['start'],
            'end': dasa_data[0]['sub_dasas'][0]['end']
        }
    return None


def build_antardasha_html(dasa_hierarchy, planet_degrees, lagna_sign_index,
                          selected_maha=None, include_current_and_future_only=True, gender='male', lang=None):
    """
    Build HTML for antardasha phala filtered by mahadasha selection or current+future antardashas.
    - dasa_hierarchy: list of mahadasha dicts (with 'sub_dasas')
    - planet_degrees: mapping of planet Assamese names to sidereal degrees
    - lagna_sign_index: integer lagna index (0-11)
    - selected_maha: mahadasha lord name (Assamese) to restrict to, or None for all
    - include_current_and_future_only: if True, include only antardashas whose end >= today
    Returns HTML string.
    Supports i18n via the lang parameter; falls back to current language.
    """
    if lang is None:
        try:
            lang = get_current_language()
        except Exception:
            lang = 'as'
    today = datetime.now()
    html = '<div style="font-size:0.85rem;line-height:1.8;">'

    # Convert planet_degrees keys from Assamese to English for get_planet_details
    planet_degrees_en = convert_planet_degrees_to_en(planet_degrees)

    for md in dasa_hierarchy:
        if selected_maha and md.get('md_lord') != selected_maha:
            continue

        # Use localized display names; fall back to ASM only if display missing
        maha_name = md.get('md_lord_display') or md.get('md_lord', '')
        for ad in md.get('sub_dasas', []):
            # parse dates
            try:
                ad_end = parse_dasha_date(ad.get('end', ''))
                ad_start = parse_dasha_date(ad.get('start', ''))
            except Exception:
                ad_end = datetime(1900, 1, 1)
                ad_start = datetime(1900, 1, 1)

            if include_current_and_future_only and ad_end < today:
                continue

            antar_lord = ad.get('ad_lord_display') or ad.get('ad_lord', '')
            antar_lord_asm = ad.get('ad_lord', '')

            # Resolve planet details to get rasi and house (use English name for lookup)
            antar_eng = get_eng_planet(antar_lord_asm)
            pd = get_planet_details(antar_eng, planet_degrees_en, lagna_sign_index)
            phala_text = ''
            if pd:
                graha_asm = pd.get('name_asm', antar_lord_asm)
                rasi = pd.get('rasi', '')
                house = pd.get('house', '')
                try:
                    phala_text = get_antardasha_phala_i18n(graha_asm, rasi, house, lang)
                except Exception:
                    phala_text = ''

            # Format HTML block (localized planet names)
            html += f'<div style="margin-bottom:12px;padding:8px 12px;background:#fff8f0;border-left:3px solid #FF6600;border-radius:4px;">'
            html += f'<strong style="color:#1a237e;">{maha_name} → {antar_lord}</strong> '
            html += f' | {ad.get("start", "") } — {ad.get("end", "") }'
            if phala_text:
                html += f'<div style="margin-top:6px;color:#333;">{apply_gender(phala_text, gender)}</div>'
            html += '</div>'

    html += '</div>'
    return html

def build_important_antardasha_html(dasa_hierarchy, gender='male', lang=None):
    """
    Build HTML for antardasha phala using the new importantantardasa.py module
    (which reads from antardasha_data.json with detailed Mahadasha-Antardasha predictions).
    Includes only current and future antardashas.
    Returns HTML string.
    Supports i18n via the lang parameter; falls back to current language.
    """
    if lang is None:
        try:
            lang = get_current_language()
        except Exception:
            lang = 'as'
    today = datetime.now()
    html = '<div style="font-size:0.85rem;line-height:1.8;">'

    for md in dasa_hierarchy:
        # Use localized display names; fall back to ASM (md_lord/ad_lord) only if display missing
        maha_name = md.get('md_lord_display') or md.get('md_lord', '')
        # For the i18n function lookup we still need ASM values (it converts internally)
        maha_name_asm = md.get('md_lord', '')
        for ad in md.get('sub_dasas', []):
            # parse dates
            try:
                ad_end = parse_dasha_date(ad.get('end', ''))
                ad_start = parse_dasha_date(ad.get('start', ''))
            except Exception:
                ad_end = datetime(1900, 1, 1)
                ad_start = datetime(1900, 1, 1)

            if ad_end < today:
                continue

            antar_lord = ad.get('ad_lord_display') or ad.get('ad_lord', '')
            antar_lord_asm = ad.get('ad_lord', '')

            # Get phala from importantantardasa.py using Assamese planet names
            try:
                phala_text = get_important_antardasha_phala_i18n(maha_name_asm, antar_lord_asm, lang)
            except Exception:
                phala_text = ''

            # Format HTML block (localized planet names)
            html += f'<div style="margin-bottom:12px;padding:8px 12px;background:#fff8f0;border-left:3px solid #FF6600;border-radius:4px;">'
            html += f'<strong style="color:#1a237e;">{maha_name} \u2192 {antar_lord}</strong> '
            html += f' | {ad.get("start", "")} \u2014 {ad.get("end", "")}'
            if phala_text:
                html += f'<div style="margin-top:6px;color:#333;">{apply_gender(phala_text, gender)}</div>'
            html += '</div>'

    html += '</div>'
    return html


def build_important_dasha_predictions_list(
    dasa_hierarchy,
    gender='male',
    lang='as',
    mode='all_future',
    selected_maha=None,
    dasha_limit=0,
    dasha_skip=0,
):
    """Build Mahadasha-Antardasha predictions strictly from important_antardasha_{lang}.json.

    Modes:
      - 'all_future': all antardashas ending today or later (default)
      - 'current_onward': current antardasha through end of current mahadasha
      - 'selected_maha': all antardashas of selected_maha (matched by English or Assamese lord)
      - 'all_dashas': all 81 Mahadasha-Antardasha combinations from birth
    Applies dasha_skip / dasha_limit afterward so users can select any exact range.
    """
    today = datetime.now()
    sel_maha_norm = (selected_maha or "").strip().lower()
    items = []

    current_md_lord_en = None
    if mode == "current_onward":
        for md in dasa_hierarchy:
            try:
                md_start = parse_dasha_date(md.get('start', ''))
                md_end = parse_dasha_date(md.get('end', ''))
                if md_start <= today <= md_end:
                    current_md_lord_en = (md.get('md_lord_en') or "").strip().lower()
                    break
            except Exception:
                continue

    for md in dasa_hierarchy:
        maha_asm = md.get('md_lord', '')
        maha_en = md.get('md_lord_en') or get_eng_planet(maha_asm)
        maha_display = md.get('md_lord_display') or get_planet_name_i18n(maha_en, lang)

        if mode == "selected_maha" and sel_maha_norm:
            if maha_en.lower() != sel_maha_norm and maha_asm.lower() != sel_maha_norm:
                continue
        elif mode == "current_onward" and current_md_lord_en:
            if maha_en.lower() != current_md_lord_en:
                continue

        for ad in md.get('sub_dasas', []):
            try:
                ad_end = parse_dasha_date(ad.get('end', ''))
            except Exception:
                ad_end = datetime(1900, 1, 1)

            if mode in ("all_future", "current_onward") and ad_end < today:
                continue

            antar_asm = ad.get('ad_lord', '')
            antar_en = ad.get('ad_lord_en') or get_eng_planet(antar_asm)
            antar_display = ad.get('ad_lord_display') or get_planet_name_i18n(antar_en, lang)

            try:
                phala_text = get_important_antardasha_phala_i18n(maha_asm, antar_asm, lang)
            except Exception:
                phala_text = ''
            if phala_text:
                phala_text = apply_gender(phala_text, gender)

            items.append({
                "maha_asm": maha_asm,
                "maha_eng": maha_en,
                "maha_display": maha_display,
                "antar_asm": antar_asm,
                "antar_eng": antar_en,
                "antar_display": antar_display,
                "start": ad.get("start", ""),
                "end": ad.get("end", ""),
                "prediction": phala_text,
            })

    if mode == "current_onward" and not items:
        return build_important_dasha_predictions_list(
            dasa_hierarchy,
            gender=gender,
            lang=lang,
            mode="all_future",
            selected_maha=None,
            dasha_limit=dasha_limit,
            dasha_skip=dasha_skip,
        )

    if dasha_skip > 0 and dasha_skip < len(items):
        items = items[dasha_skip:]
    elif dasha_limit > 0 and dasha_limit < len(items):
        items = items[:dasha_limit]
    return items


def build_pratyantar_dasha_html(dasa_hierarchy, planet_degrees, lagna_sign_index, gender='male', lang=None):
    """
    Build HTML for pratyantar dasha phala (3rd level dasha).
    Shows ALL pratyantar dashas from today onward across ALL antardashas
    (not just the currently running one). Each pratyantar gets phala from small_antardasaphal.py.
    Returns HTML string.
    Supports i18n via the lang parameter; falls back to current language.
    """
    from translations import get_text as _get_text
    if lang is None:
        try:
            lang = get_current_language()
        except Exception:
            lang = 'as'
    # Localized labels
    lbl_mahadasha = _get_text('mahadasha', lang) or 'Mahadasha'
    lbl_antardasha = _get_text('antardasha', lang) or 'Antardasha'
    lbl_pratyantar = _get_text('pratyantar_dasha', lang) or 'Pratyantar Dasha'
    lbl_unavailable = _get_text('pratyantar_unavailable', lang) or ''
    lbl_no_pratyantar = _get_text('no_pratyantar', lang) or ''
    today = datetime.now()
    html = '<div style="font-size:0.85rem;line-height:1.8;">'

    # Convert planet_degrees keys from Assamese to English for get_planet_details
    planet_degrees_en = convert_planet_degrees_to_en(planet_degrees)

    for md in dasa_hierarchy:
        maha_name = md.get('md_lord_display') or md.get('md_lord', '')
        for ad in md.get('sub_dasas', []):
            # parse antardasha dates
            try:
                ad_end = parse_dasha_date(ad.get('end', ''))
                ad_start = parse_dasha_date(ad.get('start', ''))
            except Exception:
                ad_end = datetime(1900, 1, 1)
                ad_start = datetime(1900, 1, 1)

            # Skip antardashas that have already ended
            if ad_end < today:
                continue

            antar_lord = ad.get('ad_lord_display') or ad.get('ad_lord', '')

            # Header for this antardasha (localized)
            html += f'<div style="margin-bottom:16px;padding:10px 14px;background:linear-gradient(135deg,#1a237e,#283593);color:white;border-radius:6px;">'
            html += f'<strong style="font-size:1rem;">{maha_name} {lbl_mahadasha} \u2192 {antar_lord} {lbl_antardasha}</strong> '
            html += f'<span style="font-size:0.8rem;opacity:0.85;">({ad.get("start","")} \u2014 {ad.get("end","")})</span>'
            html += '</div>'

            # Now iterate pratyantar dashas within this antardasha
            pd_list = ad.get('pratyantar', [])
            if not pd_list:
                if lbl_unavailable:
                    html += f'<div style="padding:8px;color:#888;">{lbl_unavailable}</div>'
                continue

            has_any_pd = False
            for pd in pd_list:
                pd_lord = pd.get('lord_display') or pd.get('lord', '')
                pd_start = pd.get('start', '')
                pd_end = pd.get('end', '')

                # Parse pratyantar dates
                try:
                    pd_end_dt = parse_dasha_date(pd_end)
                    pd_start_dt = parse_dasha_date(pd_start)
                except Exception:
                    pd_end_dt = datetime(1900, 1, 1)
                    pd_start_dt = datetime(1900, 1, 1)

                # Only include pratyantar that ends today or later
                if pd_end_dt < today:
                    continue

                has_any_pd = True

                # Get phala for this pratyantar lord (use the English lord for planet lookup,
                # but the i18n function needs the Assamese graha name for its key conversion)
                pd_lord_eng = pd.get('lord_en') or get_eng_planet(pd.get('lord', ''))
                pd_detail = get_planet_details(pd_lord_eng, planet_degrees_en, lagna_sign_index)
                phala_text = ''
                if pd_detail:
                    graha_asm = pd_detail.get('name_asm', pd.get('lord', ''))
                    rasi = pd_detail.get('rasi', '')
                    house = pd_detail.get('house', '')
                    try:
                        phala_text = get_antardasha_phala_i18n(graha_asm, rasi, house, lang)
                    except Exception:
                        phala_text = ''

                # Format HTML block (localized)
                html += f'<div style="margin-bottom:10px;padding:8px 12px;background:#f3e5f5;border-left:3px solid #6A1B9A;border-radius:4px;">'
                html += f'<strong style="color:#6A1B9A;">\u2514 {pd_lord} {lbl_pratyantar}</strong> '
                html += f'<span style="font-size:0.8rem;color:#888;">({pd_start} \u2014 {pd_end})</span>'
                if phala_text:
                    html += f'<div style="margin-top:6px;color:#333;">{apply_gender(phala_text, gender)}</div>'
                html += '</div>'

            if not has_any_pd:
                if lbl_no_pratyantar:
                    html += f'<div style="padding:8px;color:#888;">{lbl_no_pratyantar}</div>'

    html += '</div>'
    return html

def build_vimsottari_summary(dasa_hierarchy, lang=None):
    """
    Build a complete Vimsottari Dasha Summary showing ALL 9 Mahadashas
    with their start and end dates, plus the currently running Antardasha.
    Returns a localized string for the given language.
    """
    from translations import get_text as _get_text
    if lang is None:
        try:
            lang = get_current_language()
        except Exception:
            lang = 'as'
    # Localized labels
    lbl_title = _get_text('vimsottari_summary_title', lang) or '【বিংশোত্তৰী দশা সাৰাংশ】'
    lbl_mahadasha = _get_text('mahadasha', lang) or 'মহাদশা'
    lbl_years = _get_text('vimsottari_years', lang) or 'বছৰ'
    lbl_from_to = _get_text('vimsottari_from_to', lang) or 'ৰ পৰা'
    lbl_until = _get_text('vimsottari_until', lang) or 'লৈ'
    lbl_current = _get_text('vimsottari_current', lang) or 'বৰ্তমান'
    lbl_under = _get_text('vimsottari_under', lang) or 'অন্তৰ্গত'
    lbl_antardasha = _get_text('antardasha', lang) or 'অন্তৰ্দশা'
    lbl_current_dasha = _get_text('vimsottari_current_dasha', lang) or 'বৰ্তমান চলি থকা দশা'
    lbl_unknown = _get_text('vimsottari_unknown', lang) or 'অজানা'

    if not dasa_hierarchy or len(dasa_hierarchy) == 0:
        return ""

    today = datetime.now()
    lines = []
    lines.append(lbl_title)
    lines.append("")

    current_md_lord = ""
    current_ad_lord = ""
    current_ad_start = ""
    current_ad_end = ""

    for i, md in enumerate(dasa_hierarchy):
        # Use localized display name; fall back to ASM only if display missing
        md_lord = md.get('md_lord_display') or md.get('md_lord', lbl_unknown)
        md_start = md.get('start', '')
        md_end = md.get('end', '')
        md_years = md.get('years', '')

        # Mark the currently running mahadasha
        md_start_dt = parse_dasha_date(md_start)
        md_end_dt = parse_dasha_date(md_end)
        is_current_md = (md_start_dt <= today <= md_end_dt)

        marker = f" ★ {lbl_current}" if is_current_md else ""
        # Localized format: "{i+1}. {md_lord} {lbl_mahadasha} ({md_years} {lbl_years}): {md_start} {lbl_from_to} {md_end} {lbl_until}{marker}"
        lines.append(f"{i+1}. {md_lord} {lbl_mahadasha} ({md_years} {lbl_years}): {md_start} {lbl_from_to} {md_end} {lbl_until}{marker}")

        # Find current antardasha
        if is_current_md:
            current_md_lord = md_lord
            for ad in md.get('sub_dasas', []):
                ad_start_dt = parse_dasha_date(ad.get('start', ''))
                ad_end_dt = parse_dasha_date(ad.get('end', ''))
                if ad_start_dt <= today <= ad_end_dt:
                    current_ad_lord = ad.get('ad_lord_display') or ad.get('ad_lord', '')
                    current_ad_start = ad.get('start', '')
                    current_ad_end = ad.get('end', '')
                    break

    lines.append("")
    if current_md_lord and current_ad_lord:
        # Localized: "{lbl_current_dasha}: {current_md_lord} {lbl_mahadasha} {lbl_under} {current_ad_lord} {lbl_antardasha} ({current_ad_start} {lbl_from_to} {current_ad_end} {lbl_until})।"
        lines.append(f"{lbl_current_dasha}: {current_md_lord} {lbl_mahadasha} {lbl_under} {current_ad_lord} {lbl_antardasha} ({current_ad_start} {lbl_from_to} {current_ad_end} {lbl_until})।")

    return "\n".join(lines)

def apply_gender(text: str, gender: str) -> str:
    """Replace জাতক/জাতিকা based on gender. Male->জাতক, Female->জাতিকা"""
    if not text:
        return text
    if gender == "female":
        text = text.replace("জাতক", "জাতিকা")
        text = text.replace("তেওঁৰ", "তাইৰ")
        text = text.replace("তেওঁক", "তাইক")
        text = text.replace("তেওঁলোক", "তাইহঁত")
    return text

def get_rasi_and_degree(longitude, lang=None):
    """
    Convert a sidereal longitude to (rasi_index, rasi_name, degree_dms).

    Returns degree as a DMS string (e.g., "17°47'23\"") instead of
    a raw decimal float, so templates always display Degree:Minute:Second.
    """
    if lang is None:
        lang = get_current_language()
    rasi_index = int(longitude / 30) % 12
    rasi_names = get_rasis_i18n(lang)
    degree_in_rasi = longitude % 30
    # Format as DMS
    d = int(degree_in_rasi)
    m = int((degree_in_rasi - d) * 60)
    s = int(round(((degree_in_rasi - d) * 60 - m) * 60))
    if s >= 60:
        s = 0; m += 1
    if m >= 60:
        m = 0; d += 1
    degree_dms = f"{d}°{m:02d}'{s:02d}\""
    return rasi_index, rasi_names[rasi_index], degree_dms

def get_nakshatra_details(longitude, lang=None):
    if lang is None:
        lang = get_current_language()
    nak_index = int(longitude / 13.333333) % 27
    nak_names = get_nakshatras_i18n(lang)
    dasa_lords_i18n = get_dasa_lords_i18n(lang)
    return nak_index, nak_names[nak_index], dasa_lords_i18n[nak_index % 9]

# --- ১/ সম্পূৰ্ণ ষোড়শবৰ্গ কুণ্ডলী গণনা ইঞ্জিন (Shodashvarga - All 16 Varga Charts) ---
def calculate_varga(p_sidereal_lon, varga_number):
    """
    Proper Vedic Shodashvarga calculations per Brihat Parashara Hora Shastra (BPHS Ch. 6).
    Returns 0-indexed rasi (0=Mesha/Aries ... 11=Meena/Pisces).
    """
    total_deg = p_sidereal_lon % 360.0
    rasi_orig = int(total_deg / 30.0 + 1e-12) % 12
    deg_in_rasi = total_deg - (int(total_deg / 30.0 + 1e-12) * 30.0)
    if deg_in_rasi < 0.0:
        deg_in_rasi = 0.0
    elif deg_in_rasi >= 30.0:
        deg_in_rasi = 30.0 - 1e-12
    is_odd_sign = (rasi_orig % 2 == 0)  # 0=Aries(odd), 1=Taurus(even), ...

    def _part(n):
        return min(n - 1, max(0, int((deg_in_rasi * n) / 30.0 + 1e-12)))

    if varga_number == 1:  # D1 Rashi
        return rasi_orig

    elif varga_number == 2:  # D2 Hora (Parashara: Sun=Leo(4), Moon=Cancer(3))
        if is_odd_sign:
            return 4 if deg_in_rasi < 15.0 else 3
        else:
            return 3 if deg_in_rasi < 15.0 else 4

    elif varga_number == 3:  # D3 Drekkana (1st, 5th, 9th from sign itself)
        part = _part(3)
        return (rasi_orig + part * 4) % 12

    elif varga_number == 4:  # D4 Chaturthamsha (1st, 4th, 7th, 10th Kendras from sign itself)
        part = _part(4)
        return (rasi_orig + part * 3) % 12

    elif varga_number == 7:  # D7 Saptamsha (Odd: from self, Even: from 7th)
        part = _part(7)
        start = rasi_orig if is_odd_sign else (rasi_orig + 6) % 12
        return (start + part) % 12

    elif varga_number == 9:  # D9 Navamsha (Fire->Ar, Earth->Cp, Air->Li, Water->Cn)
        part = _part(9)
        element_start = (0, 9, 6, 3, 0, 9, 6, 3, 0, 9, 6, 3)
        return (element_start[rasi_orig] + part) % 12

    elif varga_number == 10:  # D10 Dashamsha (Odd: from self, Even: from 9th)
        part = _part(10)
        start = rasi_orig if is_odd_sign else (rasi_orig + 8) % 12
        return (start + part) % 12

    elif varga_number == 12:  # D12 Dwadasamsha (from sign itself)
        part = _part(12)
        return (rasi_orig + part) % 12

    elif varga_number == 16:  # D16 Shodashamsha (Movable->Ar, Fixed->Le, Dual->Sg)
        part = _part(16)
        if rasi_orig in (0, 3, 6, 9):
            start = 0
        elif rasi_orig in (1, 4, 7, 10):
            start = 4
        else:
            start = 8
        return (start + part) % 12

    elif varga_number == 20:  # D20 Vimshamsha (Movable->Ar, Fixed->Sg, Dual->Le)
        part = _part(20)
        if rasi_orig in (0, 3, 6, 9):
            start = 0
        elif rasi_orig in (1, 4, 7, 10):
            start = 8
        else:
            start = 4
        return (start + part) % 12

    elif varga_number == 24:  # D24 Chaturvimshamsha / Siddhamsha (Odd->Le, Even->Cn)
        part = _part(24)
        start = 4 if is_odd_sign else 3
        return (start + part) % 12

    elif varga_number == 27:  # D27 Saptavimshamsha / Bhamsha (Fire->Ar, Earth->Cn, Air->Li, Water->Cp)
        part = _part(27)
        element_start = (0, 3, 6, 9, 0, 3, 6, 9, 0, 3, 6, 9)
        return (element_start[rasi_orig] + part) % 12

    elif varga_number == 30:  # D30 Trimshamsha (BPHS Ch. 6 v. 22-23)
        if is_odd_sign:
            if deg_in_rasi < 5.0: return 0    # Mars (Aries)
            elif deg_in_rasi < 10.0: return 10  # Saturn (Aquarius)
            elif deg_in_rasi < 18.0: return 8   # Jupiter (Sagittarius)
            elif deg_in_rasi < 25.0: return 2   # Mercury (Gemini)
            else: return 6                      # Venus (Libra)
        else:
            if deg_in_rasi < 5.0: return 1    # Venus (Taurus)
            elif deg_in_rasi < 12.0: return 5   # Mercury (Virgo)
            elif deg_in_rasi < 20.0: return 11  # Jupiter (Pisces)
            elif deg_in_rasi < 25.0: return 9   # Saturn (Capricorn)
            else: return 7                      # Mars (Scorpio)

    elif varga_number == 40:  # D40 Khavedamsha (Odd->Ar, Even->Li)
        part = _part(40)
        start = 0 if is_odd_sign else 6
        return (start + part) % 12

    elif varga_number == 45:  # D45 Akshavedamsha (Movable->Ar, Fixed->Le, Dual->Sg)
        part = _part(45)
        if rasi_orig in (0, 3, 6, 9):
            start = 0
        elif rasi_orig in (1, 4, 7, 10):
            start = 4
        else:
            start = 8
        return (start + part) % 12

    elif varga_number == 60:  # D60 Shashtiamsha (count from sign itself per BPHS)
        part = _part(60)
        return (rasi_orig + part) % 12

    return rasi_orig

# --- ২/ বিংশোত্তৰী ৩-তৰপীয়া দশা ইঞ্জিন (Mahadasa, Antardasa & Pratyantardasa) ---
def get_full_dasa_hierarchy(moon_sidereal_lon, birth_date):
    nak_idx, _, _ = get_nakshatra_details(moon_sidereal_lon)
    elapsed_in_nak = moon_sidereal_lon - (nak_idx * 13.333333)
    remaining_ratio = (13.333333 - elapsed_in_nak) / 13.333333
    
    current_md_idx = nak_idx % 9
    md_remaining_days = int(dasa_years[current_md_idx] * remaining_ratio * 365.25)
    
    timeline = []
    current_date = birth_date
    
    # English dasa lords for language-neutral matching (used by JS)
    dasa_lords_en = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
    
    for i in range(9):
        idx = (current_md_idx + i) % 9
        md_lord = dasa_lords[idx]
        md_years = dasa_years[idx]
        
        md_end_date = current_date + timedelta(days=md_remaining_days if i == 0 else int(md_years * 365.25))
        md_entry = {"md_lord": md_lord, "md_lord_en": dasa_lords_en[idx], "start": fmt_date(current_date.strftime('%Y-%m-%d')), "end": fmt_date(md_end_date.strftime('%Y-%m-%d')), "years": md_years, "sub_dasas": []}
        
        ad_current_date = current_date
        for j in range(9):
            ad_idx = (idx + j) % 9
            ad_lord = dasa_lords[ad_idx]
            ad_days = int((md_years * dasa_years[ad_idx] / 120.0) * 365.25)
            if i == 0: ad_days = int(ad_days * remaining_ratio)
            
            ad_end_date = ad_current_date + timedelta(days=ad_days)
            if ad_end_date > md_end_date or j == 8: ad_end_date = md_end_date
            
            # প্ৰত্যন্তৰ দশা (Pratyantar) - structured list
            pd_current_date = ad_current_date
            pd_list = []
            for k in range(9):
                pd_idx = (ad_idx + k) % 9
                pd_days = int((md_years * dasa_years[ad_idx] * dasa_years[pd_idx] / 14400.0) * 365.25)
                if i == 0: pd_days = int(pd_days * remaining_ratio)
                pd_end_date = pd_current_date + timedelta(days=pd_days)
                if pd_end_date > ad_end_date or k == 8: pd_end_date = ad_end_date
                
                pd_list.append({
                    "lord": dasa_lords[pd_idx],
                    "lord_en": dasa_lords_en[pd_idx],
                    "start": fmt_date(pd_current_date.strftime('%Y-%m-%d')),
                    "end": fmt_date(pd_end_date.strftime('%Y-%m-%d'))
                })
                pd_current_date = pd_end_date
                
            md_entry["sub_dasas"].append({
                "ad_lord": ad_lord,
                "ad_lord_en": dasa_lords_en[ad_idx],
                "start": fmt_date(ad_current_date.strftime('%Y-%m-%d')),
                "end": fmt_date(ad_end_date.strftime('%Y-%m-%d')),
                "pratyantar": pd_list
            })
            ad_current_date = ad_end_date
            
        timeline.append(md_entry)
        current_date = md_end_date
    return timeline

def get_locations():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT place_name, latitude, longitude,
               COALESCE(state, ''), COALESCE(country, 'India'),
               COALESCE(timezone, 'Asia/Kolkata'), COALESCE(utc_offset, 5.5)
        FROM locations
        ORDER BY place_name
    """)
    places = [
        {
            "name": row[0],
            "lat": row[1],
            "lon": row[2],
            "state": row[3],
            "country": row[4],
            "ianaTimezone": row[5],
            "timezone": row[6],
            "utcOffset": row[6],
        }
        for row in cursor.fetchall()
    ]
    conn.close()
    return places

def get_coordinates(place_name):
    if not place_name:
        return None
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT latitude, longitude FROM locations WHERE place_name = ?", (place_name,))
    result = cursor.fetchone()
    if not result:
        cursor.execute("SELECT latitude, longitude FROM locations WHERE LOWER(place_name) = LOWER(?)", (place_name.strip(),))
        result = cursor.fetchone()
    if not result:
        cursor.execute(
            "SELECT latitude, longitude FROM locations WHERE LOWER(place_name) LIKE LOWER(?) ORDER BY LENGTH(place_name) LIMIT 1",
            (f"{place_name.strip()},%",)
        )
        result = cursor.fetchone()
    conn.close()
    return result

def get_location_details(place_name):
    """Return (lat, lon, utc_offset, iana_timezone) for a place name if found."""
    if not place_name:
        return None
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cleaned = place_name.strip()
    for sql, param in (
        ("SELECT latitude, longitude, COALESCE(utc_offset, 5.5), COALESCE(timezone, 'Asia/Kolkata') FROM locations WHERE place_name = ?", (cleaned,)),
        ("SELECT latitude, longitude, COALESCE(utc_offset, 5.5), COALESCE(timezone, 'Asia/Kolkata') FROM locations WHERE LOWER(place_name) = LOWER(?)", (cleaned,)),
        ("SELECT latitude, longitude, COALESCE(utc_offset, 5.5), COALESCE(timezone, 'Asia/Kolkata') FROM locations WHERE LOWER(place_name) LIKE LOWER(?) ORDER BY LENGTH(place_name) LIMIT 1", (f"{cleaned},%",)),
    ):
        cursor.execute(sql, param)
        result = cursor.fetchone()
        if result:
            conn.close()
            return result
    conn.close()
    return None

def get_all_timezones():
    """Return list of common world timezones with UTC offsets."""
    return [
        {"name": "UTC-12:00 (Baker Island)", "offset": -12.0},
        {"name": "UTC-11:00 (Midway Island, Samoa)", "offset": -11.0},
        {"name": "UTC-10:00 (Hawaii)", "offset": -10.0},
        {"name": "UTC-09:30 (Marquesas Islands)", "offset": -9.5},
        {"name": "UTC-09:00 (Alaska)", "offset": -9.0},
        {"name": "UTC-08:00 (Pacific Time - US/Canada)", "offset": -8.0},
        {"name": "UTC-07:00 (Mountain Time - US/Canada)", "offset": -7.0},
        {"name": "UTC-06:00 (Central Time - US/Canada)", "offset": -6.0},
        {"name": "UTC-05:00 (Eastern Time - US/Canada)", "offset": -5.0},
        {"name": "UTC-04:00 (Atlantic Time - Canada)", "offset": -4.0},
        {"name": "UTC-03:30 (Newfoundland)", "offset": -3.5},
        {"name": "UTC-03:00 (Brazil, Argentina)", "offset": -3.0},
        {"name": "UTC-02:00 (Mid-Atlantic)", "offset": -2.0},
        {"name": "UTC-01:00 (Azores, Cape Verde)", "offset": -1.0},
        {"name": "UTC+00:00 (UK, Ireland, Portugal)", "offset": 0.0},
        {"name": "UTC+01:00 (Central Europe, France, Germany)", "offset": 1.0},
        {"name": "UTC+02:00 (Eastern Europe, Egypt, South Africa)", "offset": 2.0},
        {"name": "UTC+03:00 (Moscow, Saudi Arabia, East Africa)", "offset": 3.0},
        {"name": "UTC+03:30 (Iran)", "offset": 3.5},
        {"name": "UTC+04:00 (UAE, Oman, Mauritius)", "offset": 4.0},
        {"name": "UTC+04:30 (Afghanistan)", "offset": 4.5},
        {"name": "UTC+05:00 (Pakistan, Maldives)", "offset": 5.0},
        {"name": "UTC+05:30 (India, Sri Lanka) ★", "offset": 5.5},
        {"name": "UTC+05:45 (Nepal)", "offset": 5.75},
        {"name": "UTC+06:00 (Bangladesh, Kazakhstan)", "offset": 6.0},
        {"name": "UTC+06:30 (Myanmar)", "offset": 6.5},
        {"name": "UTC+07:00 (Thailand, Vietnam, Indonesia)", "offset": 7.0},
        {"name": "UTC+08:00 (China, Singapore, Malaysia, Australia West)", "offset": 8.0},
        {"name": "UTC+08:45 (Eucla, Australia)", "offset": 8.75},
        {"name": "UTC+09:00 (Japan, Korea)", "offset": 9.0},
        {"name": "UTC+09:30 (Australia Central)", "offset": 9.5},
        {"name": "UTC+10:00 (Australia East, Papua New Guinea)", "offset": 10.0},
        {"name": "UTC+10:30 (Lord Howe Island)", "offset": 10.5},
        {"name": "UTC+11:00 (Solomon Islands, Vanuatu)", "offset": 11.0},
        {"name": "UTC+12:00 (New Zealand, Fiji)", "offset": 12.0},
        {"name": "UTC+13:00 (Tonga, Samoa)", "offset": 13.0},
        {"name": "UTC+14:00 (Line Islands)", "offset": 14.0},
    ]

# ─── Context Processor: Inject images into all templates ───
@app.context_processor
def inject_images():
    """Inject sidebar, footer, and plans images into all templates."""
    try:
        sidebar_images = get_images_by_placement('sidebar')
        footer_images = get_images_by_placement('footer')
        plans_images = get_images_by_placement('plans')
        general_images = get_images_by_placement('general')
        all_footer_images = sidebar_images + footer_images + plans_images + general_images
        return dict(
            sidebar_images=sidebar_images,
            footer_images=footer_images,
            plans_images=plans_images,
            general_images=general_images,
            all_footer_images=all_footer_images
        )
    except Exception as e:
        logger.error(f"Context processor error: {e}")
        return dict(
            sidebar_images=[], footer_images=[], plans_images=[],
            general_images=[], all_footer_images=[]
        )


@app.context_processor
def inject_seo_defaults():
    """Inject default centralized SEO context into all templates."""
    try:
        if getattr(g, "seo_override", None):
            return {"seo": g.seo_override}
        lang = get_current_language()
        query_lang = request.args.get('lang') if request else None
        req_path = request.path if request else "/"
        return {"seo": build_seo_context(req_path, lang=lang, query_lang=query_lang)}
    except Exception as e:
        logger.warning(f"SEO context injection fallback: {e}")
        return {"seo": build_seo_context("/", lang="as")}


@app.context_processor
def inject_user_sub_context():
    """Provide active user subscription metadata to all templates."""
    try:
        uid = session.get('user_id', 0) if session else 0
        return {"user_sub_info": get_user_sub_info(uid)}
    except Exception as e:
        logger.warning(f"user_sub_info context injection fallback: {e}")
        return {
            "user_sub_info": {
                'name_asm': 'অতিথি',
                'name': 'Guest',
                'is_pro': False,
                'id': 0,
                'expiry_date': None,
                'expiry_display': None,
                'days_left': None,
            }
        }

# ─── Jinja2 Filter: Check if image should show on current page ───
@app.template_filter('should_show')
def should_show_filter(image, page_name):
    """Check if an image should be displayed on the given page."""
    target = image.get('page_target', 'all') or 'all'
    if target == 'all':
        return True
    targets = [t.strip() for t in target.split(',')]
    return page_name in targets

@app.route("/")
def home():
    """Default landing page - serves public homepage for crawlers/guests, /kundli for signed-in users."""
    if 'user_id' in session:
        return redirect(url_for('kundli_page'))
    return login_page()


@app.route("/robots.txt")
def robots_txt():
    """Serve dynamic robots.txt pointing to XML sitemap and blocking private/API routes."""
    return Response(generate_robots_txt(), status=200, mimetype="text/plain; charset=utf-8")


@app.route("/sitemap.xml")
def sitemap_xml():
    """Serve dynamic multilingual sitemap.xml for public pages and any blog posts."""
    xml_body = generate_sitemap_xml(DB_PATH)
    return Response(xml_body, status=200, mimetype="application/xml; charset=utf-8")


@app.route("/api/search-places")
def api_search_places():
    """Search places by name, state, country, or timezone (with optional utc_offset filter)."""
    q = request.args.get("q", "").strip()
    tz_param = request.args.get("tz", "").strip()

    tz_filter = None
    if tz_param != "":
        try:
            tz_filter = float(tz_param)
        except (ValueError, TypeError):
            tz_filter = None

    if tz_filter is None and len(q) < 2:
        return jsonify([])

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    params = []
    where_clauses = []

    if q:
        like_q = f"%{q}%"
        where_clauses.append("(place_name LIKE ? OR state LIKE ? OR country LIKE ? OR timezone LIKE ?)")
        params.extend([like_q, like_q, like_q, like_q])
    if tz_filter is not None:
        where_clauses.append("ABS(COALESCE(utc_offset, 5.5) - ?) < 0.01")
        params.append(tz_filter)

    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

    if q:
        order_sql = """
            CASE
                WHEN LOWER(place_name) = LOWER(?) THEN 0
                WHEN LOWER(place_name) LIKE LOWER(?) THEN 1
                WHEN LOWER(place_name) LIKE LOWER(?) THEN 2
                WHEN LOWER(country) = LOWER(?) OR LOWER(state) = LOWER(?) THEN 3
                WHEN LOWER(place_name) LIKE LOWER(?) THEN 4
                ELSE 5
            END,
            LENGTH(place_name),
            place_name
        """
        params.extend([q, f"{q},%", f"{q}%", q, q, f"%{q}%"])
    else:
        order_sql = "place_name"

    cursor.execute(
        f"""
        SELECT place_name, latitude, longitude,
               COALESCE(state, ''), COALESCE(country, 'India'),
               COALESCE(timezone, 'Asia/Kolkata'), COALESCE(utc_offset, 5.5)
        FROM locations
        WHERE {where_sql}
        ORDER BY {order_sql}
        LIMIT 25
        """,
        params
    )
    results = [
        {
            "name": row[0],
            "lat": row[1],
            "lon": row[2],
            "state": row[3],
            "country": row[4],
            "ianaTimezone": row[5],
            "timezone": row[6],
            "utcOffset": row[6],
        }
        for row in cursor.fetchall()
    ]
    conn.close()
    return jsonify(results)

@app.route("/calculate", methods=["POST"])
def calculate():
    name = request.form.get("name")
    dob = request.form.get("dob")
    tob = request.form.get("tob")
    place = request.form.get("place", "")
    gender = request.form.get("gender", "male")

    # Get lat/lon - either from manual input or from DB
    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

    try:
        lat = float(lat_str) if lat_str else None
        lon = float(lon_str) if lon_str else None
    except (ValueError, TypeError):
        lat, lon = None, None

    # If lat/lon not provided manually, try DB
    if lat is None or lon is None:
        if place:
            coords = get_coordinates(place)
            if coords:
                lat, lon = coords
            else:
                lat, lon = 26.1445, 91.7362  # Default Guwahati
        else:
            lat, lon = 26.1445, 91.7362

    try:
        tz_offset = float(tz_str)
    except (ValueError, TypeError):
        tz_offset = 5.5

    try:
        ist_time = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                        (ist_time.hour + ist_time.minute / 60.0) - tz_offset)

        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)

        planets_dict = {
            "ৰবি": swe.SUN, "চন্দ্ৰ": swe.MOON, "মংগল": swe.MARS,
            "বুধ": swe.MERCURY, "বৃহস্পতি": swe.JUPITER, "শুক্ৰ": swe.VENUS,
            "শনি": swe.SATURN, "ৰাহু": swe.MEAN_NODE
        }

        planets_data = []
        p_sidereal_longitudes = {}
        planet_signs = {}
        planet_houses = {}
        lang = get_current_language()
        pnames = get_planet_names_i18n(lang)
        # Map Assamese planet name to English for i18n
        asm_to_en = {"ৰবি": "Sun", "চন্দ্ৰ": "Moon", "মংগল": "Mars", "বুধ": "Mercury",
                    "বৃহস্পতি": "Jupiter", "শুক্ৰ": "Venus", "শনি": "Saturn", "ৰাহু": "Rahu"}

        for p_name, p_id in planets_dict.items():
            pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            p_sidereal_longitudes[p_name] = pos[0]
            is_bakri = check_bakri_by_degree_diff(ist_time, p_id)
            r_idx, rasi, deg = get_rasi_and_degree(pos[0])
            nak_idx, nak, lord = get_nakshatra_details(pos[0])
            state = get_planet_state(p_name, r_idx, is_bakri,
                                     p_sidereal_longitudes.get("ৰবি", 0), pos[0], lang)
            planets_data.append({"name": pnames.get(p_name, p_name), "name_asm": p_name, "name_en": asm_to_en.get(p_name, ""),
                                 "rasi": rasi, "rasi_idx": r_idx, "degree": deg,
                                 "nakshatra": nak, "nak_idx": int(pos[0] / 13.333333) % 27, "lord": lord,
                                 "state": state})
            planet_signs[p_name] = r_idx

        # Ketu
        p_sidereal_longitudes["কেতু"] = (p_sidereal_longitudes["ৰাহু"] + 180) % 360
        r_idx_k, ketu_rasi, ketu_deg = get_rasi_and_degree(p_sidereal_longitudes["কেতু"])
        ketu_idx, ketu_nak, ketu_lord = get_nakshatra_details(p_sidereal_longitudes["কেতু"])
        ketu_idx = int(p_sidereal_longitudes["কেতু"] / 13.333333) % 27
        ketu_state = get_planet_state("কেতু", r_idx_k, True,
                                      p_sidereal_longitudes.get("ৰবি", 0), p_sidereal_longitudes["কেতু"], lang)
        planets_data.append({"name": pnames.get("কেতু", "কেতু"), "name_asm": "কেতু", "name_en": "Ketu",
                             "rasi": ketu_rasi, "rasi_idx": r_idx_k, "degree": ketu_deg,
                             "nakshatra": ketu_nak, "nak_idx": ketu_idx, "lord": ketu_lord,
                             "state": ketu_state})
        planet_signs["কেতু"] = r_idx_k

        # Lagna (Ascendant)
        cusps, ascmc = swe.houses(jd, lat, lon, b'P')
        asc_sidereal = (ascmc[0] - ayanamsa) % 360
        p_sidereal_longitudes["লগ্ন"] = asc_sidereal
        asc_rasi_idx, asc_rasi, asc_deg = get_rasi_and_degree(asc_sidereal)
        asc_nak_idx, asc_nak, asc_nak_lord = get_nakshatra_details(asc_sidereal)
        asc_nak_idx = int(asc_sidereal / 13.333333) % 27
        lagna_state = get_planet_state("লগ্ন", asc_rasi_idx, False,
                                       p_sidereal_longitudes.get("ৰবি", 0), asc_sidereal, lang)
        planets_data.append({"name": pnames.get("লগ্ন", "লগ্ন"), "name_asm": "লগ্ন", "name_en": "Lagna",
                             "rasi": asc_rasi, "rasi_idx": asc_rasi_idx, "degree": asc_deg,
                             "nakshatra": asc_nak, "nak_idx": asc_nak_idx, "lord": asc_nak_lord,
                             "state": lagna_state})
        planet_signs["লগ্ন"] = asc_rasi_idx

        # Calculate house positions for all planets
        for p_name, p_lon in p_sidereal_longitudes.items():
            house_idx = (int(p_lon / 30) - asc_rasi_idx) % 12
            planet_houses[p_name] = house_idx

        # Varga Charts - Complete Shodashvarga (16 divisional charts)
        vargas = {
            "D1": 1, "D2": 2, "D3": 3, "D4": 4, "D7": 7, "D9": 9,
            "D10": 10, "D12": 12, "D16": 16, "D20": 20, "D24": 24,
            "D27": 27, "D30": 30, "D40": 40, "D45": 45, "D60": 60
        }
        all_vargas = {}
        for v_code, v_num in vargas.items():
            all_vargas[v_code] = {}
            for p_key, p_lon in p_sidereal_longitudes.items():
                v_idx = calculate_varga(p_lon, v_num)
                if v_idx not in all_vargas[v_code]:
                    all_vargas[v_code][v_idx] = []
                all_vargas[v_code][v_idx].append(PLANET_SHORT.get(p_key, p_key[:2]))

        # Dasha
        dasa_hierarchy = get_full_dasa_hierarchy(p_sidereal_longitudes["চন্দ্ৰ"], ist_time)
        # Localize planet names in dasha hierarchy to current language
        dasa_hierarchy = localize_dasha_hierarchy(dasa_hierarchy, lang=lang)

        # Panchanga
        panchanga = get_full_panchanga(ist_time, lat, lon, tz_offset, lang=lang)

        # Dosha Analysis (i18n)
        dosha_results_raw = get_complete_dosha_analysis(planet_houses, p_sidereal_longitudes, planet_signs=planet_signs, asc_rasi_idx=asc_rasi_idx)
        dosha_results = translate_dosha_result(dosha_results_raw, lang)

        # Yoga Analysis (i18n)
        yoga_results_raw = get_complete_yoga_analysis(planet_houses, planet_signs, asc_rasi_idx, planet_longitudes=p_sidereal_longitudes)
        yoga_results = translate_yoga_result(yoga_results_raw, lang)

        # Tripap Rista Analysis (i18n)
        moon_nak_idx = get_nakshatra_details(p_sidereal_longitudes["চন্দ্ৰ"])[0] + 1  # 1-indexed
        lang = get_current_language()
        tripap_data = get_tripap_rista(moon_nak_idx, lang)
        tripap_analysis = analyze_tripap_rista(moon_nak_idx, planet_houses)

        # Sannari Chakra (i18n)
        sannari_data = get_sannari_data(moon_nak_idx, lang)
        sannari_svg = generate_sannari_svg(moon_nak_idx, nakshatras[moon_nak_idx - 1], lang=lang)

        # Navatara Chakra (i18n)
        navatara_data = get_navatara_data(moon_nak_idx, lang)
        navatara_svg = generate_navatara_svg(moon_nak_idx, lang=lang)

        # Nakshatra Phala (i18n)
        nakshatra_phala_text = apply_gender(get_nakshatra_phala_i18n(moon_nak_idx, lang), gender)
        your_characteristics_text = get_your_characteristics_i18n(moon_nak_idx, lang)

        # Lagna Phala & About You (i18n)
        lagna_phala_text = apply_gender(get_lagna_phala_i18n(asc_rasi_idx, lang), gender)
        your_nature_text = apply_gender(get_your_nature_i18n(asc_rasi_idx, lang), gender)

        # Rashi Phala (Moon sign based) (i18n)
        moon_rasi_idx = get_rasi_and_degree(p_sidereal_longitudes["চন্দ্ৰ"])[0]
        rashi_phala_text = apply_gender(get_rashi_phala_i18n(moon_rasi_idx, lang), gender)

        # Lagna Lord and Moon Rashi Lord (i18n - use user's language)
        lagna_lord = get_rashi_lord(asc_rasi_idx, lang)
        moon_rashi_lord = get_rashi_lord(moon_rasi_idx, lang)

        # Graha Bichar - all planets house-wise analysis (i18n)
        graha_bichar_data = get_all_graha_bichar(planet_houses)
        graha_bichar_html = get_graha_bichar_html_i18n(planet_houses, lang)

        # AI Interpretation
        ai_interpretation = (generate_ai_interpretation_i18n if lang != 'as' else generate_ai_interpretation)(
            name, planets_data, asc_rasi, dosha_results, yoga_results, dasa_hierarchy,
            asc_rasi_idx=asc_rasi_idx,
            planet_signs=planet_signs,
            moon_nak_name=get_nakshatra_name_i18n(moon_nak_idx - 1, lang),
            moon_rasi=get_rashi_name_i18n(moon_rasi_idx, lang),
            tripap_ages=TRIPAP_AGES.get(moon_nak_idx, []),
            navatara_data=navatara_data,
            sannari_data=sannari_data,
            lang=lang
        )

        # Dasha Predictions - all Mahadasha + Antardasha predictions
        all_dasha_predictions = get_all_maha_antar_predictions(
            dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx
        )
        # Apply gender to dasha predictions
        for dp in all_dasha_predictions:
            dp["prediction"] = apply_gender(dp["prediction"], gender)

        # Current dasha prediction (first mahadasha, first antardasha)
        current_maha_eng = get_eng_planet(dasa_hierarchy[0]["md_lord"])
        current_antar_eng = get_eng_planet(dasa_hierarchy[0]["sub_dasas"][0]["ad_lord"])
        current_dasha_prediction = apply_gender(
            get_full_dasha_prediction(
                current_maha_eng, current_antar_eng, "",
                p_sidereal_longitudes, asc_rasi_idx
            ), gender
        )

        # Apply gender to AI interpretation
        ai_interpretation = apply_gender(ai_interpretation, gender)

    except Exception as e:
        return f"<div style='padding:40px;font-family:Arial;text-align:center;'><h2 style='color:#c62828;'>গণনা ত্ৰুটি</h2><p>{str(e)}</p><a href='/'>আকৌ চেষ্টা কৰক</a></div>"

    # Get user subscription info for the result page
    user_subscription_name = "বিনামূলীয়া"
    user_subscription_id = 1
    all_subscriptions = []
    if session.get('user_id'):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT s.name_asm, s.id FROM users u JOIN subscriptions s ON u.subscription_id = s.id WHERE u.id = ?",
            (session['user_id'],)
        ).fetchone()
        if row:
            user_subscription_name = row['name_asm']
            user_subscription_id = row['id']
        # Get all subscriptions for the upgrade modal
        subs = conn.execute("SELECT * FROM subscriptions WHERE is_active = 1 ORDER BY id").fetchall()
        all_subscriptions = [dict(s) for s in subs]
        conn.close()

    # Saturn Sade Sati / Dhaiya data strictly from sade_sati.json (accurate transit dates)
    ss_report = get_sade_sati_report(moon_rasi=moon_rasi_idx, user_dob=dob, lang=lang)
    shani_sare_sati_data = ss_report["events"]
    shani_sare_sati_table_html = render_sade_sati_html(ss_report, mode="web")

    # Dwadash Bhab Phala - 12 House Results (only actual placements) (i18n)
    dwadash_html = get_dwadash_html_i18n(planet_houses=planet_houses, asc_rasi_idx=asc_rasi_idx, lang=lang)
    dwadash_json_data = get_dwadash_json(planet_houses=planet_houses, asc_rasi_idx=asc_rasi_idx)

    return render_template("result.html",
                           user_name=name, user_dob=dob, user_tob=tob, user_place=place,
                           gender=gender, lat=lat, lon=lon, timezone=tz_offset,
                           planets=planets_data, all_vargas=all_vargas,
                           asc_rasi_index=asc_rasi_idx, asc_rasi=asc_rasi,
                           lagna_lord=lagna_lord, moon_rashi_lord=moon_rashi_lord,
                           dasa_data=dasa_hierarchy, panchanga=panchanga,
                           dosha_results=dosha_results, yoga_results=yoga_results,
                           ai_interpretation=ai_interpretation,
                           tripap_data=tripap_data, tripap_ages=TRIPAP_AGES.get(moon_nak_idx, []),
                           all_dasha_predictions=all_dasha_predictions,
                           current_dasha_prediction=current_dasha_prediction,
                           sannari_data=sannari_data, sannari_svg=sannari_svg,
                           moon_nak_name=get_nakshatra_name_i18n(moon_nak_idx - 1, lang),
                           moon_nak_idx=moon_nak_idx,
                           navatara_data=navatara_data, navatara_svg=navatara_svg,
                           nakshatra_phala_text=nakshatra_phala_text,
                           your_characteristics_text=your_characteristics_text,
                           lagna_phala_text=lagna_phala_text,
                           your_nature_text=your_nature_text,
                           rashi_phala_text=rashi_phala_text,
                           moon_rasi=get_rashi_name_i18n(moon_rasi_idx, lang),
                           graha_bichar_data=graha_bichar_data,
                           graha_bichar_html=graha_bichar_html,
                           shani_sare_sati_data=shani_sare_sati_data,
                           shani_sare_sati_table_html=shani_sare_sati_table_html,
                           dwadash_html=dwadash_html,
                           dwadash_json_data=dwadash_json_data,
                           planet_houses=planet_houses,
                           planet_signs_raw=planet_signs,
                           user_features=get_user_features(session.get('user_id', 0)),
                           user_subscription_name=user_subscription_name,
                           user_subscription_id=user_subscription_id,
                           all_subscriptions=all_subscriptions,
                           user_sub_info=get_user_sub_info(session.get('user_id', 0)),
                           lang=get_current_language(),
                           dosha_labels=get_dosha_labels(lang),
                           yoga_labels=get_yoga_labels(lang),
                           shani_sare_sati_labels=get_shani_sare_sati_labels(lang),
                           shani_sare_sati_analysis_html=get_shani_sare_sati_analysis_html(lang))

@app.route("/download-pdf", methods=["POST"])
def download_pdf():
    """Generate and download PDF report."""
    name = request.form.get("name")
    dob = request.form.get("dob")
    tob = request.form.get("tob")
    place = request.form.get("place", "")
    gender = request.form.get("gender", "male")

    # If patrika public_name is provided, use it; otherwise fall back to name
    patrika_public_name = request.form.get("public_name", "").strip()
    if patrika_public_name:
        name = patrika_public_name

    # If patrika birth_district is provided, use it; otherwise fall back to place
    patrika_birth_district = request.form.get("birth_district", "").strip()
    if patrika_birth_district:
        place = patrika_birth_district

    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

    try:
        lat = float(lat_str) if lat_str else None
        lon = float(lon_str) if lon_str else None
    except (ValueError, TypeError):
        lat, lon = None, None

    if lat is None or lon is None:
        if place:
            coords = get_coordinates(place)
            if coords:
                lat, lon = coords
            else:
                lat, lon = 26.1445, 91.7362
        else:
            lat, lon = 26.1445, 91.7362

    try:
        tz_offset = float(tz_str)
    except (ValueError, TypeError):
        tz_offset = 5.5

    try:
        ist_time = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                        (ist_time.hour + ist_time.minute / 60.0) - tz_offset)

        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)

        planets_dict = {
            "ৰবি": swe.SUN, "চন্দ্ৰ": swe.MOON, "মংগল": swe.MARS,
            "বুধ": swe.MERCURY, "বৃহস্পতি": swe.JUPITER, "শুক্ৰ": swe.VENUS,
            "শনি": swe.SATURN, "ৰাহু": swe.MEAN_NODE
        }

        planets_data = []
        p_sidereal_longitudes = {}
        planet_signs = {}
        planet_houses = {}
        # [i18n fix] Get user's language and planet name map for PDF
        req_lang = request.form.get("lang", "").strip().lower()
        _pdf_lang = req_lang if req_lang in SUPPORTED_LANGUAGES else get_current_language()
        pnames = get_planet_names_i18n(_pdf_lang)

        for p_name, p_id in planets_dict.items():
            pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            p_sidereal_longitudes[p_name] = pos[0]
            is_bakri = check_bakri_by_degree_diff(ist_time, p_id)
            r_idx, rasi, deg = get_rasi_and_degree(pos[0])
            nak_idx, nak, lord = get_nakshatra_details(pos[0])
            # Use language-localized planet name to fix the mixing bug
            display_name = pnames.get(p_name, p_name)
            state = get_planet_state(p_name, r_idx, is_bakri,
                                     p_sidereal_longitudes.get("ৰবি", 0), pos[0], _pdf_lang)
            planets_data.append({"name": display_name, "name_asm": p_name, "name_en": get_eng_planet(p_name), "rasi": rasi, "rasi_idx": r_idx, "degree": deg,
                                 "nakshatra": nak, "nak_idx": nak_idx, "lord": lord,
                                 "state": state})
            planet_signs[p_name] = r_idx

        p_sidereal_longitudes["কেতু"] = (p_sidereal_longitudes["ৰাহু"] + 180) % 360
        r_idx_k, ketu_rasi, ketu_deg = get_rasi_and_degree(p_sidereal_longitudes["কেতু"])
        ketu_idx, ketu_nak, ketu_lord = get_nakshatra_details(p_sidereal_longitudes["কেতু"])
        ketu_state = get_planet_state("কেতু", r_idx_k, True,
                                      p_sidereal_longitudes.get("ৰবি", 0), p_sidereal_longitudes["কেতু"], _pdf_lang)
        planets_data.append({"name": pnames.get("কেতু", "কেতু"), "name_asm": "কেতু", "name_en": "Ketu", "rasi": ketu_rasi, "rasi_idx": r_idx_k, "degree": ketu_deg,
                             "nakshatra": ketu_nak, "nak_idx": ketu_idx, "lord": ketu_lord,
                             "state": ketu_state})
        planet_signs["কেতু"] = r_idx_k

        cusps, ascmc = swe.houses(jd, lat, lon, b'P')
        asc_sidereal = (ascmc[0] - ayanamsa) % 360
        p_sidereal_longitudes["লগ্ন"] = asc_sidereal
        asc_rasi_idx, asc_rasi, asc_deg = get_rasi_and_degree(asc_sidereal)
        asc_nak_idx, asc_nak, asc_nak_lord = get_nakshatra_details(asc_sidereal)
        lagna_state = get_planet_state("লগ্ন", asc_rasi_idx, False,
                                       p_sidereal_longitudes.get("ৰবি", 0), asc_sidereal, _pdf_lang)
        planets_data.append({"name": pnames.get("লগ্ন", "লগ্ন"), "name_asm": "লগ্ন", "name_en": "Lagna", "rasi": asc_rasi, "rasi_idx": asc_rasi_idx, "degree": asc_deg,
                             "nakshatra": asc_nak, "nak_idx": asc_nak_idx, "lord": asc_nak_lord,
                             "state": lagna_state})
        planet_signs["লগ্ন"] = asc_rasi_idx

        for p_name, p_lon in p_sidereal_longitudes.items():
            house_idx = (int(p_lon / 30) - asc_rasi_idx) % 12
            planet_houses[p_name] = house_idx

        dasa_hierarchy = get_full_dasa_hierarchy(p_sidereal_longitudes["চন্দ্ৰ"], ist_time)
        lang = _pdf_lang
        dasa_hierarchy = localize_dasha_hierarchy(dasa_hierarchy, lang=lang)
        panchanga = get_full_panchanga(ist_time, lat, lon, tz_offset, lang=lang)
        dosha_results_raw = get_complete_dosha_analysis(planet_houses, p_sidereal_longitudes, planet_signs=planet_signs, asc_rasi_idx=asc_rasi_idx)
        dosha_results = translate_dosha_result(dosha_results_raw, lang)
        yoga_results_raw = get_complete_yoga_analysis(planet_houses, planet_signs, asc_rasi_idx, planet_longitudes=p_sidereal_longitudes)
        yoga_results = translate_yoga_result(yoga_results_raw, lang)

        # Calculate moon indices BEFORE AI interpretation
        moon_nak_idx = get_nakshatra_details(p_sidereal_longitudes["চন্দ্ৰ"])[0] + 1
        moon_rasi_idx = get_rasi_and_degree(p_sidereal_longitudes["চন্দ্ৰ"])[0]
        navatara_data = get_navatara_data(moon_nak_idx)
        sannari_data = get_sannari_data(moon_nak_idx)

        ai_interpretation = (generate_ai_interpretation_i18n if lang != 'as' else generate_ai_interpretation)(
            name, planets_data, asc_rasi, dosha_results, yoga_results, dasa_hierarchy,
            asc_rasi_idx=asc_rasi_idx,
            planet_signs=planet_signs,
            moon_nak_name=get_nakshatra_name_i18n(moon_nak_idx - 1, lang),
            moon_rasi=get_rashi_name_i18n(moon_rasi_idx, lang),
            tripap_ages=TRIPAP_AGES.get(moon_nak_idx, []),
            navatara_data=navatara_data,
            sannari_data=sannari_data,
            lang=lang
        )

        # Varga Charts for PDF
        vargas = {
            "D1": 1, "D2": 2, "D3": 3, "D4": 4, "D7": 7, "D9": 9,
            "D10": 10, "D12": 12, "D16": 16, "D20": 20, "D24": 24,
            "D27": 27, "D30": 30, "D40": 40, "D45": 45, "D60": 60
        }
        all_vargas = {}
        for v_code, v_num in vargas.items():
            all_vargas[v_code] = {}
            for p_key, p_lon in p_sidereal_longitudes.items():
                v_idx = calculate_varga(p_lon, v_num)
                if v_idx not in all_vargas[v_code]:
                    all_vargas[v_code][v_idx] = []
                all_vargas[v_code][v_idx].append(PLANET_SHORT.get(p_key, p_key[:2]))

        # Tripap Rista for PDF
        tripap_data = get_tripap_rista(moon_nak_idx, lang)
        tripap_ages = TRIPAP_AGES.get(moon_nak_idx, [])

        # Sannari Chakra for PDF (with language support)
        sannari_html = generate_sannari_html_table(moon_nak_idx, nakshatras[moon_nak_idx - 1], lang=lang)

        # Navatara Chakra for PDF (with language support)
        navatara_html = generate_navatara_html(moon_nak_idx, lang=lang)

        # Nakshatra Phala for PDF
        nakshatra_phala_html = apply_gender(get_nakshatra_phala_html_i18n(moon_nak_idx, lang), gender)
        your_characteristics_html = get_your_characteristics_html_i18n(moon_nak_idx, lang)

        # Lagna Phala for PDF
        lagna_phala_html = apply_gender(get_lagna_phala_html_i18n(asc_rasi_idx, lang), gender)
        your_nature_html = apply_gender(get_your_nature_html_i18n(asc_rasi_idx, lang), gender)

        # Rashi Phala for PDF (Moon sign based, all 4 languages via rashi_phala_{lang}.json)
        rashi_phala_html = apply_gender(get_rashi_phala_html_i18n(moon_rasi_idx, lang), gender)

        # Lagna Lord and Moon Rashi Lord for PDF (i18n - use user's language)
        lagna_lord = get_rashi_lord(asc_rasi_idx, lang)
        moon_rashi_lord = get_rashi_lord(moon_rasi_idx, lang)
        moon_rasi = get_rashi_name_i18n(moon_rasi_idx, lang)

        # Graha Bichar for PDF (i18n)
        graha_bichar_html = get_graha_bichar_html_i18n(planet_houses, lang)

        # Dasha Predictions for PDF - use importantantardasa.py (new detailed JSON data)
        antardasha_phala_html = build_important_antardasha_html(
            dasa_hierarchy, gender=gender, lang=lang
        )

        # Build pratyantar dasha phala HTML (today onward, current antardasha only)
        # Check for edited phala from localStorage (sent as JSON string)
        edited_phala_map = {}
        edited_phala_str = request.form.get('edited_phala', '')
        if edited_phala_str:
            try:
                edited_phala_map = json.loads(edited_phala_str)
            except Exception:
                pass

        if edited_phala_map:
            pratyantar_dasha_html = build_pratyantar_dasha_html_editable(
                dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx,
                gender=gender, lang=lang, edited_phala_map=edited_phala_map
            )
        else:
            pratyantar_dasha_html = build_pratyantar_dasha_html(
                dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx, gender=gender, lang=lang
            )

        # Apply gender to AI interpretation
        ai_interpretation = apply_gender(ai_interpretation, gender)

        # Get astrologer profile for PDF footer (user's profile, fallback to admin)
        astrologer_profile = get_astrologer_profile(session.get('user_id', 0))

        # Generate patrika text for PDF
        patrika_text = generate_patrika_text(
            public_name=name,
            secret_name=request.form.get('secret_name', ''),
            father_name=request.form.get('father_name', ''),
            mother_name=request.form.get('mother_name', ''),
            birth_district=patrika_birth_district if patrika_birth_district else place,
            residence_district=request.form.get('residence_district', ''),
            residence=request.form.get('residence', ''),
            gender=gender,
            dob=dob, tob=tob,
            asc_rasi=asc_rasi, asc_rasi_idx=asc_rasi_idx, asc_degree=(asc_sidereal % 30.0),
            moon_rasi=moon_rasi, moon_rasi_idx=moon_rasi_idx,
            nakshatra_name=get_nakshatra_name_i18n(moon_nak_idx - 1, lang),
            nakshatra_idx=moon_nak_idx - 1,
            nakshatra_pada=panchanga.get('nakshatra', {}).get('pada', 1),
            panchanga=panchanga,
            lang=lang,
        )

        # Dwadash Bhab Phala for PDF (only actual placements) (i18n)
        dwadash_html = get_dwadash_html_i18n(planet_houses=planet_houses, asc_rasi_idx=asc_rasi_idx, lang=lang)

        # Vimsottari Dasha Summary for PDF
        vimsottari_summary = build_vimsottari_summary(dasa_hierarchy, lang=lang)

        # Graha Maitri for PDF
        graha_maitri_html = build_graha_maitri_pdf_html(planet_houses, lang)

        # Kartari Yoga for PDF (Subh Kartari / Paap Kartari)
        kartari_html = generate_kartari_report(planet_houses, lang)

        # Ashtakavarga for PDF (BAV, SAV, Yogarekha, Yogabindu)
        asm_to_en_sign = {"ৰবি": "Sun", "চন্দ্ৰ": "Moon", "মংগল": "Mars", "বুধ": "Mercury",
                          "বৃহস্পতি": "Jupiter", "শুক্ৰ": "Venus", "শনি": "Saturn"}
        ashtak_planet_signs = {}
        for asm_key, en_key in asm_to_en_sign.items():
            if asm_key in planet_signs:
                ashtak_planet_signs[en_key] = planet_signs[asm_key] + 1
        ashtak_lagna_sign = planet_signs.get("লগ্ন", 0) + 1
        ashtak_data = get_complete_ashtakavarga(ashtak_planet_signs, ashtak_lagna_sign)
        ashtakavarga_html = generate_ashtakavarga_pdf_html(ashtak_data, lang)

        # Prastara Ashtakavarga (PAV) for PDF
        pav_data = GeneratePrastaraAshtakavarga(ashtak_planet_signs, ashtak_lagna_sign)
        prastara_ashtakavarga_html = generate_pav_html(pav_data, lang)

        # Ratna (Gemstones) for PDF
        ratna_html = build_ratna_html(asc_rasi_idx, lang)

        chart_style = _normalize_pdf_chart_style(request.form.get("chart_style", "bengali"))
        pdf_bytes = generate_pdf_report(
            name, dob, tob, place, planets_data, panchanga,
            dosha_results, yoga_results, dasa_hierarchy, ai_interpretation,
            all_vargas, tripap_data, tripap_ages, asc_rasi,
            [], sannari_html, navatara_html,
            nakshatra_phala_html, lagna_phala_html, rashi_phala_html,
            graha_bichar_html=graha_bichar_html,
            antardasha_phala_html=antardasha_phala_html,
            dwadash_html=dwadash_html,
            vimsottari_summary=vimsottari_summary,
            lagna_lord=lagna_lord, moon_rashi_lord=moon_rashi_lord,
            moon_rasi=moon_rasi, gender=gender,
            astrologer_profile=astrologer_profile,
            patrika_text=patrika_text,
            pratyantar_dasha_html=pratyantar_dasha_html,
            graha_maitri_html=graha_maitri_html,
            kartari_html=kartari_html,
            ashtakavarga_html=ashtakavarga_html,
            prastara_ashtakavarga_html=prastara_ashtakavarga_html,
            ratna_html=ratna_html,
            your_nature_html=your_nature_html,
            your_characteristics_html=your_characteristics_html,
            lang=lang,
            lat=lat,
            lon=lon,
            tz_offset=tz_offset,
            chart_style=chart_style
        )

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Dhruvatara_AI_{name.replace(" ", "_")}.pdf'
        )

    except Exception as e:
        return f"<div style='padding:40px;font-family:Arial;text-align:center;'><h2 style='color:#c62828;'>PDF নিৰ্মাণ ত্ৰুটি</h2><p>{str(e)}</p><a href='/'>আকৌ চেষ্টা কৰক</a></div>"

@app.route("/api/kartari-report", methods=["POST"])
def api_kartari_report():
    try:
        data = request.get_json(silent=True) or request.form
        planet_houses = data.get('planet_houses')
        if isinstance(planet_houses, str):
            planet_houses = json.loads(planet_houses)
        if not planet_houses:
            return jsonify({'success': False, 'message': 'Planet house data missing.'}), 400
        lang = data.get('lang', get_current_language())
        report = generate_kartari_report(planet_houses, lang)
        return jsonify({'success': True, 'report': report})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route("/api/ashtakavarga-report", methods=["POST"])
def api_ashtakavarga_report():
    """API endpoint for Ashtakavarga analysis modal."""
    try:
        data = request.get_json(silent=True) or request.form
        planet_signs_raw = data.get('planet_signs')
        lagna_sign = data.get('lagna_sign')
        
        if isinstance(planet_signs_raw, str):
            planet_signs_raw = json.loads(planet_signs_raw)
        if isinstance(lagna_sign, str):
            lagna_sign = int(lagna_sign)
        
        if not planet_signs_raw or lagna_sign is None:
            return jsonify({'success': False, 'message': 'Planet signs or lagna sign missing.'}), 400
        
        # Convert lagna_sign from 0-based to 1-based if needed
        # The frontend sends 0-based (0-11), engine expects 1-based (1-12)
        if 0 <= lagna_sign <= 11:
            lagna_sign = lagna_sign + 1
        
        lang = data.get('lang', get_current_language())
        
        # Calculate complete Ashtakavarga
        ashtak_data = get_complete_ashtakavarga(planet_signs_raw, lagna_sign)
        report = generate_ashtakavarga_html(ashtak_data, lang)
        
        return jsonify({'success': True, 'report': report})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route("/api/prastara-ashtakavarga-report", methods=["POST"])
def api_prastara_ashtakavarga_report():
    """API endpoint for Prastara Ashtakavarga (PAV) analysis."""
    try:
        data = request.get_json(silent=True) or request.form
        planet_signs_raw = data.get('planet_signs')
        lagna_sign = data.get('lagna_sign')
        
        if isinstance(planet_signs_raw, str):
            planet_signs_raw = json.loads(planet_signs_raw)
        if isinstance(lagna_sign, str):
            lagna_sign = int(lagna_sign)
        
        if not planet_signs_raw or lagna_sign is None:
            return jsonify({'success': False, 'message': 'Planet signs or lagna sign missing.'}), 400
        
        # Convert lagna_sign from 0-based to 1-based if needed
        if 0 <= lagna_sign <= 11:
            lagna_sign = lagna_sign + 1
        
        lang = data.get('lang', get_current_language())
        
        # Calculate Prastara Ashtakavarga (PAV)
        pav_data = GeneratePrastaraAshtakavarga(planet_signs_raw, lagna_sign)
        report = generate_pav_html(pav_data, lang)
        
        return jsonify({'success': True, 'report': report})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# ═══════════════════════════════════════════
#  GRAHA MAITRI (Planetary Friendship)
# ═══════════════════════════════════════════

@app.route("/graha-maitri")
def graha_maitri_page():
    """Graha Maitri page - shows planetary friendship charts publicly."""
    lang = get_current_language()
    user_id = session.get('user_id')
    user_features = get_user_features(user_id) if user_id else None
    feature_defs = get_all_feature_definitions() if user_id else []
    user_sub_info = get_user_sub_info(user_id) if user_id else None
    sidebar_images = get_images_by_placement('sidebar')
    footer_images = get_images_by_placement('footer')
    plans_images = get_images_by_placement('plans')
    general_images = get_images_by_placement('general')
    all_footer_images = sidebar_images + footer_images + plans_images + general_images
    
    return render_template("graha_maitri.html",
                           lang=lang,
                           user_features=user_features,
                           feature_defs=feature_defs,
                           user_sub_info=user_sub_info,
                           all_footer_images=all_footer_images)


@app.route("/api/graha-maitri", methods=["POST"])
def api_graha_maitri():
    """API endpoint to calculate Graha Maitri from planet house positions."""
    if 'user_id' not in session:
        return jsonify({'success': False, 'require_login': True, 'message': 'লগইন কৰা আৱশ্যক।'}), 401
    try:
        data = request.get_json(silent=True) or {}
        planet_houses = data.get('planet_houses', {})
        lang = data.get('lang', get_current_language())
        
        if not planet_houses:
            return jsonify({'success': False, 'message': 'Planet house data missing.'}), 400
        
        maitri_data = get_all_maitri_data(planet_houses, lang)
        return jsonify({'success': True, 'data': maitri_data})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# ═══════════════════════════════════════════
#  RATNA (Gemstones)
# ═══════════════════════════════════════════

@app.route("/ratna")
def ratna_page():
    """Ratna page - shows gemstone recommendations based on Lagna publicly."""
    lang = get_current_language()
    user_id = session.get('user_id')
    user_features = get_user_features(user_id) if user_id else None
    feature_defs = get_all_feature_definitions() if user_id else []
    user_sub_info = get_user_sub_info(user_id) if user_id else None
    sidebar_images = get_images_by_placement('sidebar')
    footer_images = get_images_by_placement('footer')
    plans_images = get_images_by_placement('plans')
    general_images = get_images_by_placement('general')
    all_footer_images = sidebar_images + footer_images + plans_images + general_images
    
    # Try to get ascendant rashi from sessionStorage (passed via query param or session)
    asc_rasi_idx = request.args.get('asc', None)
    ratna_data = None
    if asc_rasi_idx is not None:
        try:
            asc_rasi_idx = int(asc_rasi_idx)
            ratna_data = get_ratna_data(asc_rasi_idx, lang)
        except (ValueError, TypeError):
            pass
    
    return render_template("ratna.html",
                           lang=lang,
                           user_features=user_features,
                           feature_defs=feature_defs,
                           user_sub_info=user_sub_info,
                           all_footer_images=all_footer_images,
                           ratna_data=ratna_data)


@app.route("/api/ratna", methods=["POST"])
def api_ratna():
    """API endpoint to get Ratna (gemstone) data from ascendant rashi index."""
    if 'user_id' not in session:
        return jsonify({'success': False, 'require_login': True, 'message': 'লগইন কৰা আৱশ্যক।'}), 401
    try:
        data = request.get_json(silent=True) or {}
        asc_rasi_idx = data.get('asc_rasi_idx', None)
        lang = data.get('lang', get_current_language())
        
        if asc_rasi_idx is None:
            return jsonify({'success': False, 'message': 'Ascendant rashi index missing.'}), 400
        
        asc_rasi_idx = int(asc_rasi_idx)
        if asc_rasi_idx < 0 or asc_rasi_idx > 11:
            return jsonify({'success': False, 'message': 'Invalid ascendant rashi index.'}), 400
        
        ratna_data = get_ratna_data(asc_rasi_idx, lang)
        return jsonify({'success': True, 'data': ratna_data})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route("/generate-patrika", methods=["POST"])
def generate_patrika():
    """Generate patrika text from form data."""
    # Check feature access - only paid users can generate patrika
    if session.get('user_id'):
        if not check_feature_access(session['user_id'], 'patrika_pdf'):
            return jsonify({'error': 'পত্ৰিকা বনাবলৈ প্ৰ\' ভাৰ্চনলৈ আপগ্ৰেড কৰক।'}), 403
    try:
        data = request.get_json()
        lang = data.get("lang", get_current_language())
        patrika_text = generate_patrika_text(
            public_name=data.get('public_name', ''),
            secret_name=data.get('secret_name', ''),
            father_name=data.get('father_name', ''),
            mother_name=data.get('mother_name', ''),
            birth_district=data.get('birth_district', ''),
            residence_district=data.get('residence_district', ''),
            residence=data.get('residence', ''),
            gender=data.get('blessing', data.get('gender', 'male')),
            dob=data.get('dob', ''),
            tob=data.get('tob', ''),
            asc_rasi=data.get('asc_rasi', ''),
            asc_rasi_idx=int(data.get('asc_rasi_idx', 0)),
            asc_degree=float(data.get('asc_degree', 0)),
            moon_rasi=data.get('moon_rasi', ''),
            moon_rasi_idx=int(data.get('moon_rasi_idx', 0)),
            nakshatra_name=data.get('nakshatra_name', ''),
            nakshatra_idx=int(data.get('nakshatra_idx', 0)),
            nakshatra_pada=int(data.get('nakshatra_pada', 1)),
            panchanga={
                'tithi': {'name': data.get('tithi_name', '—')},
                'paksha': data.get('paksha', ''),
                'nakshatra': {'name': data.get('nakshatra_name', '—'), 'index': int(data.get('nakshatra_idx', 0)), 'pada': int(data.get('nakshatra_pada', 1))},
                'yoga': {'name': data.get('yoga_name', '—')},
                'karana': {'name': data.get('karana_name', '—')},
                'vaar': {'name': data.get('vaar_name', '—'), 'index': int(data.get('vaar_idx', 0))},
                'masa': {'name': data.get('masa_name', '—')},
                'varna': data.get('varna', '—'),
                'gana': data.get('gana', '—'),
                'sunrise': data.get('sunrise', '06:00'),
            },
            lang=lang,
        )
        return jsonify({'patrika_text': patrika_text})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route("/download-patrika-pdf", methods=["POST"])
def download_patrika_pdf():
    """Generate PDF with patrika text below D1 chart."""
    # Check feature access - only paid users can download patrika PDF
    if session.get('user_id'):
        if not check_feature_access(session['user_id'], 'patrika_pdf'):
            return "<div style='padding:40px;font-family:Arial;text-align:center;'><h2 style='color:#c62828;'>🔒 প্ৰৱেশ নিষেধ</h2><p>পত্ৰিকা PDF ডাউনলোড কৰিবলৈ প্ৰ' ভাৰ্চনলৈ আপগ্ৰেড কৰক।</p><a href='/'>আকৌ চেষ্টা কৰক</a></div>"
    # Recalculate everything (same as download_pdf) but add patrika text
    name = request.form.get("name", request.form.get("public_name", ""))
    dob = request.form.get("dob")
    tob = request.form.get("tob")
    place = request.form.get("place", "")
    gender = request.form.get("gender", request.form.get("blessing", "male"))

    # If patrika public_name is provided, use it; otherwise fall back to name
    patrika_public_name = request.form.get("public_name", "").strip()
    if patrika_public_name:
        name = patrika_public_name

    # If patrika birth_district is provided, use it; otherwise fall back to place
    patrika_birth_district = request.form.get("birth_district", "").strip()
    if patrika_birth_district:
        place = patrika_birth_district
    
    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"
    
    try:
        lat = float(lat_str) if lat_str else None
        lon = float(lon_str) if lon_str else None
    except (ValueError, TypeError):
        lat, lon = None, None
    
    if lat is None or lon is None:
        if place:
            coords = get_coordinates(place)
            if coords:
                lat, lon = coords
            else:
                lat, lon = 26.1445, 91.7362
        else:
            lat, lon = 26.1445, 91.7362
    
    try:
        tz_offset = float(tz_str)
    except (ValueError, TypeError):
        tz_offset = 5.5
    
    try:
        ist_time = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                        (ist_time.hour + ist_time.minute / 60.0) - tz_offset)
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)
        
        planets_dict = {
            "ৰবি": swe.SUN, "চন্দ্ৰ": swe.MOON, "মংগল": swe.MARS,
            "বুধ": swe.MERCURY, "বৃহস্পতি": swe.JUPITER, "শুক্ৰ": swe.VENUS,
            "শনি": swe.SATURN, "ৰাহু": swe.MEAN_NODE
        }
        
        planets_data = []
        p_sidereal_longitudes = {}
        planet_signs = {}
        planet_houses = {}
        # [i18n fix] Get planet name map for PDF
        req_lang = request.form.get("lang", "").strip().lower()
        _pdf_lang = req_lang if req_lang in SUPPORTED_LANGUAGES else get_current_language()
        pnames = get_planet_names_i18n(_pdf_lang)
        
        for p_name, p_id in planets_dict.items():
            pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            p_sidereal_longitudes[p_name] = pos[0]
            is_bakri = check_bakri_by_degree_diff(ist_time, p_id)
            r_idx, rasi, deg = get_rasi_and_degree(pos[0])
            nak_idx, nak, lord = get_nakshatra_details(pos[0])
            state = get_planet_state(p_name, r_idx, is_bakri,
                                     p_sidereal_longitudes.get("ৰবি", 0), pos[0], _pdf_lang)
            planets_data.append({"name": p_name, "name_asm": p_name, "name_en": get_eng_planet(p_name), "rasi": rasi, "rasi_idx": r_idx, "degree": deg,
                                 "nakshatra": nak, "nak_idx": nak_idx, "lord": lord,
                                 "state": state})
            planet_signs[p_name] = r_idx
        
        p_sidereal_longitudes["কেতু"] = (p_sidereal_longitudes["ৰাহু"] + 180) % 360
        r_idx_k, ketu_rasi, ketu_deg = get_rasi_and_degree(p_sidereal_longitudes["কেতু"])
        ketu_idx, ketu_nak, ketu_lord = get_nakshatra_details(p_sidereal_longitudes["কেতু"])
        ketu_state = get_planet_state("কেতু", r_idx_k, True,
                                      p_sidereal_longitudes.get("ৰবি", 0), p_sidereal_longitudes["কেতু"], _pdf_lang)
        planets_data.append({"name": pnames.get("কেতু", "কেতু"), "name_asm": "কেতু", "name_en": "Ketu", "rasi": ketu_rasi, "rasi_idx": r_idx_k, "degree": ketu_deg,
                             "nakshatra": ketu_nak, "nak_idx": ketu_idx, "lord": ketu_lord,
                             "state": ketu_state})
        planet_signs["কেতু"] = r_idx_k
        
        cusps, ascmc = swe.houses(jd, lat, lon, b'P')
        asc_sidereal = (ascmc[0] - ayanamsa) % 360
        p_sidereal_longitudes["লগ্ন"] = asc_sidereal
        asc_rasi_idx, asc_rasi, asc_deg = get_rasi_and_degree(asc_sidereal)
        asc_nak_idx, asc_nak, asc_nak_lord = get_nakshatra_details(asc_sidereal)
        lagna_state = get_planet_state("লগ্ন", asc_rasi_idx, False,
                                       p_sidereal_longitudes.get("ৰবি", 0), asc_sidereal, _pdf_lang)
        planets_data.append({"name": pnames.get("লগ্ন", "লগ্ন"), "name_asm": "লগ্ন", "name_en": "Lagna", "rasi": asc_rasi, "rasi_idx": asc_rasi_idx, "degree": asc_deg,
                             "nakshatra": asc_nak, "nak_idx": asc_nak_idx, "lord": asc_nak_lord,
                             "state": lagna_state})
        planet_signs["লগ্ন"] = asc_rasi_idx
        
        for p_name, p_lon in p_sidereal_longitudes.items():
            house_idx = (int(p_lon / 30) - asc_rasi_idx) % 12
            planet_houses[p_name] = house_idx
        
        dasa_hierarchy = get_full_dasa_hierarchy(p_sidereal_longitudes["চন্দ্ৰ"], ist_time)
        lang = _pdf_lang
        dasa_hierarchy = localize_dasha_hierarchy(dasa_hierarchy, lang=lang)
        panchanga = get_full_panchanga(ist_time, lat, lon, tz_offset, lang=lang)
        dosha_results_raw = get_complete_dosha_analysis(planet_houses, p_sidereal_longitudes, planet_signs=planet_signs, asc_rasi_idx=asc_rasi_idx)
        dosha_results = translate_dosha_result(dosha_results_raw, lang)
        yoga_results_raw = get_complete_yoga_analysis(planet_houses, planet_signs, asc_rasi_idx, planet_longitudes=p_sidereal_longitudes)
        yoga_results = translate_yoga_result(yoga_results_raw, lang)
        
        moon_nak_idx = get_nakshatra_details(p_sidereal_longitudes["চন্দ্ৰ"])[0] + 1
        moon_rasi_idx = get_rasi_and_degree(p_sidereal_longitudes["চন্দ্ৰ"])[0]
        navatara_data = get_navatara_data(moon_nak_idx)
        sannari_data = get_sannari_data(moon_nak_idx)
        
        ai_interpretation = ""  # AI বিশ্লেষণ পত্ৰিকা PDF-ত দিয়া নহয়
        
        vargas = {"D1": 1, "D2": 2, "D3": 3, "D4": 4, "D7": 7, "D9": 9,
                  "D10": 10, "D12": 12, "D16": 16, "D20": 20, "D24": 24,
                  "D27": 27, "D30": 30, "D40": 40, "D45": 45, "D60": 60}
        all_vargas = {}
        for v_code, v_num in vargas.items():
            all_vargas[v_code] = {}
            for p_key, p_lon in p_sidereal_longitudes.items():
                v_idx = calculate_varga(p_lon, v_num)
                if v_idx not in all_vargas[v_code]:
                    all_vargas[v_code][v_idx] = []
                all_vargas[v_code][v_idx].append(PLANET_SHORT.get(p_key, p_key[:2]))

        tripap_data = get_tripap_rista(moon_nak_idx, lang)
        tripap_ages = TRIPAP_AGES.get(moon_nak_idx, [])
        sannari_html = generate_sannari_html_table(moon_nak_idx, nakshatras[moon_nak_idx - 1], lang=lang)
        navatara_html = generate_navatara_html(moon_nak_idx, lang=lang)
        nakshatra_phala_html = apply_gender(get_nakshatra_phala_html_i18n(moon_nak_idx, lang), gender)
        your_characteristics_html = get_your_characteristics_html_i18n(moon_nak_idx, lang)
        lagna_phala_html = apply_gender(get_lagna_phala_html_i18n(asc_rasi_idx, lang), gender)
        your_nature_html = apply_gender(get_your_nature_html_i18n(asc_rasi_idx, lang), gender)
        rashi_phala_html = apply_gender(get_rashi_phala_html_i18n(moon_rasi_idx, lang), gender)
        lagna_lord = get_rashi_lord(asc_rasi_idx, lang)
        moon_rashi_lord = get_rashi_lord(moon_rasi_idx, lang)
        moon_rasi = get_rashi_name_i18n(moon_rasi_idx, lang)
        graha_bichar_html = get_graha_bichar_html_i18n(planet_houses, lang)

        all_dasha_predictions = get_all_maha_antar_predictions(
            dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx
        )
        for dp in all_dasha_predictions:
            dp["prediction"] = apply_gender(dp["prediction"], gender)
        all_dasha_predictions = filter_future_dasha_predictions(all_dasha_predictions)
        
        # Generate patrika text
        patrika_text = generate_patrika_text(
            public_name=name,
            secret_name=request.form.get('secret_name', ''),
            father_name=request.form.get('father_name', ''),
            mother_name=request.form.get('mother_name', ''),
            birth_district=patrika_birth_district if patrika_birth_district else place,
            residence_district=request.form.get('residence_district', ''),
            residence=request.form.get('residence', ''),
            gender=gender,
            dob=dob, tob=tob,
            asc_rasi=asc_rasi, asc_rasi_idx=asc_rasi_idx, asc_degree=(asc_sidereal % 30.0),
            moon_rasi=moon_rasi, moon_rasi_idx=moon_rasi_idx,
            nakshatra_name=get_nakshatra_name_i18n(moon_nak_idx - 1, lang),
            nakshatra_idx=moon_nak_idx - 1,
            nakshatra_pada=panchanga.get('nakshatra', {}).get('pada', 1),
            panchanga=panchanga,
            lang=lang,
        )
        
        astrologer_profile = get_astrologer_profile(session.get('user_id', 0))

        # Build antardasha phala HTML for patrika PDF (current → end) using importantantardasa.py
        antardasha_phala_html = build_important_antardasha_html(
            dasa_hierarchy, gender=gender, lang=lang
        )

        # NOTE: Pratyantar Dasha Phal NOT included in Patrika PDF

        # Dwadash Bhab Phala for PDF (only actual placements) (i18n)
        dwadash_html = get_dwadash_html_i18n(planet_houses=planet_houses, asc_rasi_idx=asc_rasi_idx, lang=lang)

        # Vimsottari Dasha Summary for PDF
        vimsottari_summary = build_vimsottari_summary(dasa_hierarchy, lang=lang)
        
        # Graha Maitri for PDF
        graha_maitri_html = build_graha_maitri_pdf_html(planet_houses, lang)

        # Kartari Yoga for PDF (Subh Kartari / Paap Kartari)
        kartari_html = generate_kartari_report(planet_houses, lang)

        # Ashtakavarga for PDF (BAV, SAV, Yogarekha, Yogabindu)
        asm_to_en_sign = {"ৰবি": "Sun", "চন্দ্ৰ": "Moon", "মংগল": "Mars", "বুধ": "Mercury",
                          "বৃহস্পতি": "Jupiter", "শুক্ৰ": "Venus", "শনি": "Saturn"}
        ashtak_planet_signs = {}
        for asm_key, en_key in asm_to_en_sign.items():
            if asm_key in planet_signs:
                ashtak_planet_signs[en_key] = planet_signs[asm_key] + 1
        ashtak_lagna_sign = planet_signs.get("লগ্ন", 0) + 1
        ashtak_data = get_complete_ashtakavarga(ashtak_planet_signs, ashtak_lagna_sign)
        ashtakavarga_html = generate_ashtakavarga_pdf_html(ashtak_data, lang)

        # Prastara Ashtakavarga (PAV) for PDF
        pav_data = GeneratePrastaraAshtakavarga(ashtak_planet_signs, ashtak_lagna_sign)
        prastara_ashtakavarga_html = generate_pav_html(pav_data, lang)

        # Ratna (Gemstones) for PDF
        ratna_html = build_ratna_html(asc_rasi_idx, lang)

        # Patrika PDF excludes pratyantar dasha section
        patrika_selected_sections = [
            'planets_table', 'kundli_chart', 'varga_charts', 'panchanga',
            'shani_sare_sati', 'dosha', 'yoga', 'sannari', 'navatara', 'tripap',
            'graha_maitri', 'kartari', 'ashtakavarga', 'prastara_ashtakavarga', 'nakshatra_phala', 'your_characteristics', 'your_nature', 'lagna_phala',
            'rashi_phala', 'graha_bichar', 'dwadash_bhab_phala',
            'dasha_summary', 'dasha_full', 'dasha_predictions', 'antardasha_phala',
            'ratna'
        ]
        
        chart_style = _normalize_pdf_chart_style(request.form.get("chart_style", "bengali"))
        pdf_bytes = generate_pdf_report(
            name, dob, tob, place, planets_data, panchanga,
            dosha_results, yoga_results, dasa_hierarchy, ai_interpretation,
            all_vargas, tripap_data, tripap_ages, asc_rasi,
            [], sannari_html, navatara_html,
            nakshatra_phala_html, lagna_phala_html, rashi_phala_html,
            graha_bichar_html=graha_bichar_html,
            antardasha_phala_html=antardasha_phala_html,
            dwadash_html=dwadash_html,
            vimsottari_summary=vimsottari_summary,
            selected_sections=patrika_selected_sections,
            lagna_lord=lagna_lord, moon_rashi_lord=moon_rashi_lord,
            moon_rasi=moon_rasi, gender=gender,
            astrologer_profile=astrologer_profile,
            patrika_text=patrika_text,
            graha_maitri_html=graha_maitri_html,
            kartari_html=kartari_html,
            ashtakavarga_html=ashtakavarga_html,
            prastara_ashtakavarga_html=prastara_ashtakavarga_html,
            ratna_html=ratna_html,
            your_nature_html=your_nature_html,
            your_characteristics_html=your_characteristics_html,
            lang=lang,
            lat=lat,
            lon=lon,
            tz_offset=tz_offset,
            chart_style=chart_style
        )
        
        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Dhruvatara_AI_Patrika_{name.replace(" ", "_")}.pdf'
        )
    except Exception as e:
        return f"<div style='padding:40px;font-family:Arial;text-align:center;'><h2 style='color:#c62828;'>পত্ৰিকা PDF নিৰ্মাণ ত্ৰুটি</h2><p>{str(e)}</p><a href='/'>আকৌ চেষ্টা কৰক</a></div>"

@app.route("/download-pratyantar-pdf", methods=["POST"])
def download_pratyantar_pdf():
    """Generate PDF with Pratyantar Dasha phala (3rd level dasha results)."""
    # Check feature access - only paid users can download pratyantar PDF
    if session.get('user_id'):
        if not check_feature_access(session['user_id'], 'pratyantar_dasha_pdf'):
            return "<div style='padding:40px;font-family:Arial;text-align:center;'><h2 style='color:#c62828;'>🔒 প্ৰৱেশ নিষেধ</h2><p>প্ৰত্যন্তৰ দশা ফল PDF ডাউনলোড কৰিবলৈ প্ৰ' ভাৰ্চনলৈ আপগ্ৰেড কৰক।</p><a href='/'>আকৌ চেষ্টা কৰক</a></div>"

    name = request.form.get("name", request.form.get("public_name", ""))
    dob = request.form.get("dob")
    tob = request.form.get("tob")
    place = request.form.get("place", "")
    gender = request.form.get("gender", "male")

    patrika_public_name = request.form.get("public_name", "").strip()
    if patrika_public_name:
        name = patrika_public_name

    patrika_birth_district = request.form.get("birth_district", "").strip()
    if patrika_birth_district:
        place = patrika_birth_district

    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

    try:
        lat = float(lat_str) if lat_str else None
        lon = float(lon_str) if lon_str else None
    except (ValueError, TypeError):
        lat, lon = None, None

    if lat is None or lon is None:
        if place:
            coords = get_coordinates(place)
            if coords:
                lat, lon = coords
            else:
                lat, lon = 26.1445, 91.7362
        else:
            lat, lon = 26.1445, 91.7362

    try:
        tz_offset = float(tz_str)
    except (ValueError, TypeError):
        tz_offset = 5.5

    try:
        ist_time = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                        (ist_time.hour + ist_time.minute / 60.0) - tz_offset)
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)

        planets_dict = {
            "ৰবি": swe.SUN, "চন্দ্ৰ": swe.MOON, "মংগল": swe.MARS,
            "বুধ": swe.MERCURY, "বৃহস্পতি": swe.JUPITER, "শুক্ৰ": swe.VENUS,
            "শনি": swe.SATURN, "ৰাহু": swe.MEAN_NODE
        }

        planets_data = []
        p_sidereal_longitudes = {}
        planet_signs = {}
        planet_houses = {}
        # [i18n fix] Get user's language and planet name map for PDF
        req_lang = request.form.get("lang", "").strip().lower()
        _pdf_lang = req_lang if req_lang in SUPPORTED_LANGUAGES else get_current_language()
        pnames = get_planet_names_i18n(_pdf_lang)

        for p_name, p_id in planets_dict.items():
            pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            p_sidereal_longitudes[p_name] = pos[0]
            is_bakri = check_bakri_by_degree_diff(ist_time, p_id)
            r_idx, rasi, deg = get_rasi_and_degree(pos[0])
            nak_idx, nak, lord = get_nakshatra_details(pos[0])
            # Use language-localized planet name to fix the mixing bug
            display_name = pnames.get(p_name, p_name)
            state = get_planet_state(p_name, r_idx, is_bakri,
                                     p_sidereal_longitudes.get("ৰবি", 0), pos[0], _pdf_lang)
            planets_data.append({"name": display_name, "name_asm": p_name, "name_en": get_eng_planet(p_name), "rasi": rasi, "rasi_idx": r_idx, "degree": deg,
                                 "nakshatra": nak, "nak_idx": nak_idx, "lord": lord,
                                 "state": state})
            planet_signs[p_name] = r_idx

        p_sidereal_longitudes["কেতু"] = (p_sidereal_longitudes["ৰাহু"] + 180) % 360
        r_idx_k, ketu_rasi, ketu_deg = get_rasi_and_degree(p_sidereal_longitudes["কেতু"])
        ketu_idx, ketu_nak, ketu_lord = get_nakshatra_details(p_sidereal_longitudes["কেতু"])
        ketu_state = get_planet_state("কেতু", r_idx_k, True,
                                      p_sidereal_longitudes.get("ৰবি", 0), p_sidereal_longitudes["কেতু"], _pdf_lang)
        planets_data.append({"name": pnames.get("কেতু", "কেতু"), "name_asm": "কেতু", "name_en": "Ketu", "rasi": ketu_rasi, "rasi_idx": r_idx_k, "degree": ketu_deg,
                             "nakshatra": ketu_nak, "nak_idx": ketu_idx, "lord": ketu_lord,
                             "state": ketu_state})
        planet_signs["কেতু"] = r_idx_k

        cusps, ascmc = swe.houses(jd, lat, lon, b'P')
        asc_sidereal = (ascmc[0] - ayanamsa) % 360
        p_sidereal_longitudes["লগ্ন"] = asc_sidereal
        asc_rasi_idx, asc_rasi, asc_deg = get_rasi_and_degree(asc_sidereal)
        asc_nak_idx, asc_nak, asc_nak_lord = get_nakshatra_details(asc_sidereal)
        lagna_state = get_planet_state("লগ্ন", asc_rasi_idx, False,
                                       p_sidereal_longitudes.get("ৰবি", 0), asc_sidereal, _pdf_lang)
        planets_data.append({"name": pnames.get("লগ্ন", "লগ্ন"), "name_asm": "লগ্ন", "name_en": "Lagna", "rasi": asc_rasi, "rasi_idx": asc_rasi_idx, "degree": asc_deg,
                             "nakshatra": asc_nak, "nak_idx": asc_nak_idx, "lord": asc_nak_lord,
                             "state": lagna_state})
        planet_signs["লগ্ন"] = asc_rasi_idx

        for p_name, p_lon in p_sidereal_longitudes.items():
            house_idx = (int(p_lon / 30) - asc_rasi_idx) % 12
            planet_houses[p_name] = house_idx

        dasa_hierarchy = get_full_dasa_hierarchy(p_sidereal_longitudes["চন্দ্ৰ"], ist_time)
        lang = _pdf_lang
        dasa_hierarchy = localize_dasha_hierarchy(dasa_hierarchy, lang=lang)
        panchanga = get_full_panchanga(ist_time, lat, lon, tz_offset, lang=lang)
        dosha_results_raw = get_complete_dosha_analysis(planet_houses, p_sidereal_longitudes, planet_signs=planet_signs, asc_rasi_idx=asc_rasi_idx)
        dosha_results = translate_dosha_result(dosha_results_raw, lang)
        yoga_results_raw = get_complete_yoga_analysis(planet_houses, planet_signs, asc_rasi_idx, planet_longitudes=p_sidereal_longitudes)
        yoga_results = translate_yoga_result(yoga_results_raw, lang)

        moon_nak_idx = get_nakshatra_details(p_sidereal_longitudes["চন্দ্ৰ"])[0] + 1
        moon_rasi_idx = get_rasi_and_degree(p_sidereal_longitudes["চন্দ্ৰ"])[0]
        navatara_data = get_navatara_data(moon_nak_idx)
        sannari_data = get_sannari_data(moon_nak_idx)

        ai_interpretation = ""  # AI বিশ্লেষণ প্ৰত্যান্তৰ দশাফল PDF-ত দিয়া নহয়

        vargas = {"D1": 1, "D2": 2, "D3": 3, "D4": 4, "D7": 7, "D9": 9,
                  "D10": 10, "D12": 12, "D16": 16, "D20": 20, "D24": 24,
                  "D27": 27, "D30": 30, "D40": 40, "D45": 45, "D60": 60}
        all_vargas = {}
        for v_code, v_num in vargas.items():
            all_vargas[v_code] = {}
            for p_key, p_lon in p_sidereal_longitudes.items():
                v_idx = calculate_varga(p_lon, v_num)
                if v_idx not in all_vargas[v_code]:
                    all_vargas[v_code][v_idx] = []
                all_vargas[v_code][v_idx].append(PLANET_SHORT.get(p_key, p_key[:2]))

        tripap_data = get_tripap_rista(moon_nak_idx, lang)
        tripap_ages = TRIPAP_AGES.get(moon_nak_idx, [])
        sannari_html = generate_sannari_html_table(moon_nak_idx, nakshatras[moon_nak_idx - 1], lang=lang)
        navatara_html = generate_navatara_html(moon_nak_idx, lang=lang)
        nakshatra_phala_html = apply_gender(get_nakshatra_phala_html_i18n(moon_nak_idx, lang), gender)
        your_characteristics_html = get_your_characteristics_html_i18n(moon_nak_idx, lang)
        lagna_phala_html = apply_gender(get_lagna_phala_html_i18n(asc_rasi_idx, lang), gender)
        your_nature_html = apply_gender(get_your_nature_html_i18n(asc_rasi_idx, lang), gender)
        rashi_phala_html = apply_gender(get_rashi_phala_html_i18n(moon_rasi_idx, lang), gender)
        lagna_lord = get_rashi_lord(asc_rasi_idx, lang)
        moon_rashi_lord = get_rashi_lord(moon_rasi_idx, lang)
        moon_rasi = get_rashi_name_i18n(moon_rasi_idx, lang)
        graha_bichar_html = get_graha_bichar_html_i18n(planet_houses, lang)

        all_dasha_predictions = get_all_maha_antar_predictions(
            dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx
        )
        for dp in all_dasha_predictions:
            dp["prediction"] = apply_gender(dp["prediction"], gender)
        all_dasha_predictions = filter_future_dasha_predictions(all_dasha_predictions)

        # Build antardasha phala HTML
        antardasha_phala_html = build_important_antardasha_html(
            dasa_hierarchy, gender=gender, lang=lang
        )

        # Build pratyantar dasha phala HTML (today onward, current antardasha only)
        # Check for edited phala from localStorage (sent as JSON string)
        edited_phala_map = {}
        edited_phala_str = request.form.get('edited_phala', '')
        if edited_phala_str:
            try:
                edited_phala_map = json.loads(edited_phala_str)
            except Exception:
                pass

        if edited_phala_map:
            pratyantar_dasha_html = build_pratyantar_dasha_html_editable(
                dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx,
                gender=gender, lang=lang, edited_phala_map=edited_phala_map
            )
        else:
            pratyantar_dasha_html = build_pratyantar_dasha_html(
                dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx, gender=gender, lang=lang
            )

        # Generate patrika text
        patrika_text = generate_patrika_text(
            public_name=name,
            secret_name=request.form.get('secret_name', ''),
            father_name=request.form.get('father_name', ''),
            mother_name=request.form.get('mother_name', ''),
            birth_district=patrika_birth_district if patrika_birth_district else place,
            residence_district=request.form.get('residence_district', ''),
            residence=request.form.get('residence', ''),
            gender=gender,
            dob=dob, tob=tob,
            asc_rasi=asc_rasi, asc_rasi_idx=asc_rasi_idx, asc_degree=(asc_sidereal % 30.0),
            moon_rasi=moon_rasi, moon_rasi_idx=moon_rasi_idx,
            nakshatra_name=get_nakshatra_name_i18n(moon_nak_idx - 1, lang),
            nakshatra_idx=moon_nak_idx - 1,
            nakshatra_pada=panchanga.get('nakshatra', {}).get('pada', 1),
            panchanga=panchanga,
            lang=lang,
        )

        astrologer_profile = get_astrologer_profile(session.get('user_id', 0))

        # Dwadash Bhab Phala (i18n)
        dwadash_html = get_dwadash_html_i18n(planet_houses=planet_houses, asc_rasi_idx=asc_rasi_idx, lang=lang)

        # Vimsottari Dasha Summary
        vimsottari_summary = build_vimsottari_summary(dasa_hierarchy, lang=lang)

        # Graha Maitri for PDF
        graha_maitri_html = build_graha_maitri_pdf_html(planet_houses, lang)

        # Kartari Yoga for PDF (Subh Kartari / Paap Kartari)
        kartari_html = generate_kartari_report(planet_houses, lang)

        # Ashtakavarga for PDF (BAV, SAV, Yogarekha, Yogabindu)
        asm_to_en_sign = {"ৰবি": "Sun", "চন্দ্ৰ": "Moon", "মংগল": "Mars", "বুধ": "Mercury",
                          "বৃহস্পতি": "Jupiter", "শুক্ৰ": "Venus", "শনি": "Saturn"}
        ashtak_planet_signs = {}
        for asm_key, en_key in asm_to_en_sign.items():
            if asm_key in planet_signs:
                ashtak_planet_signs[en_key] = planet_signs[asm_key] + 1
        ashtak_lagna_sign = planet_signs.get("লগ্ন", 0) + 1
        ashtak_data = get_complete_ashtakavarga(ashtak_planet_signs, ashtak_lagna_sign)
        ashtakavarga_html = generate_ashtakavarga_pdf_html(ashtak_data, lang)

        # Prastara Ashtakavarga (PAV) for PDF
        pav_data = GeneratePrastaraAshtakavarga(ashtak_planet_signs, ashtak_lagna_sign)
        prastara_ashtakavarga_html = generate_pav_html(pav_data, lang)

        # Ratna (Gemstones) for PDF
        ratna_html = build_ratna_html(asc_rasi_idx, lang)

        chart_style = _normalize_pdf_chart_style(request.form.get("chart_style", "bengali"))
        pdf_bytes = generate_pdf_report(
            name, dob, tob, place, planets_data, panchanga,
            dosha_results, yoga_results, dasa_hierarchy, ai_interpretation,
            all_vargas, tripap_data, tripap_ages, asc_rasi,
            [], sannari_html, navatara_html,
            nakshatra_phala_html, lagna_phala_html, rashi_phala_html,
            graha_bichar_html=graha_bichar_html,
            antardasha_phala_html=antardasha_phala_html,
            dwadash_html=dwadash_html,
            vimsottari_summary=vimsottari_summary,
            lagna_lord=lagna_lord, moon_rashi_lord=moon_rashi_lord,
            moon_rasi=moon_rasi, gender=gender,
            astrologer_profile=astrologer_profile,
            patrika_text=patrika_text,
            pratyantar_dasha_html=pratyantar_dasha_html,
            graha_maitri_html=graha_maitri_html,
            kartari_html=kartari_html,
            ashtakavarga_html=ashtakavarga_html,
            prastara_ashtakavarga_html=prastara_ashtakavarga_html,
            ratna_html=ratna_html,
            your_nature_html=your_nature_html,
            your_characteristics_html=your_characteristics_html,
            lang=lang,
            lat=lat,
            lon=lon,
            tz_offset=tz_offset,
            chart_style=chart_style
        )

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Dhruvatara_AI_Pratyantar_{name.replace(" ", "_")}.pdf'
        )
    except Exception as e:
        return f"<div style='padding:40px;font-family:Arial;text-align:center;'><h2 style='color:#c62828;'>প্ৰত্যন্তৰ দশা PDF নিৰ্মাণ ত্ৰুটি</h2><p>{str(e)}</p><a href='/'>আকৌ চেষ্টা কৰক</a></div>"

# ═══════════════════════════════════════════
#  PRATYANTAR DASHA EDITOR (Editable PDF)
# ═══════════════════════════════════════════

@app.route("/pratyantar-editor", methods=["GET", "POST"])
@login_required
def pratyantar_editor_page():
    """Pratyantar Dasha Phala Editor page — Pro users can edit & print, Free users view only.
    GET: renders the editor page. If kundli data is in session, passes it for auto-load.
    POST: receives kundli data from result.html, stores in session, redirects to GET."""
    lang = get_current_language()
    user_id = session.get('user_id', 0)
    user_sub_info = get_user_sub_info(user_id)
    is_pro = user_sub_info.get('is_pro', False)

    # Handle POST: store kundli data in session
    if request.method == 'POST':
        session['pratyantar_kundli'] = {
            'name': request.form.get('name', ''),
            'dob': request.form.get('dob', ''),
            'tob': request.form.get('tob', ''),
            'place': request.form.get('place', ''),
            'gender': request.form.get('gender', 'male'),
            'lat': request.form.get('lat', ''),
            'lon': request.form.get('lon', ''),
            'timezone': request.form.get('timezone', '5.5'),
        }
        return redirect(url_for('pratyantar_editor_page'))

    # GET: retrieve stored kundli data (if any)
    kundli_data = session.pop('pratyantar_kundli', None)

    # Get sidebar/footer images
    sidebar_images = get_images_by_placement('sidebar')
    footer_images = get_images_by_placement('footer')
    plans_images = get_images_by_placement('plans')
    general_images = get_images_by_placement('general')
    all_footer_images = sidebar_images + footer_images + plans_images + general_images

    return render_template("pratyantar_editor.html",
                           lang=lang,
                           is_pro=is_pro,
                           user_sub_info=user_sub_info,
                           user_features=get_user_features(user_id),
                           feature_defs=get_all_feature_definitions(),
                           all_footer_images=all_footer_images,
                           kundli_data=kundli_data)


@app.route("/api/pratyantar-editor-data", methods=["POST"])
@login_required
def api_pratyantar_editor_data():
    """API: Return pratyantar dasha phala data for the editor.
    Accepts kundli form data, calculates everything, returns structured JSON
    with planet names, dates, and phala text for each pratyantar period."""
    try:
        data = request.get_json(silent=True) or {}
        # Support both JSON and form data
        name = data.get("name", "")
        dob = data.get("dob", "")
        tob = data.get("tob", "")
        place = data.get("place", "")
        gender = data.get("gender", "male")
        lat = float(data.get("lat", 0) or 0)
        lon = float(data.get("lon", 0) or 0)
        tz_offset = float(data.get("timezone", 5.5) or 5.5)
        lang = data.get("lang", get_current_language())

        if not dob or not tob:
            return jsonify({"success": False, "error": "জন্ম তাৰিখ আৰু সময় প্ৰয়োজনীয়।"}), 400

        if lat == 0 and lon == 0 and place:
            coords = get_coordinates(place)
            if coords:
                lat, lon = coords
            else:
                lat, lon = 26.1445, 91.7362

        ist_time = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                        (ist_time.hour + ist_time.minute / 60.0) - tz_offset)
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)

        planets_dict = {
            "ৰবি": swe.SUN, "চন্দ্ৰ": swe.MOON, "মংগল": swe.MARS,
            "বুধ": swe.MERCURY, "বৃহস্পতি": swe.JUPITER, "শুক্ৰ": swe.VENUS,
            "শনি": swe.SATURN, "ৰাহু": swe.MEAN_NODE
        }

        p_sidereal_longitudes = {}
        for p_name, p_id in planets_dict.items():
            pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            p_sidereal_longitudes[p_name] = pos[0]

        p_sidereal_longitudes["কেতু"] = (p_sidereal_longitudes["ৰাহু"] + 180) % 360

        cusps, ascmc = swe.houses(jd, lat, lon, b'P')
        asc_sidereal = (ascmc[0] - ayanamsa) % 360
        p_sidereal_longitudes["লগ্ন"] = asc_sidereal
        asc_rasi_idx = int(asc_sidereal / 30) % 12

        # Build dasha hierarchy
        dasa_hierarchy = get_full_dasa_hierarchy(p_sidereal_longitudes["চন্দ্ৰ"], ist_time)
        dasa_hierarchy = localize_dasha_hierarchy(dasa_hierarchy, lang=lang)

        # Convert planet degrees for get_planet_details
        planet_degrees_en = convert_planet_degrees_to_en(p_sidereal_longitudes)

        # Build structured pratyantar data for the editor
        today = datetime.now()
        editor_data = []
        lbl_mahadasha = get_text('mahadasha', lang) or 'Mahadasha'
        lbl_antardasha = get_text('antardasha', lang) or 'Antardasha'
        lbl_pratyantar = get_text('pratyantar_dasha', lang) or 'Pratyantar Dasha'

        for md in dasa_hierarchy:
            maha_name = md.get('md_lord_display') or md.get('md_lord', '')
            for ad in md.get('sub_dasas', []):
                try:
                    ad_end = parse_dasha_date(ad.get('end', ''))
                except Exception:
                    ad_end = datetime(1900, 1, 1)
                if ad_end < today:
                    continue

                antar_lord = ad.get('ad_lord_display') or ad.get('ad_lord', '')
                ad_header = f"{maha_name} {lbl_mahadasha} → {antar_lord} {lbl_antardasha}"
                ad_dates = f"{ad.get('start', '')} — {ad.get('end', '')}"

                pd_entries = []
                for pd in ad.get('pratyantar', []):
                    try:
                        pd_end_dt = parse_dasha_date(pd.get('end', ''))
                    except Exception:
                        pd_end_dt = datetime(1900, 1, 1)
                    if pd_end_dt < today:
                        continue

                    pd_lord = pd.get('lord_display') or pd.get('lord', '')
                    pd_lord_en = pd.get('lord_en') or get_eng_planet(pd.get('lord', ''))
                    pd_start = pd.get('start', '')
                    pd_end = pd.get('end', '')

                    # Get phala text
                    pd_detail = get_planet_details(pd_lord_en, planet_degrees_en, asc_rasi_idx)
                    phala_text = ''
                    graha_asm = ''
                    rasi = ''
                    house = ''
                    if pd_detail:
                        graha_asm = pd_detail.get('name_asm', pd.get('lord', ''))
                        rasi = pd_detail.get('rasi', '')
                        house = pd_detail.get('house', '')
                        try:
                            phala_text = get_antardasha_phala_i18n(graha_asm, rasi, house, lang)
                        except Exception:
                            phala_text = ''
                    if phala_text:
                        phala_text = apply_gender(phala_text, gender)

                    pd_entries.append({
                        "lord": pd_lord,
                        "lord_en": pd_lord_en,
                        "start": pd_start,
                        "end": pd_end,
                        "graha_asm": graha_asm,
                        "rasi": rasi,
                        "house": str(house),
                        "phala_text": phala_text,
                        "phala_default": phala_text,  # original default for reset
                    })

                if pd_entries:
                    editor_data.append({
                        "header": ad_header,
                        "dates": ad_dates,
                        "pratyantar_list": pd_entries
                    })

        return jsonify({
            "success": True,
            "data": editor_data,
            "lang": lang,
            "name": name,
            "dob": dob,
            "tob": tob,
            "place": place,
            "gender": gender,
            "lat": lat,
            "lon": lon,
            "timezone": tz_offset,
            "asc_rasi_idx": asc_rasi_idx,
            "planet_degrees": p_sidereal_longitudes,
        })

    except Exception as e:
        logger.error(f"Pratyantar editor data error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/pratyantar-print", methods=["POST"])
@login_required
def api_pratyantar_print():
    """API: Generate FULL PDF (same as download-pratyantar-pdf) with edited pratyantar phala.
    Only Pro users can use this; Free users get blocked.
    Returns base64 PDF for browser download."""
    user_id = session.get('user_id', 0)
    if not check_feature_access(user_id, 'pratyantar_dasha_pdf'):
        return jsonify({"success": False, "error": "Pro version required for printing."}), 403

    try:
        data = request.get_json(silent=True) or {}
        name = data.get("name", "")
        dob = data.get("dob", "")
        tob = data.get("tob", "")
        place = data.get("place", "")
        gender = data.get("gender", "male")
        lat = float(data.get("lat", 0) or 0)
        lon = float(data.get("lon", 0) or 0)
        tz_offset = float(data.get("timezone", 5.5) or 5.5)
        lang = data.get("lang", get_current_language())
        edited_phala_map = data.get("edited_phala", {})  # { "lord_en|start": "new text", ... }

        if lat == 0 and lon == 0 and place:
            coords = get_coordinates(place)
            if coords:
                lat, lon = coords
            else:
                lat, lon = 26.1445, 91.7362

        ist_time = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                        (ist_time.hour + ist_time.minute / 60.0) - tz_offset)
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)

        planets_dict = {
            "ৰবি": swe.SUN, "চন্দ্ৰ": swe.MOON, "মংগল": swe.MARS,
            "বুধ": swe.MERCURY, "বৃহস্পতি": swe.JUPITER, "শুক্ৰ": swe.VENUS,
            "শনি": swe.SATURN, "ৰাহু": swe.MEAN_NODE
        }

        planets_data = []
        p_sidereal_longitudes = {}
        planet_signs = {}
        planet_houses = {}
        pnames = get_planet_names_i18n(lang)

        for p_name, p_id in planets_dict.items():
            pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            p_sidereal_longitudes[p_name] = pos[0]
            is_bakri = check_bakri_by_degree_diff(ist_time, p_id)
            r_idx, rasi, deg = get_rasi_and_degree(pos[0])
            nak_idx, nak, lord = get_nakshatra_details(pos[0])
            display_name = pnames.get(p_name, p_name)
            state = get_planet_state(p_name, r_idx, is_bakri,
                                     p_sidereal_longitudes.get("ৰবি", 0), pos[0], lang)
            planets_data.append({"name": display_name, "name_asm": p_name, "name_en": get_eng_planet(p_name),
                                 "rasi": rasi, "rasi_idx": r_idx, "degree": deg,
                                 "nakshatra": nak, "nak_idx": nak_idx, "lord": lord, "state": state})
            planet_signs[p_name] = r_idx

        p_sidereal_longitudes["কেতু"] = (p_sidereal_longitudes["ৰাহু"] + 180) % 360
        r_idx_k, ketu_rasi, ketu_deg = get_rasi_and_degree(p_sidereal_longitudes["কেতু"])
        ketu_idx, ketu_nak, ketu_lord = get_nakshatra_details(p_sidereal_longitudes["কেতু"])
        ketu_state = get_planet_state("কেতু", r_idx_k, True,
                                      p_sidereal_longitudes.get("ৰবি", 0), p_sidereal_longitudes["কেতু"], lang)
        planets_data.append({"name": pnames.get("কেতু", "কেতু"), "name_asm": "কেতু", "name_en": "Ketu",
                             "rasi": ketu_rasi, "rasi_idx": r_idx_k, "degree": ketu_deg,
                             "nakshatra": ketu_nak, "nak_idx": ketu_idx, "lord": ketu_lord, "state": ketu_state})
        planet_signs["কেতু"] = r_idx_k

        cusps, ascmc = swe.houses(jd, lat, lon, b'P')
        asc_sidereal = (ascmc[0] - ayanamsa) % 360
        p_sidereal_longitudes["লগ্ন"] = asc_sidereal
        asc_rasi_idx, asc_rasi, asc_deg = get_rasi_and_degree(asc_sidereal)
        asc_nak_idx, asc_nak, asc_nak_lord = get_nakshatra_details(asc_sidereal)
        lagna_state = get_planet_state("লগ্ন", asc_rasi_idx, False,
                                       p_sidereal_longitudes.get("ৰবি", 0), asc_sidereal, lang)
        planets_data.append({"name": pnames.get("লগ্ন", "লগ্ন"), "name_asm": "লগ্ন", "name_en": "Lagna",
                             "rasi": asc_rasi, "rasi_idx": asc_rasi_idx, "degree": asc_deg,
                             "nakshatra": asc_nak, "nak_idx": asc_nak_idx, "lord": asc_nak_lord, "state": lagna_state})
        planet_signs["লগ্ন"] = asc_rasi_idx

        for p_name, p_lon in p_sidereal_longitudes.items():
            house_idx = (int(p_lon / 30) - asc_rasi_idx) % 12
            planet_houses[p_name] = house_idx

        dasa_hierarchy = get_full_dasa_hierarchy(p_sidereal_longitudes["চন্দ্ৰ"], ist_time)
        dasa_hierarchy = localize_dasha_hierarchy(dasa_hierarchy, lang=lang)
        panchanga = get_full_panchanga(ist_time, lat, lon, tz_offset, lang=lang)
        dosha_results_raw = get_complete_dosha_analysis(planet_houses, p_sidereal_longitudes, planet_signs=planet_signs, asc_rasi_idx=asc_rasi_idx)
        dosha_results = translate_dosha_result(dosha_results_raw, lang)
        yoga_results_raw = get_complete_yoga_analysis(planet_houses, planet_signs, asc_rasi_idx, planet_longitudes=p_sidereal_longitudes)
        yoga_results = translate_yoga_result(yoga_results_raw, lang)

        moon_nak_idx = get_nakshatra_details(p_sidereal_longitudes["চন্দ্ৰ"])[0] + 1
        moon_rasi_idx = get_rasi_and_degree(p_sidereal_longitudes["চন্দ্ৰ"])[0]

        # ─── ALL SECTIONS (same as download-pratyantar-pdf) ───

        # Varga Charts (all 16)
        vargas = {"D1": 1, "D2": 2, "D3": 3, "D4": 4, "D7": 7, "D9": 9,
                  "D10": 10, "D12": 12, "D16": 16, "D20": 20, "D24": 24,
                  "D27": 27, "D30": 30, "D40": 40, "D45": 45, "D60": 60}
        all_vargas = {}
        for v_code, v_num in vargas.items():
            all_vargas[v_code] = {}
            for p_key, p_lon in p_sidereal_longitudes.items():
                v_idx = calculate_varga(p_lon, v_num)
                if v_idx not in all_vargas[v_code]:
                    all_vargas[v_code][v_idx] = []
                all_vargas[v_code][v_idx].append(PLANET_SHORT.get(p_key, p_key[:2]))

        # Tripap Rista
        tripap_data = get_tripap_rista(moon_nak_idx, lang)
        tripap_ages = TRIPAP_AGES.get(moon_nak_idx, [])

        # Sannari Chakra
        sannari_html = generate_sannari_html_table(moon_nak_idx, nakshatras[moon_nak_idx - 1], lang=lang)

        # Navatara Chakra
        navatara_html = generate_navatara_html(moon_nak_idx, lang=lang)

        # Nakshatra Phala
        nakshatra_phala_html = apply_gender(get_nakshatra_phala_html_i18n(moon_nak_idx, lang), gender)
        your_characteristics_html = get_your_characteristics_html_i18n(moon_nak_idx, lang)

        # Lagna Phala
        lagna_phala_html = apply_gender(get_lagna_phala_html_i18n(asc_rasi_idx, lang), gender)
        your_nature_html = apply_gender(get_your_nature_html_i18n(asc_rasi_idx, lang), gender)

        # Rashi Phala (Moon sign)
        rashi_phala_html = apply_gender(get_rashi_phala_html_i18n(moon_rasi_idx, lang), gender)

        lagna_lord = get_rashi_lord(asc_rasi_idx, lang)
        moon_rashi_lord = get_rashi_lord(moon_rasi_idx, lang)
        moon_rasi = get_rashi_name_i18n(moon_rasi_idx, lang)

        # Graha Bichar
        graha_bichar_html = get_graha_bichar_html_i18n(planet_houses, lang)

        # Dasha Predictions
        all_dasha_predictions = get_all_maha_antar_predictions(
            dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx
        )
        for dp in all_dasha_predictions:
            dp["prediction"] = apply_gender(dp["prediction"], gender)
        all_dasha_predictions = filter_future_dasha_predictions(all_dasha_predictions)

        # Antardasha Phala
        antardasha_phala_html = build_important_antardasha_html(
            dasa_hierarchy, gender=gender, lang=lang
        )

        # Pratyantar Dasha Phala — with edited text if provided
        if edited_phala_map:
            pratyantar_dasha_html = build_pratyantar_dasha_html_editable(
                dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx,
                gender=gender, lang=lang, edited_phala_map=edited_phala_map
            )
        else:
            pratyantar_dasha_html = build_pratyantar_dasha_html(
                dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx, gender=gender, lang=lang
            )

        # Dwadash Bhab Phala
        dwadash_html = get_dwadash_html_i18n(planet_houses=planet_houses, asc_rasi_idx=asc_rasi_idx, lang=lang)

        # Vimsottari Dasha Summary
        vimsottari_summary = build_vimsottari_summary(dasa_hierarchy, lang=lang)

        # Graha Maitri
        graha_maitri_html = build_graha_maitri_pdf_html(planet_houses, lang)

        # Kartari Yoga
        kartari_html = generate_kartari_report(planet_houses, lang)

        # Ratna (Gemstones)
        ratna_html = build_ratna_html(asc_rasi_idx, lang)

        # Patrika text
        patrika_text = generate_patrika_text(
            public_name=name,
            secret_name='',
            father_name='',
            mother_name='',
            birth_district=place,
            residence_district='',
            residence='',
            gender=gender,
            dob=dob, tob=tob,
            asc_rasi=asc_rasi, asc_rasi_idx=asc_rasi_idx, asc_degree=(asc_sidereal % 30.0),
            moon_rasi=moon_rasi, moon_rasi_idx=moon_rasi_idx,
            nakshatra_name=get_nakshatra_name_i18n(moon_nak_idx - 1, lang),
            nakshatra_idx=moon_nak_idx - 1,
            nakshatra_pada=panchanga.get('nakshatra', {}).get('pada', 1),
            panchanga=panchanga,
            lang=lang,
        )

        astrologer_profile = get_astrologer_profile(user_id)

        # ─── Generate FULL PDF (all sections, same as download-pratyantar-pdf) ───
        chart_style = _normalize_pdf_chart_style(data.get("chart_style", "bengali"))
        pdf_bytes = generate_pdf_report(
            name, dob, tob, place, planets_data, panchanga,
            dosha_results, yoga_results, dasa_hierarchy, "",
            all_vargas, tripap_data, tripap_ages, asc_rasi,
            [], sannari_html, navatara_html,
            nakshatra_phala_html, lagna_phala_html, rashi_phala_html,
            graha_bichar_html=graha_bichar_html,
            antardasha_phala_html=antardasha_phala_html,
            dwadash_html=dwadash_html,
            vimsottari_summary=vimsottari_summary,
            lagna_lord=lagna_lord, moon_rashi_lord=moon_rashi_lord,
            moon_rasi=moon_rasi, gender=gender,
            astrologer_profile=astrologer_profile,
            patrika_text=patrika_text,
            pratyantar_dasha_html=pratyantar_dasha_html,
            graha_maitri_html=graha_maitri_html,
            kartari_html=kartari_html,
            ratna_html=ratna_html,
            your_nature_html=your_nature_html,
            your_characteristics_html=your_characteristics_html,
            lang=lang,
            lat=lat,
            lon=lon,
            tz_offset=tz_offset,
            chart_style=chart_style
        )

        import base64
        pdf_b64 = base64.b64encode(pdf_bytes).decode('utf-8')
        return jsonify({
            "success": True,
            "pdf_base64": pdf_b64,
            "filename": f'Dhruvatara_AI_Pratyantar_{name.replace(" ", "_")}.pdf'
        })

    except Exception as e:
        logger.error(f"Pratyantar print error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({"success": False, "error": str(e)}), 500


def build_pratyantar_dasha_html_editable(dasa_hierarchy, planet_degrees, lagna_sign_index,
                                          gender='male', lang=None, edited_phala_map=None):
    """
    Build HTML for pratyantar dasha phala with support for edited phala text.
    Same as build_pratyantar_dasha_html but uses edited_phala_map to override phala text.
    edited_phala_map: dict with keys like "lord_en|start_date" → "new phala text"
    """
    from translations import get_text as _get_text
    if lang is None:
        try:
            lang = get_current_language()
        except Exception:
            lang = 'as'
    if edited_phala_map is None:
        edited_phala_map = {}

    lbl_mahadasha = _get_text('mahadasha', lang) or 'Mahadasha'
    lbl_antardasha = _get_text('antardasha', lang) or 'Antardasha'
    lbl_pratyantar = _get_text('pratyantar_dasha', lang) or 'Pratyantar Dasha'
    lbl_unavailable = _get_text('pratyantar_unavailable', lang) or ''
    lbl_no_pratyantar = _get_text('no_pratyantar', lang) or ''
    today = datetime.now()
    html = '<div style="font-size:0.85rem;line-height:1.8;">'

    planet_degrees_en = convert_planet_degrees_to_en(planet_degrees)

    for md in dasa_hierarchy:
        maha_name = md.get('md_lord_display') or md.get('md_lord', '')
        for ad in md.get('sub_dasas', []):
            try:
                ad_end = parse_dasha_date(ad.get('end', ''))
            except Exception:
                ad_end = datetime(1900, 1, 1)
            if ad_end < today:
                continue

            antar_lord = ad.get('ad_lord_display') or ad.get('ad_lord', '')
            html += f'<div style="margin-bottom:16px;padding:10px 14px;background:linear-gradient(135deg,#1a237e,#283593);color:white;border-radius:6px;">'
            html += f'<strong style="font-size:1rem;">{maha_name} {lbl_mahadasha} \u2192 {antar_lord} {lbl_antardasha}</strong> '
            html += f'<span style="font-size:0.8rem;opacity:0.85;">({ad.get("start","")} \u2014 {ad.get("end","")})</span>'
            html += '</div>'

            pd_list = ad.get('pratyantar', [])
            if not pd_list:
                if lbl_unavailable:
                    html += f'<div style="padding:8px;color:#888;">{lbl_unavailable}</div>'
                continue

            has_any_pd = False
            for pd in pd_list:
                pd_lord = pd.get('lord_display') or pd.get('lord', '')
                pd_start = pd.get('start', '')
                pd_end = pd.get('end', '')
                pd_lord_en = pd.get('lord_en') or get_eng_planet(pd.get('lord', ''))

                try:
                    pd_end_dt = parse_dasha_date(pd_end)
                except Exception:
                    pd_end_dt = datetime(1900, 1, 1)
                if pd_end_dt < today:
                    continue

                has_any_pd = True

                # Check for edited phala text
                edit_key = f"{pd_lord_en}|{pd_start}"
                phala_text = edited_phala_map.get(edit_key, '')

                if not phala_text:
                    # Fall back to default phala lookup
                    pd_detail = get_planet_details(pd_lord_en, planet_degrees_en, lagna_sign_index)
                    if pd_detail:
                        graha_asm = pd_detail.get('name_asm', pd.get('lord', ''))
                        rasi = pd_detail.get('rasi', '')
                        house = pd_detail.get('house', '')
                        try:
                            phala_text = get_antardasha_phala_i18n(graha_asm, rasi, house, lang)
                        except Exception:
                            phala_text = ''

                if phala_text:
                    phala_text = apply_gender(phala_text, gender)

                html += f'<div style="margin-bottom:10px;padding:8px 12px;background:#f3e5f5;border-left:3px solid #6A1B9A;border-radius:4px;">'
                html += f'<strong style="color:#6A1B9A;">\u2514 {pd_lord} {lbl_pratyantar}</strong> '
                html += f'<span style="font-size:0.8rem;color:#888;">({pd_start} \u2014 {pd_end})</span>'
                if phala_text:
                    html += f'<div style="margin-top:6px;color:#333;">{phala_text}</div>'
                html += '</div>'

            if not has_any_pd:
                if lbl_no_pratyantar:
                    html += f'<div style="padding:8px;color:#888;">{lbl_no_pratyantar}</div>'

    html += '</div>'
    return html


@app.route("/custom-pdf", methods=["POST"])
def custom_pdf():
    """Generate custom PDF with user-selected sections."""
    name = request.form.get("name")
    dob = request.form.get("dob")
    tob = request.form.get("tob")
    place = request.form.get("place", "")
    gender = request.form.get("gender", "male")
    selected_sections = request.form.getlist("sections")
    dasha_limit_str = request.form.get("dasha_limit", "0")

    # If patrika public_name is provided, use it; otherwise fall back to name
    patrika_public_name = request.form.get("public_name", "").strip()
    if patrika_public_name:
        name = patrika_public_name

    # If patrika birth_district is provided, use it; otherwise fall back to place
    patrika_birth_district = request.form.get("birth_district", "").strip()
    if patrika_birth_district:
        place = patrika_birth_district

    # Parse dasha_limit: "0"=all, "9"=first 9, "s9"=skip first 9
    dasha_limit = 0
    dasha_skip = 0
    try:
        if dasha_limit_str.startswith('s'):
            dasha_skip = int(dasha_limit_str[1:])
        else:
            dasha_limit = int(dasha_limit_str)
    except (ValueError, TypeError):
        dasha_limit = 0
        dasha_skip = 0

    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

    try:
        lat = float(lat_str) if lat_str else None
        lon = float(lon_str) if lon_str else None
    except (ValueError, TypeError):
        lat, lon = None, None

    if lat is None or lon is None:
        if place:
            coords = get_coordinates(place)
            if coords:
                lat, lon = coords
            else:
                lat, lon = 26.1445, 91.7362
        else:
            lat, lon = 26.1445, 91.7362

    try:
        tz_offset = float(tz_str)
    except (ValueError, TypeError):
        tz_offset = 5.5

    try:
        ist_time = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                        (ist_time.hour + ist_time.minute / 60.0) - tz_offset)

        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)

        planets_dict = {
            "ৰবি": swe.SUN, "চন্দ্ৰ": swe.MOON, "মংগল": swe.MARS,
            "বুধ": swe.MERCURY, "বৃহস্পতি": swe.JUPITER, "শুক্ৰ": swe.VENUS,
            "শনি": swe.SATURN, "ৰাহু": swe.MEAN_NODE
        }

        planets_data = []
        p_sidereal_longitudes = {}
        planet_signs = {}
        planet_houses = {}
        # [i18n fix] Get user's language and planet name map for PDF
        req_lang = request.form.get("lang", "").strip().lower()
        _pdf_lang = req_lang if req_lang in SUPPORTED_LANGUAGES else get_current_language()
        pnames = get_planet_names_i18n(_pdf_lang)

        for p_name, p_id in planets_dict.items():
            pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            p_sidereal_longitudes[p_name] = pos[0]
            is_bakri = check_bakri_by_degree_diff(ist_time, p_id)
            r_idx, rasi, deg = get_rasi_and_degree(pos[0], lang=_pdf_lang)
            nak_idx, nak, lord = get_nakshatra_details(pos[0], lang=_pdf_lang)
            state = get_planet_state(p_name, r_idx, is_bakri,
                                     p_sidereal_longitudes.get("ৰবি", 0), pos[0], _pdf_lang)
            # Use language-localized planet name to fix the mixing bug
            display_name = pnames.get(p_name, p_name)
            planets_data.append({"name": display_name, "name_asm": p_name, "name_en": get_eng_planet(p_name), "rasi": rasi, "rasi_idx": r_idx, "degree": deg,
                                 "nakshatra": nak, "nak_idx": nak_idx, "lord": lord, "state": state})
            planet_signs[p_name] = r_idx

        p_sidereal_longitudes["কেতু"] = (p_sidereal_longitudes["ৰাহু"] + 180) % 360
        r_idx_k, ketu_rasi, ketu_deg = get_rasi_and_degree(p_sidereal_longitudes["কেতু"], lang=_pdf_lang)
        ketu_idx, ketu_nak, ketu_lord = get_nakshatra_details(p_sidereal_longitudes["কেতু"], lang=_pdf_lang)
        ketu_state = get_planet_state("কেতু", r_idx_k, True,
                                      p_sidereal_longitudes.get("ৰবি", 0), p_sidereal_longitudes["কেতু"], _pdf_lang)
        planets_data.append({"name": pnames.get("কেতু", "কেতু"), "name_asm": "কেতু", "name_en": "Ketu", "rasi": ketu_rasi, "rasi_idx": r_idx_k, "degree": ketu_deg,
                             "nakshatra": ketu_nak, "nak_idx": ketu_idx, "lord": ketu_lord, "state": ketu_state})
        planet_signs["কেতু"] = r_idx_k

        cusps, ascmc = swe.houses(jd, lat, lon, b'P')
        asc_sidereal = (ascmc[0] - ayanamsa) % 360
        p_sidereal_longitudes["লগ্ন"] = asc_sidereal
        asc_rasi_idx, asc_rasi, asc_deg = get_rasi_and_degree(asc_sidereal, lang=_pdf_lang)
        asc_rasi = get_rashi_name_i18n(asc_rasi_idx, _pdf_lang)
        asc_nak_idx, asc_nak, asc_nak_lord = get_nakshatra_details(asc_sidereal, lang=_pdf_lang)
        lagna_state = get_planet_state("লগ্ন", asc_rasi_idx, False,
                                       p_sidereal_longitudes.get("ৰবি", 0), asc_sidereal, _pdf_lang)
        planets_data.append({"name": pnames.get("লগ্ন", "লগ্ন"), "name_asm": "লগ্ন", "name_en": "Lagna", "rasi": asc_rasi, "rasi_idx": asc_rasi_idx, "degree": asc_deg,
                             "nakshatra": asc_nak, "nak_idx": asc_nak_idx, "lord": asc_nak_lord, "state": lagna_state})
        planet_signs["লগ্ন"] = asc_rasi_idx

        for p_name, p_lon in p_sidereal_longitudes.items():
            house_idx = (int(p_lon / 30) - asc_rasi_idx) % 12
            planet_houses[p_name] = house_idx

        dasa_hierarchy = get_full_dasa_hierarchy(p_sidereal_longitudes["চন্দ্ৰ"], ist_time)
        lang = _pdf_lang
        dasa_hierarchy = localize_dasha_hierarchy(dasa_hierarchy, lang=lang)
        panchanga = get_full_panchanga(ist_time, lat, lon, tz_offset, lang=lang)
        dosha_results_raw = get_complete_dosha_analysis(planet_houses, p_sidereal_longitudes, planet_signs=planet_signs, asc_rasi_idx=asc_rasi_idx)
        dosha_results = translate_dosha_result(dosha_results_raw, lang)
        yoga_results_raw = get_complete_yoga_analysis(planet_houses, planet_signs, asc_rasi_idx, planet_longitudes=p_sidereal_longitudes)
        yoga_results = translate_yoga_result(yoga_results_raw, lang)

        # Calculate moon indices BEFORE AI interpretation
        moon_nak_idx = get_nakshatra_details(p_sidereal_longitudes["চন্দ্ৰ"])[0] + 1
        moon_rasi_idx = get_rasi_and_degree(p_sidereal_longitudes["চন্দ্ৰ"])[0]

        # Navatara & Sannari data for AI
        navatara_data = get_navatara_data(moon_nak_idx)
        sannari_data = get_sannari_data(moon_nak_idx)

        ai_interpretation = (generate_ai_interpretation_i18n if lang != 'as' else generate_ai_interpretation)(
            name, planets_data, asc_rasi, dosha_results, yoga_results, dasa_hierarchy,
            asc_rasi_idx=asc_rasi_idx,
            planet_signs=planet_signs,
            moon_nak_name=get_nakshatra_name_i18n(moon_nak_idx - 1, lang),
            moon_rasi=get_rashi_name_i18n(moon_rasi_idx, lang),
            tripap_ages=TRIPAP_AGES.get(moon_nak_idx, []),
            navatara_data=navatara_data,
            sannari_data=sannari_data,
            lang=lang
        )

        # Varga Charts
        vargas = {
            "D1": 1, "D2": 2, "D3": 3, "D4": 4, "D7": 7, "D9": 9,
            "D10": 10, "D12": 12, "D16": 16, "D20": 20, "D24": 24,
            "D27": 27, "D30": 30, "D40": 40, "D45": 45, "D60": 60
        }
        all_vargas = {}
        for v_code, v_num in vargas.items():
            all_vargas[v_code] = {}
            for p_key, p_lon in p_sidereal_longitudes.items():
                v_idx = calculate_varga(p_lon, v_num)
                if v_idx not in all_vargas[v_code]:
                    all_vargas[v_code][v_idx] = []
                all_vargas[v_code][v_idx].append(PLANET_SHORT.get(p_key, p_key[:2]))

        tripap_data = get_tripap_rista(moon_nak_idx, lang)
        tripap_ages = TRIPAP_AGES.get(moon_nak_idx, [])

        sannari_html = generate_sannari_html_table(moon_nak_idx, nakshatras[moon_nak_idx - 1], lang=lang)

        navatara_html = generate_navatara_html(moon_nak_idx, lang=lang)

        nakshatra_phala_html = apply_gender(get_nakshatra_phala_html_i18n(moon_nak_idx, lang), gender)
        your_characteristics_html = get_your_characteristics_html_i18n(moon_nak_idx, lang)
        lagna_phala_html = apply_gender(get_lagna_phala_html_i18n(asc_rasi_idx, lang), gender)
        your_nature_html = apply_gender(get_your_nature_html_i18n(asc_rasi_idx, lang), gender)

        rashi_phala_html = apply_gender(get_rashi_phala_html_i18n(moon_rasi_idx, lang), gender)

        # Lagna Lord and Moon Rashi Lord for PDF (i18n - use user's language)
        lagna_lord = get_rashi_lord(asc_rasi_idx, lang)
        moon_rashi_lord = get_rashi_lord(moon_rasi_idx, lang)
        moon_rasi = get_rashi_name_i18n(moon_rasi_idx, lang)

        # Graha Bichar for PDF (i18n)
        graha_bichar_html = get_graha_bichar_html_i18n(planet_houses, lang)

        # Custom PDF Mahadasha-Antardasha predictions: strictly from important_antardasha_{lang}.json ONLY
        antardasha_mode = (request.form.get("antardasha_mode") or "all_future").strip()
        antardasha_maha = (request.form.get("antardasha_maha") or "").strip()
        all_dasha_predictions = []
        if 'dasha_predictions' in selected_sections:
            all_dasha_predictions = build_important_dasha_predictions_list(
                dasa_hierarchy,
                gender=gender,
                lang=lang,
                mode=antardasha_mode,
                selected_maha=antardasha_maha or None,
                dasha_limit=dasha_limit,
                dasha_skip=dasha_skip,
            )

        ai_interpretation = apply_gender(ai_interpretation, gender)

        # Generate patrika text for custom PDF
        patrika_text = generate_patrika_text(
            public_name=name,
            secret_name=request.form.get('secret_name', ''),
            father_name=request.form.get('father_name', ''),
            mother_name=request.form.get('mother_name', ''),
            birth_district=patrika_birth_district if patrika_birth_district else place,
            residence_district=request.form.get('residence_district', ''),
            residence=request.form.get('residence', ''),
            gender=gender,
            dob=dob, tob=tob,
            asc_rasi=asc_rasi, asc_rasi_idx=asc_rasi_idx, asc_degree=(asc_sidereal % 30.0),
            moon_rasi=moon_rasi, moon_rasi_idx=moon_rasi_idx,
            nakshatra_name=get_nakshatra_name_i18n(moon_nak_idx - 1, lang),
            nakshatra_idx=moon_nak_idx - 1,
            nakshatra_pada=panchanga.get('nakshatra', {}).get('pada', 1),
            panchanga=panchanga,
            lang=lang,
        )

        # Get astrologer profile for PDF footer (user's profile, fallback to admin)
        astrologer_profile = get_astrologer_profile(session.get('user_id', 0))

        # Backwards-compat: if a legacy request sends 'antardasha_phala' without 'dasha_predictions',
        # serve ONLY important_antardasha_{lang}.json (never old small_antardasaphal / dasha_engine text).
        antardasha_phala_html = ""
        if 'antardasha_phala' in selected_sections and 'dasha_predictions' not in selected_sections:
            antardasha_phala_html = build_important_antardasha_html(
                dasa_hierarchy, gender=gender, lang=lang
            )

        # Build pratyantar dasha phala HTML for custom PDF (only if selected)
        pratyantar_dasha_html = ""
        if 'pratyantar_dasha' in selected_sections:
            pratyantar_dasha_html = build_pratyantar_dasha_html(
                dasa_hierarchy, p_sidereal_longitudes, asc_rasi_idx, gender=gender, lang=lang
            )

        # Dwadash Bhab Phala for PDF (only if selected, only actual placements) (i18n)
        dwadash_html = ""
        if 'dwadash_bhab_phala' in selected_sections:
            dwadash_html = get_dwadash_html_i18n(planet_houses=planet_houses, asc_rasi_idx=asc_rasi_idx, lang=lang)

        # AI Life Report (Custom PDF only, placed right after Dwadash Bhab Phala)
        ai_life_report_html = ""
        if 'ai_life_report' in selected_sections:
            uid = session.get('user_id')
            if uid and not check_feature_access(uid, "pdf_report"):
                return jsonify({
                    "success": False,
                    "upgrade_needed": True,
                    "message": "AI Life Report PDF ডাউনলোড কৰিবলৈ প্ৰ' (Pro/Basic/Premium) ভাৰ্চনলৈ আপগ্ৰেড কৰক।",
                }), 403
            raw_dasa_hierarchy = get_full_dasa_hierarchy(p_sidereal_longitudes["চন্দ্ৰ"], ist_time)
            expert_report = generate_expert_report(
                name=name,
                gender=gender,
                dob=dob,
                tob=tob,
                place=place,
                lat=lat,
                lon=lon,
                timezone=tz_offset,
                language=normalize_lang(lang),
                maha_lord=None,
                antar_lord=None,
                dasa_hierarchy=raw_dasa_hierarchy,
                astro_credit=_format_astrologer_credit(uid or 0),
            )
            ai_life_report_html = build_expert_section_html(expert_report)

        # Vimsottari Dasha Summary for PDF
        vimsottari_summary = ""
        if 'dasha_summary' in selected_sections:
            vimsottari_summary = build_vimsottari_summary(dasa_hierarchy, lang=lang)

        # Graha Maitri for PDF (only if selected)
        graha_maitri_html = ""
        if 'graha_maitri' in selected_sections:
            graha_maitri_html = build_graha_maitri_pdf_html(planet_houses, lang)

        # Kartari Yoga for PDF (only if selected)
        kartari_html = ""
        if 'kartari' in selected_sections:
            kartari_html = generate_kartari_report(planet_houses, lang)

        # Ashtakavarga for PDF (only if selected)
        ashtakavarga_html = ""
        prastara_ashtakavarga_html = ""
        if 'ashtakavarga' in selected_sections or 'prastara_ashtakavarga' in selected_sections:
            asm_to_en_sign = {"ৰবি": "Sun", "চন্দ্ৰ": "Moon", "মংগল": "Mars", "বুধ": "Mercury",
                              "বৃহস্পতি": "Jupiter", "শুক্ৰ": "Venus", "শনি": "Saturn"}
            ashtak_planet_signs = {}
            for asm_key, en_key in asm_to_en_sign.items():
                if asm_key in planet_signs:
                    ashtak_planet_signs[en_key] = planet_signs[asm_key] + 1
            ashtak_lagna_sign = planet_signs.get("লগ্ন", 0) + 1
            ashtak_data = get_complete_ashtakavarga(ashtak_planet_signs, ashtak_lagna_sign)
            if 'ashtakavarga' in selected_sections:
                ashtakavarga_html = generate_ashtakavarga_pdf_html(ashtak_data, lang)
            if 'prastara_ashtakavarga' in selected_sections:
                pav_data = GeneratePrastaraAshtakavarga(ashtak_planet_signs, ashtak_lagna_sign)
                prastara_ashtakavarga_html = generate_pav_html(pav_data, lang)

        # Ratna (Gemstones) for PDF (only if selected)
        ratna_html = ""
        if 'ratna' in selected_sections:
            ratna_html = build_ratna_html(asc_rasi_idx, lang)

        chart_style = _normalize_pdf_chart_style(request.form.get("chart_style", "bengali"))
        pdf_bytes = generate_pdf_report(
            name, dob, tob, place, planets_data, panchanga,
            dosha_results, yoga_results, dasa_hierarchy, ai_interpretation,
            all_vargas, tripap_data, tripap_ages, asc_rasi,
            all_dasha_predictions, sannari_html, navatara_html,
            nakshatra_phala_html, lagna_phala_html, rashi_phala_html,
            graha_bichar_html=graha_bichar_html,
            antardasha_phala_html=antardasha_phala_html,
            dwadash_html=dwadash_html,
            vimsottari_summary=vimsottari_summary,
            selected_sections=selected_sections,
            lagna_lord=lagna_lord, moon_rashi_lord=moon_rashi_lord,
            moon_rasi=moon_rasi, gender=gender,
            astrologer_profile=astrologer_profile,
            patrika_text=patrika_text,
            pratyantar_dasha_html=pratyantar_dasha_html,
            graha_maitri_html=graha_maitri_html,
            kartari_html=kartari_html,
            ashtakavarga_html=ashtakavarga_html,
            prastara_ashtakavarga_html=prastara_ashtakavarga_html,
            ratna_html=ratna_html,
            your_nature_html=your_nature_html,
            your_characteristics_html=your_characteristics_html,
            lang=lang,
            lat=lat,
            lon=lon,
            tz_offset=tz_offset,
            chart_style=chart_style,
            ai_life_report_html=ai_life_report_html
        )

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Dhruvatara_AI_Custom_{name.replace(" ", "_")}.pdf'
        )

    except Exception as e:
        return f"<div style='padding:40px;font-family:Arial;text-align:center;'><h2 style='color:#c62828;'>PDF নিৰ্মাণ ত্ৰুটি</h2><p>{str(e)}</p><a href='/'>আকৌ চেষ্টা কৰক</a></div>"

@app.route("/api/panchanga", methods=["GET"])
def api_panchanga():
    """API endpoint for Panchanga data."""
    lat = float(request.args.get("lat", 26.1445))
    lon = float(request.args.get("lon", 91.7362))
    lang = request.args.get("lang", get_current_language())
    now = datetime.now()
    # timezone offset (hours) - optional query param 'tz', default 5.5
    try:
        tz_offset = float(request.args.get("tz", request.args.get("timezone", 5.5)))
    except (ValueError, TypeError):
        tz_offset = 5.5
    panchanga = get_full_panchanga(now, lat, lon, tz_offset, lang=lang)
    return jsonify(panchanga)


@app.route("/api/panchanga-full", methods=["GET"])
def api_panchanga_full():
    """API endpoint for full Panchanga with time ranges and planetary positions."""
    try:
        lat = float(request.args.get("lat", 26.1445))
        lon = float(request.args.get("lon", 91.7362))
    except (ValueError, TypeError):
        lat, lon = 26.1445, 91.7362
    lang = request.args.get("lang", get_current_language())
    now = datetime.now()
    try:
        tz_offset = float(request.args.get("tz", request.args.get("timezone", 5.5)))
    except (ValueError, TypeError):
        tz_offset = 5.5
    panchanga = get_panchanga_with_times(now, lat, lon, tz_offset, lang=lang)
    return jsonify(panchanga)


@app.route("/api/panchanga-widget", methods=["GET"])
def api_panchanga_widget():
    """Return HTML widget for Today's Panchanga. Supports optional date param."""
    try:
        lat = float(request.args.get("lat", 26.1445))
        lon = float(request.args.get("lon", 91.7362))
    except (ValueError, TypeError):
        lat, lon = 26.1445, 91.7362
    lang = request.args.get("lang", get_current_language())
    try:
        tz_offset = float(request.args.get("tz", request.args.get("timezone", 5.5)))
    except (ValueError, TypeError):
        tz_offset = 5.5

    # Support custom date via ?date=YYYY-MM-DD
    date_str = request.args.get("date", "").strip()
    if date_str:
        try:
            now = datetime.strptime(date_str, "%Y-%m-%d")
            # Set time to noon for panchanga calculation
            now = now.replace(hour=12, minute=0, second=0)
        except ValueError:
            now = datetime.now()
    else:
        now = datetime.now()

    panchanga = get_panchanga_with_times(now, lat, lon, tz_offset, lang=lang)
    return render_template("panchanga_widget.html", panchanga=panchanga, lat=lat, lon=lon, tz=tz_offset, lang=lang)


@app.route("/api/locations", methods=["GET"])
def api_locations():
    """Return all deduplicated, timezone-aware locations for widgets and selectors."""
    try:
        places = get_locations()
        if places:
            return jsonify(places)
        # Fallback if locations table has not been populated yet
        from setup_db import _load_clean_locations
        rows = _load_clean_locations(os.path.dirname(__file__))
        return jsonify([
            {
                "name": r[0], "lat": r[1], "lon": r[2],
                "state": r[3], "country": r[4],
                "ianaTimezone": r[5], "timezone": r[6], "utcOffset": r[6]
            }
            for r in rows
        ])
    except Exception:
        return jsonify([])


@app.route("/api/dasha-prediction", methods=["POST"])
def api_dasha_prediction():
    """API endpoint for dynamic dasha predictions."""
    data = request.get_json()
    maha_eng = data.get("maha", "")
    antar_eng = data.get("antar", "")
    prat_eng = data.get("prat", "")

    # Recalculate planet positions from stored session or request data
    dob = data.get("dob", "")
    tob = data.get("tob", "")
    place = data.get("place", "")

    if not dob or not tob or not place:
        return jsonify({"error": "Missing birth data"}), 400

    lat, lon = get_coordinates(place)
    ist_time = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
    jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                    (ist_time.hour + ist_time.minute / 60.0) - 5.5)
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    ayanamsa = swe.get_ayanamsa(jd)

    planets_dict = {
        "ৰবি": swe.SUN, "চন্দ্ৰ": swe.MOON, "মংগল": swe.MARS,
        "বুধ": swe.MERCURY, "বৃহস্পতি": swe.JUPITER, "শুক্ৰ": swe.VENUS,
        "শনি": swe.SATURN, "ৰাহু": swe.MEAN_NODE
    }

    p_sidereal_longitudes = {}
    for p_name, p_id in planets_dict.items():
        pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
        p_sidereal_longitudes[p_name] = pos[0]

    p_sidereal_longitudes["কেতু"] = (p_sidereal_longitudes["ৰাহু"] + 180) % 360

    cusps, ascmc = swe.houses(jd, lat, lon, b'P')
    asc_sidereal = (ascmc[0] - ayanamsa) % 360
    asc_rasi_idx = int(asc_sidereal / 30) % 12

    # Convert planet keys to English for dasha engine
    planet_degrees_en = {}
    asm_to_en = {"ৰবি": "Sun", "চন্দ্ৰ": "Moon", "মংগল": "Mars", "বুধ": "Mercury",
                 "বৃহস্পতি": "Jupiter", "শুক্ৰ": "Venus", "শনি": "Saturn",
                 "ৰাহু": "Rahu", "কেতু": "Ketu"}
    for k, v in p_sidereal_longitudes.items():
        planet_degrees_en[asm_to_en.get(k, k)] = v

    prediction = get_full_dasha_prediction(
        maha_eng, antar_eng, prat_eng,
        planet_degrees_en, asc_rasi_idx
    )

    return jsonify({"prediction": prediction})

# ═══════════════════════════════════════════
#  অন্তৰদশা ফল API (small_antardasaphal.py)
# ═══════════════════════════════════════════

@app.route("/api/antardasha-phala", methods=["POST"])
def api_antardasha_phala():
    """API endpoint for antardasha phala from small JSON data."""
    data = request.get_json()
    graha_name = data.get("graha", "")
    rashi_name = data.get("rashi", "")
    house_num = data.get("house", 0)

    if not graha_name or not rashi_name or not house_num:
        return jsonify({"error": "Missing graha/rashi/house"}), 400

    lang = request.args.get("lang", get_current_language())
    # graha_name is English (e.g. "Sun") from JS - convert to Assamese for the lookup
    from dasha_engine import get_asm_planet
    graha_name_asm = get_asm_planet(graha_name)
    # rashi_name from JS is in user's language (Assamese/Hindi/Bengali/English)
    # Convert to Assamese for the i18n function to use for key lookup
    import unicodedata
    from prediction_i18n import _ASM_RASHI_TO_INDEX
    rashi_idx = -1
    # Normalize input to NFC for consistent matching
    rashi_name_n = unicodedata.normalize('NFC', rashi_name)
    # Try to find rashi index (rashi names in user's lang might match ASM index mapping)
    rashi_names_asm = ["মেষ", "বৃষ", "মিথুন", "কৰ্কট", "সিংহ", "কন্যা", "তুলা", "বৃশ্চিক", "ধনু", "মকৰ", "কুম্ভ", "মীন"]
    rashi_names_asm_n = [unicodedata.normalize('NFC', r) for r in rashi_names_asm]
    if rashi_name_n in rashi_names_asm_n:
        rashi_idx = rashi_names_asm_n.index(rashi_name_n)
    elif rashi_name_n in _ASM_RASHI_TO_INDEX:
        rashi_idx = _ASM_RASHI_TO_INDEX[rashi_name_n]
    
    # If rashi is in user's language (not Assamese), we need to convert it
    # The i18n function will convert it to target language, but we need ASM input
    if rashi_idx < 0:
        # Try English rashi names
        rashi_names_en = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
        if rashi_name_n in rashi_names_en:
            rashi_idx = rashi_names_en.index(rashi_name_n)
    
    if rashi_idx >= 0:
        rashi_name_asm = rashi_names_asm[rashi_idx]
    else:
        rashi_name_asm = rashi_name  # fallback
    
    phala_text = get_antardasha_phala_i18n(graha_name_asm, rashi_name_asm, int(house_num), lang)
    return jsonify({"phala": phala_text})

# ═══════════════════════════════════════════
#  অন্তৰদশা ফল API (importantantardasa.py - new detailed JSON)
# ═══════════════════════════════════════════

@app.route("/api/important-antardasha-phala", methods=["POST"])
def api_important_antardasha_phala():
    """API endpoint for antardasha phala from the new detailed JSON (antardasha_data.json)."""
    data = request.get_json()
    maha_lord = data.get("maha", "")
    antar_lord = data.get("antar", "")

    if not maha_lord or not antar_lord:
        return jsonify({"error": "Missing maha/antar lords"}), 400

    lang = request.args.get("lang", get_current_language())
    # Convert English planet names to Assamese for i18n lookup
    from dasha_engine import get_asm_planet
    maha_asm = get_asm_planet(maha_lord)
    antar_asm = get_asm_planet(antar_lord)
    phala_text = get_important_antardasha_phala_i18n(maha_asm, antar_asm, lang)
    return jsonify({"phala": phala_text})

# ═══════════════════════════════════════════
#  AUTH ROUTES (Login, Register, Verify)
# ═══════════════════════════════════════════

SAMPLE_KUNDALI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Patrika Sample")


def get_sample_kundali_pdfs():
    """Return metadata for all sample PDFs inside the 'Patrika Sample' folder."""
    if not os.path.isdir(SAMPLE_KUNDALI_DIR):
        return []
    pdfs = []
    for fname in sorted(os.listdir(SAMPLE_KUNDALI_DIR)):
        if not fname.lower().endswith(".pdf"):
            continue
        fpath = os.path.join(SAMPLE_KUNDALI_DIR, fname)
        if not os.path.isfile(fpath):
            continue
        size_mb = os.path.getsize(fpath) / (1024 * 1024)
        stem = os.path.splitext(fname)[0]
        parts = [p.strip() for p in stem.split("_") if p.strip()]
        if parts and parts[0].lower().startswith("ai life report"):
            category = "ai_life"
            suffix = " ".join(parts[1:]) if len(parts) > 1 else stem
            label = f"Ai Life Report — {suffix}"
        elif len(parts) >= 3 and parts[0].lower() == "sample" and parts[1].lower() == "kundali":
            category = "patrika"
            label = f"Sample Kundali — {' '.join(parts[2:])}"
        else:
            category = "patrika"
            sub_parts = parts[1:] if len(parts) > 1 else [stem]
            if len(sub_parts) >= 2 and sub_parts[-1].lower() == "pratyantar":
                label = f"Patrika Sample — {' '.join(sub_parts[:-1])} (Pratyantar)"
            else:
                label = f"Patrika Sample — {' '.join(sub_parts)}"
        pdfs.append({
            "filename": fname,
            "label": label,
            "category": category,
            "size_label": f"{size_mb:.1f} MB",
        })
    return pdfs


@app.route("/login")
def login_page():
    """User login/register page."""
    if 'user_id' in session:
        return redirect(url_for('kundli_page'))
    # Compute today's panchanga for Dispur, Guwahati, Assam (default)
    from panchanga_data import get_panchanga_with_times
    lang = get_current_language()
    default_place = "Dispur, Guwahati, Assam"
    loc_info = get_location_details(default_place)
    default_lat, default_lon, default_tz = (loc_info[0], loc_info[1], loc_info[2]) if loc_info else (26.14, 91.79, 5.5)
    panchanga = get_panchanga_with_times(datetime.now(), default_lat, default_lon, default_tz, lang=lang)
    return render_template("login.html", panchanga=panchanga,
                           lat=default_lat, lon=default_lon, tz=default_tz,
                           default_place=default_place,
                           sample_pdfs=get_sample_kundali_pdfs())


@app.route("/sample-kundali/<path:filename>")
def serve_sample_kundali(filename):
    """Serve any PDF safely from the 'Patrika Sample' directory."""
    clean_name = os.path.basename(filename or "")
    if (
        not clean_name
        or clean_name != filename
        or ".." in clean_name
        or not clean_name.lower().endswith(".pdf")
    ):
        abort(404)
    full_path = os.path.join(SAMPLE_KUNDALI_DIR, clean_name)
    if not os.path.isfile(full_path):
        abort(404)
    as_dl = str(request.args.get("download", "")).lower() in ("1", "true", "yes")
    resp = send_from_directory(
        SAMPLE_KUNDALI_DIR,
        clean_name,
        mimetype="application/pdf",
        as_attachment=as_dl,
        download_name=clean_name,
    )
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


def _complete_user_login_session(user_data, success_msg, visit_title, visit_path, ip):
    """Apply active session, enforce free-plan limit, and redirect to dashboard."""
    sub_id = user_data.get('subscription_id', 1)
    can_login, limit_msg = can_free_user_login(user_data['id'], sub_id)
    if not can_login:
        flash(limit_msg, 'error')
        return redirect(url_for('login_page'))

    session['user_id'] = user_data['id']
    session['user_name'] = user_data['name']
    session['user_email'] = user_data['email']
    session['user_picture'] = user_data.get('profile_picture', '')
    session['subscription_id'] = sub_id
    session['login_time'] = datetime.now().isoformat()

    start_user_session(user_data['id'])
    log_page_visit(user_data['id'], 'login', visit_title, visit_path, ip)
    flash(success_msg, 'success')
    return redirect(url_for('kundli_page'))


def _get_google_oauth_settings():
    """Sync Google OAuth client credentials from environment and return (client_id, client_secret, redirect_uri)."""
    cid = os.environ.get("GOOGLE_CLIENT_ID", "").strip() or GOOGLE_CLIENT_ID
    csec = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip() or GOOGLE_CLIENT_SECRET
    redirect_uri = os.environ.get("GOOGLE_REDIRECT_URI", "").strip() or GOOGLE_REDIRECT_URI
    google_oauth.client_id = cid
    google_oauth.client_secret = csec
    return cid, csec, redirect_uri


@app.route("/login", methods=["POST"])
def login_post():
    """Handle user login."""
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    ip = request.remote_addr

    success, message, user_data = login_user(email, password, ip)

    if success:
        return _complete_user_login_session(user_data, message, 'লগইন', '/login', ip)
    else:
        flash(message, 'error')
        return redirect(url_for('login_page'))


@app.route("/login/google", methods=["GET"])
def google_login():
    """Redirect user to Google OAuth 2.0 consent screen."""
    cid, csec, redirect_uri = _get_google_oauth_settings()
    if not cid or not csec:
        flash(get_text('google_oauth_not_configured', get_current_language()), 'error')
        return redirect(url_for('login_page'))
    return google_oauth.authorize_redirect(redirect_uri)


@app.route("/auth/google/callback", methods=["GET"])
def google_callback():
    """Exchange Google OAuth token, find/create user in SQLite, and open session."""
    lang = get_current_language()
    cid, csec, _ = _get_google_oauth_settings()
    if not cid or not csec:
        flash(get_text('google_oauth_not_configured', lang), 'error')
        return redirect(url_for('login_page'))

    if request.args.get('error'):
        logger.warning(f"Google OAuth returned error param: {request.args.get('error')}")
        flash(get_text('google_login_failed', lang), 'error')
        return redirect(url_for('login_page'))

    try:
        token = google_oauth.authorize_access_token()
        userinfo = token.get('userinfo') if isinstance(token, dict) else None
        if not userinfo:
            userinfo = google_oauth.userinfo(token=token)
    except Exception as exc:
        logger.error(f"Google OAuth token/userinfo exchange failed: {exc}")
        flash(get_text('google_login_failed', lang), 'error')
        return redirect(url_for('login_page'))

    if not userinfo or not userinfo.get('email') or userinfo.get('email_verified') is False:
        flash(get_text('google_login_failed', lang), 'error')
        return redirect(url_for('login_page'))

    ip = request.remote_addr
    success, message, user_data = login_or_register_google_user(
        email=userinfo.get('email', ''),
        name=userinfo.get('name', ''),
        picture=userinfo.get('picture', ''),
        ip_address=ip,
    )
    if not success or not user_data:
        flash(message or get_text('google_login_failed', lang), 'error')
        return redirect(url_for('login_page'))

    return _complete_user_login_session(
        user_data,
        get_text('google_login_success', lang),
        'Google লগইন',
        '/auth/google/callback',
        ip,
    )


@app.route("/privacy-policy")
def privacy_policy_page():
    """Public Privacy Policy page (also required for Google OAuth verification)."""
    return render_template("privacy_policy.html")


@app.route("/privacy")
def privacy_policy_redirect():
    return redirect(url_for('privacy_policy_page'), code=301)


@app.route("/terms-of-service")
def terms_of_service_page():
    """Public Application Terms of Service page."""
    return render_template("terms_of_service.html")


@app.route("/terms")
def terms_of_service_redirect():
    return redirect(url_for('terms_of_service_page'), code=301)


@app.route("/register", methods=["POST"])
def register_post():
    """Handle user registration."""
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    mobile = request.form.get("mobile", "").strip() or None
    password = request.form.get("password", "")

    if len(password) < 6:
        flash(get_text('password_min_length', get_current_language()), 'error')
        return redirect(url_for('login_page'))

    success, message = register_user(name, email, mobile, password)

    if success:
        flash(message, 'success')
    else:
        flash(message, 'error')

    return redirect(url_for('login_page'))


@app.route("/verify")
@login_required
def verify_page():
    """Email/Mobile verification page."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    user = conn.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    conn.close()

    if not user:
        flash(get_text('user_not_found', get_current_language()), 'error')
        return redirect(url_for('login_page'))

    return render_template("verify.html", user=dict(user))


@app.route("/verify/email", methods=["POST"])
@login_required
def verify_email_post():
    """Handle email verification."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    user = conn.execute("SELECT email FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    conn.close()

    otp = request.form.get("email_otp", "").strip()
    success, message = verify_email(user['email'], otp)

    flash(message, 'success' if success else 'error')
    return redirect(url_for('verify_page'))


@app.route("/verify/mobile", methods=["POST"])
@login_required
def verify_mobile_post():
    """Handle mobile verification."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    user = conn.execute("SELECT mobile FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    conn.close()

    if not user['mobile']:
        flash(get_text('mobile_not_registered', get_current_language()), 'error')
        return redirect(url_for('verify_page'))

    otp = request.form.get("mobile_otp", "").strip()
    success, message = verify_mobile(user['mobile'], otp)

    flash(message, 'success' if success else 'error')
    return redirect(url_for('verify_page'))


@app.route("/verify/resend-otp", methods=["POST"])
@login_required
def resend_otp_post():
    """Resend OTP."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    user = conn.execute("SELECT email FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    conn.close()

    success, message = resend_otp(user['email'])
    flash(message, 'success' if success else 'error')
    return redirect(url_for('verify_page'))


@app.route("/logout")
def logout():
    """Logout user or admin."""
    if 'user_id' in session:
        end_all_user_sessions(session['user_id'])
    session.clear()
    flash(get_text('logout_message', get_current_language()), 'info')
    return redirect(url_for('login_page'))


# ═══════════════════════════════════════════
#  HEARTBEAT & INACTIVITY TRACKING
# ═══════════════════════════════════════════

@app.route("/api/heartbeat", methods=["POST"])
def api_heartbeat():
    """Heartbeat endpoint to track user activity. Returns auto-logout signal if inactive > 3 min (free users only)."""
    # Free-user inactivity timeout (in seconds). Pro users have no inactivity limit.
    FREE_USER_INACTIVITY_LIMIT_SECONDS = 180  # 3 minutes

    if 'user_id' not in session:
        return jsonify({"logged_in": False, "auto_logout": True}), 401

    user_id = session['user_id']
    data = request.get_json(silent=True) or {}
    last_activity = data.get('last_activity', 0)  # seconds since last activity

    # If inactive for more than the free-user limit, signal auto-logout for free users only.
    # Pro users (subscription_id > 1) are never auto-logged out for inactivity.
    sub_id = session.get('subscription_id', 1)
    if sub_id == 1 and last_activity > FREE_USER_INACTIVITY_LIMIT_SECONDS:
        end_all_user_sessions(user_id)
        session.clear()
        return jsonify({
            "logged_in": False,
            "auto_logout": True,
            "message": "আপুনি ৩ মিনিটতকৈ বেছি সময় নিষ্ক্ৰিয় আছিল। বিনামূলীয়া ব্যৱহাৰকাৰীৰ বাবে চেচন স্বয়ংক্ৰিয়ভাৱে বন্ধ কৰা হ'ল।"
        })

    return jsonify({"logged_in": True, "auto_logout": False})


# ═══════════════════════════════════════════
#  SUBSCRIPTION / UPGRADE PAGE
# ═══════════════════════════════════════════

@app.route("/subscription")
def subscription_page():
    """Subscription/upgrade page showing all plans."""
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        sync_expired_subscriptions(conn)
    except Exception as exc:
        logger.warning(f"subscription_page sync skipped: {exc}")

    # Get all subscriptions
    subs = conn.execute("SELECT * FROM subscriptions WHERE is_active = 1 ORDER BY id").fetchall()
    all_subscriptions = [dict(s) for s in subs]

    # Get user info if logged in
    uid = session.get('user_id', 0)
    user_sub_info = get_user_sub_info(uid) if uid else {
        'name_asm': 'অতিথি', 'name': 'Guest', 'is_pro': False, 'id': 0,
        'expiry_date': None, 'expiry_display': None, 'days_left': None,
    }
    user_subscription_name = user_sub_info['name_asm'] if uid else "বিনামূলীয়া"
    user_subscription_id = user_sub_info['id'] if uid else 1

    # Get subscription features for each plan
    sub_features = {}
    for sub in all_subscriptions:
        features = conn.execute('''
            SELECT fd.feature_name_asm, fd.feature_key
            FROM subscription_features sf
            JOIN feature_definitions fd ON sf.feature_key = fd.feature_key
            WHERE sf.subscription_id = ? AND sf.enabled = 1
            ORDER BY fd.display_order
        ''', (sub['id'],)).fetchall()
        sub_features[sub['id']] = [dict(f) for f in features]

    conn.close()

    return render_template("subscription.html",
                           all_subscriptions=all_subscriptions,
                           user_subscription_name=user_subscription_name,
                           user_subscription_id=user_subscription_id,
                           sub_features=sub_features,
                           user_sub_info=user_sub_info)


# ═══════════════════════════════════════════
#  USER DASHBOARD & KUNDLI
# ═══════════════════════════════════════════

@app.route("/dashboard")
@login_required
def user_dashboard():
    """User dashboard showing available features."""
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        sync_expired_subscriptions(conn, user_id=session['user_id'])
    except Exception as exc:
        logger.warning(f"dashboard subscription sync skipped: {exc}")

    user = conn.execute('''
        SELECT u.*, s.name_asm as subscription_name, s.name as subscription_name_en
        FROM users u
        LEFT JOIN subscriptions s ON u.subscription_id = s.id
        WHERE u.id = ?
    ''', (session['user_id'],)).fetchone()

    if not user:
        session.clear()
        flash(get_text('user_not_found', get_current_language()), 'error')
        return redirect(url_for('login_page'))

    user_features = get_user_features(session['user_id'])
    feature_defs = get_all_feature_definitions()
    subscription = dict(user)

    conn.close()

    # Log dashboard visit
    log_page_visit(session['user_id'], 'dashboard', 'ডেশ্ববৰ্ড', '/dashboard')

    feature_icons = {
        "kundli_calculate": "🔮", "varga_charts": "📊", "panchanga": "🕉️",
        "dosha_analysis": "⚠️", "yoga_analysis": "✨", "dasha": "⏳",
        "ai_interpretation": "🤖", "pdf_report": "📄", "nakshatra_phala": "⭐",
        "lagna_phala": "🌅", "rashi_phala": "♈", "sannari_chakra": "🔄",
        "navatara_chakra": "🌐", "tripap_rista": "⚡", "custom_pdf": "📑",
        "patrika_pdf": "📜", "numerology": "🔢", "numerology_chat": "💬",
        "numerology_pdf": "📋", "numerology_varsha": "📅",
        "pratyantar_dasha_pdf": "📆", "graha_maitri": "🤝",
        "ashtakavarga": "🧮", "ai_rashifal": "🌟"
    }

    return render_template("user_dashboard.html",
                           user=dict(user), subscription=subscription,
                           user_features=user_features, feature_defs=feature_defs,
                           feature_icons=feature_icons,
                           user_sub_info=get_user_sub_info(session['user_id']))


@app.route("/kundli")
def kundli_page():
    """Kundli calculation page (renders publicly for guests/SEO; honors logged-in feature gating)."""
    user_id = session.get('user_id')
    if user_id and not check_feature_access(user_id, 'kundli_calculate'):
        return render_template('feature_locked.html', feature='kundli_calculate'), 403

    places = get_locations()

    timezones = get_all_timezones()
    user_features = get_user_features(user_id) if user_id else None
    feature_defs = get_all_feature_definitions() if user_id else []
    user_sub_info = get_user_sub_info(user_id) if user_id else None

    # Compute today's panchanga for Dispur, Guwahati, Assam (default)
    from panchanga_data import get_panchanga_with_times
    lang = get_current_language()
    default_place = "Dispur, Guwahati, Assam"
    loc_info = get_location_details(default_place)
    default_lat, default_lon, default_tz = (loc_info[0], loc_info[1], loc_info[2]) if loc_info else (26.14, 91.79, 5.5)
    panchanga = get_panchanga_with_times(datetime.now(), default_lat, default_lon, default_tz, lang=lang)

    return render_template("index.html", places=places, timezones=timezones,
                           user_features=user_features, feature_defs=feature_defs,
                           panchanga=panchanga,
                           lat=default_lat, lon=default_lon, tz=default_tz,
                           default_place=default_place,
                           user_sub_info=user_sub_info)


# ═══════════════════════════════════════════
#  RASHIFAL ROUTES (দৈনিক, মাহেকীয়া, বছেৰেকীয়া ৰাশিফল)
# ═══════════════════════════════════════════

@app.route("/rashifal")
def rashifal_page():
    """Rashifal page — Daily & Monthly Rashiphal use local JSONs publicly; AI subscription unlocks AI Rashiphal."""
    lang = get_current_language()
    daily_data = get_all_daily_rashiphal(lang=lang)
    monthly_data = get_all_monthly_rashiphal(lang=lang)
    user_id = session.get('user_id')
    has_ai_access = False
    user_sub_info = None

    if user_id:
        user_sub_info = get_user_sub_info(user_id)
        has_ai_access = bool(
            check_feature_access(user_id, 'ai_rashifal')
            or check_feature_access(user_id, 'rashi_phala')
        )
        log_page_visit(user_id, 'rashifal', 'ৰাশিফল', '/rashifal')

    return render_template("rashifal.html",
                           daily_data=daily_data,
                           monthly_data=monthly_data,
                           has_ai_access=has_ai_access,
                           has_full_access=has_ai_access,
                           today_count=0,
                           today_used_rashis=[],
                           user_sub_info=user_sub_info)


@app.route("/api/rashifal", methods=["POST"])
def api_rashifal():
    """API endpoint: returns Daily/Monthly JSON Rashiphal for all users, or AI Rashiphal when AI subscription is active."""
    data = request.get_json(silent=True) or {}
    rashi_raw = str(data.get("rashi", "")).strip()
    period = str(data.get("period", "daily")).strip().lower()
    mode = str(data.get("mode", "")).strip().lower()
    raw_month = data.get("month")
    try:
        month_num = int(raw_month) if raw_month not in (None, "") else None
    except (TypeError, ValueError):
        month_num = None
    if month_num is not None and not (1 <= month_num <= 12):
        month_num = None

    lang = str(data.get("lang", "")).strip().lower() or get_current_language()
    if lang not in SUPPORTED_LANGUAGES:
        lang = get_current_language()

    rashi_idx = resolve_rashi_index(rashi_raw)
    if rashi_idx < 0:
        return jsonify({"success": False, "error": "অনুগ্ৰহ কৰি এটা বৈধ ৰাশি বাছনি কৰক।"}), 400
    canonical_rashi = RASHIFAL_RASHI_NAMES[rashi_idx]

    if period not in ("daily", "monthly", "yearly"):
        return jsonify({"success": False, "error": "অবৈধ সময়সীমা।"}), 400

    # Daily & Monthly Rashiphal from local JSON files (open to all visitors & Free users)
    use_ai = (mode == "ai") or (period == "yearly")
    if not use_ai:
        user_id = session.get('user_id')
        if period == "monthly":
            monthly_item = get_monthly_rashiphal_from_json(canonical_rashi, lang=lang, month_num=month_num)
            if not monthly_item:
                return jsonify({"success": False, "error": "মাহেকীয়া ৰাশিফল তথ্য পোৱা নগ'ল।"}), 404
            if user_id:
                log_rashifal_usage(user_id, canonical_rashi, "monthly_json")
            return jsonify({
                "success": True,
                "source": "json",
                "period": "monthly",
                "monthly": monthly_item,
                "rashi": canonical_rashi,
            })

        daily_item = get_daily_rashiphal_from_json(canonical_rashi, lang=lang)
        if not daily_item:
            return jsonify({"success": False, "error": "দৈনিক ৰাশিফল তথ্য পোৱা নগ'ল।"}), 404
        if user_id:
            log_rashifal_usage(user_id, canonical_rashi, "daily_json")
        return jsonify({
            "success": True,
            "source": "json",
            "period": "daily",
            "daily": daily_item,
            "rashi": canonical_rashi,
        })

    # AI Rashiphal path: requires logged-in user + active AI subscription/feature access
    if 'user_id' not in session:
        msg_login = {
            "as": "AI ৰাশিফল চাবলৈ অনুগ্ৰহ কৰি লগইন কৰক আৰু AI চাবস্ক্ৰিপশ্যন লওক।",
            "bn": "AI রাশিফল দেখতে অনুগ্রহ করে লগইন করুন এবং AI সাবস্ক্রিপশন নিন।",
            "hi": "AI राशिफल देखने के लिए कृपया लॉगिन करें और AI सब्सक्रिप्शन लें।",
            "en": "Please log in with an active AI subscription to generate AI Rashiphal.",
        }.get(lang, "AI ৰাশিফল চাবলৈ অনুগ্ৰহ কৰি লগইন কৰক।")
        return jsonify({"success": False, "error": msg_login, "require_login": True, "upgrade_needed": True}), 401

    user_id = session['user_id']
    has_ai_access = bool(
        check_feature_access(user_id, 'ai_rashifal')
        or check_feature_access(user_id, 'rashi_phala')
    )
    if not has_ai_access:
        msg_sub = {
            "as": "AI ৰ জৰিয়তে ৰাশিফল চাবলৈ AI চাবস্ক্ৰিপশ্যন (Basic / Premium / Pro) যোগ কৰক। দৈনিক ৰাশিফল বিনামূলীয়াকৈ উপলব্ধ।",
            "bn": "AI-এর মাধ্যমে রাশিফল দেখতে AI সাবস্ক্রিপশন (Basic / Premium / Pro) যোগ করুন। দৈনিক রাশিফল বিনামূল্যে উপলব্ধ।",
            "hi": "AI द्वारा राशिफल देखने के लिए AI सब्सक्रिप्शन (Basic / Premium / Pro) जोड़ें। दैनिक राशिफल निःशुल्क उपलब्ध है।",
            "en": "Upgrade to an AI subscription plan (Basic / Premium / Pro) to unlock AI-generated Rashiphal. Daily Horoscope from JSON is free for everyone.",
        }.get(lang)
        return jsonify({
            "success": False,
            "error": msg_sub,
            "limit_reached": True,
            "upgrade_needed": True,
        }), 403

    try:
        rashifal_text = generate_rashifal(canonical_rashi, period, lang=lang)
        daily_item = get_daily_rashiphal_from_json(canonical_rashi, lang=lang)

        log_rashifal_usage(user_id, canonical_rashi, f"ai_{period}")
        log_feature_usage(user_id, 'ai_rashifal', f'{canonical_rashi} AI ({period})',
                          f'Viewed {canonical_rashi} AI rashifal ({period}, {lang})')

        return jsonify({
            "success": True,
            "source": "ai",
            "rashifal": rashifal_text,
            "rashi": canonical_rashi,
            "rashi_name": daily_item["name"] if daily_item else canonical_rashi,
            "emoji": daily_item["emoji"] if daily_item else "",
            "has_ai_access": True,
        })
    except Exception as e:
        logger.error(f"Rashifal generation error: {e}")
        return jsonify({"success": False, "error": "ৰাশিফল প্ৰস্তুত কৰিব নোৱাৰিলে। পিছত পুনৰ চেষ্টা কৰক।"}), 500


# ═══════════════════════════════════════════
#  ADMIN ROUTES
# ═══════════════════════════════════════════

@app.route("/admin/login")
def admin_login_page():
    """Admin login page."""
    if 'admin_id' in session:
        return redirect(url_for('admin_panel'))
    return render_template("admin_login.html")


@app.route("/admin/login", methods=["POST"])
def admin_login_post():
    """Handle admin login."""
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    ip = request.remote_addr

    success, message, admin_data = login_admin(username, password, ip)

    if success:
        session['admin_id'] = admin_data['id']
        session['admin_username'] = admin_data['username']
        flash(message, 'success')
        return redirect(url_for('admin_panel'))
    else:
        flash(message, 'error')
        return redirect(url_for('admin_login_page'))


@app.route("/admin/logout")
def admin_logout():
    """Admin logout."""
    session.clear()
    flash(get_text('admin_logout_success', get_current_language()), 'info')
    return redirect(url_for('admin_login_page'))


@app.route("/admin")
@admin_required
def admin_panel():
    """Admin panel dashboard."""
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        sync_expired_subscriptions(conn)
    except Exception as exc:
        logger.warning(f"admin_panel sync skipped: {exc}")

    # Stats
    total_users = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()['c']
    active_users = conn.execute("SELECT COUNT(*) as c FROM users WHERE is_active = 1").fetchone()['c']
    pending_users = conn.execute("SELECT COUNT(*) as c FROM users WHERE is_active = 0").fetchone()['c']
    total_subs = conn.execute("SELECT COUNT(*) as c FROM subscriptions WHERE is_active = 1").fetchone()['c']

    # Recent users
    recent_users = conn.execute('''
        SELECT u.*, s.name_asm as subscription_name
        FROM users u LEFT JOIN subscriptions s ON u.subscription_id = s.id
        ORDER BY u.created_at DESC LIMIT 10
    ''').fetchall()

    # All users
    all_users = conn.execute('''
        SELECT u.*, s.name_asm as subscription_name, s.name as subscription_code, s.price as subscription_price
        FROM users u LEFT JOIN subscriptions s ON u.subscription_id = s.id
        ORDER BY u.created_at DESC
    ''').fetchall()

    # Subscriptions
    subscriptions = conn.execute("SELECT * FROM subscriptions WHERE is_active = 1 ORDER BY id").fetchall()

    # Group users separately by Subscription Tier (Free, Basic, Premium, Pro)
    today_iso = ist_today().strftime("%Y-%m-%d")
    sub_groups_map = {}
    sub_order = []
    for sub in subscriptions:
        s_dict = dict(sub)
        sub_order.append(s_dict['id'])
        sub_groups_map[s_dict['id']] = {
            "sub": s_dict,
            "users": [],
            "count": 0,
        }

    default_free_id = sub_order[0] if sub_order else 1
    all_users_list = []
    for row in all_users:
        u_dict = dict(row)
        exp_val = (u_dict.get('subscription_expiry') or '').strip()
        is_paid_tier = (u_dict.get('subscription_id') or 1) > 1
        u_dict['is_sub_expired'] = bool(is_paid_tier and exp_val and exp_val[:10] < today_iso)
        all_users_list.append(u_dict)
        target_sid = u_dict.get('subscription_id')
        if target_sid not in sub_groups_map:
            target_sid = default_free_id
        if target_sid in sub_groups_map:
            sub_groups_map[target_sid]['users'].append(u_dict)
            sub_groups_map[target_sid]['count'] += 1

    subscription_user_groups = [sub_groups_map[sid] for sid in sub_order]

    # Feature counts per subscription
    sub_feature_counts = {}
    for sub in subscriptions:
        count = conn.execute(
            "SELECT COUNT(*) as c FROM subscription_features WHERE subscription_id = ? AND enabled = 1",
            (sub['id'],)
        ).fetchone()['c']
        sub_feature_counts[sub['id']] = count

    # Feature definitions
    feature_defs = conn.execute(
        "SELECT * FROM feature_definitions ORDER BY display_order"
    ).fetchall()

    conn.close()

    from auth_module import get_admin_setting
    user_auto_activate = get_admin_setting("user_auto_activate", "admin_approval")

    return render_template("admin_panel.html",
                           admin_username=session.get('admin_username', 'Admin'),
                           total_users=total_users, active_users=active_users,
                           pending_users=pending_users, total_subs=total_subs,
                           recent_users=[dict(u) for u in recent_users],
                           all_users=all_users_list,
                           subscriptions=[dict(s) for s in subscriptions],
                           subscription_user_groups=subscription_user_groups,
                           sub_feature_counts=sub_feature_counts,
                           feature_defs=[dict(f) for f in feature_defs],
                           user_auto_activate=user_auto_activate)


# ─── Admin API endpoints ───

@app.route("/admin/api/user/<int:user_id>")
@admin_required
def admin_api_get_user(user_id):
    """API: Get user details with features and overrides."""
    try:
        try:
            sync_expired_subscriptions(user_id=user_id)
        except Exception as exc:
            logger.warning(f"admin_api_get_user sync skipped: {exc}")
        user = get_user_by_id(user_id)
        if not user:
            return jsonify({"error": "ব্যৱহাৰকাৰী পোৱা নগল"}), 404

        features = get_all_feature_definitions()
        overrides = get_user_feature_overrides(user_id)
        subscriptions = get_all_subscriptions()

        # Get subscription features
        conn = sqlite3.connect(DB_PATH, timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            sub_features = conn.execute(
                "SELECT feature_key FROM subscription_features WHERE subscription_id = ? AND enabled = 1",
                (user['subscription_id'],)
            ).fetchall()
        finally:
            conn.close()

        return jsonify({
            "user": user,
            "features": features,
            "overrides": overrides,
            "subscriptions": subscriptions,
            "sub_features": [f['feature_key'] for f in sub_features]
        })
    except Exception as exc:
        logger.error(f"admin_api_get_user error for user {user_id}: {exc}")
        return jsonify({"error": f"তথ্য লোড কৰিব পৰা নগল: {exc}"}), 500


@app.route("/admin/api/user/<int:user_id>/toggle-active", methods=["POST"])
@admin_required
def admin_api_toggle_active(user_id):
    """API: Toggle user active status."""
    try:
        data = request.get_json(silent=True) or {}
        is_active = data.get("is_active", 0)
        success, message = admin_toggle_user_active(user_id, is_active)
        return jsonify({"success": success, "message": message})
    except Exception as exc:
        logger.error(f"admin_api_toggle_active error for user {user_id}: {exc}")
        return jsonify({"success": False, "message": f"স্থিতি সলনি কৰিব পৰা নগল: {exc}"}), 500


@app.route("/admin/api/user/<int:user_id>/subscription", methods=["POST"])
@admin_required
def admin_api_set_subscription(user_id):
    """API: Set user subscription (plan, optional custom duration/expiry, and optional active status)."""
    try:
        data = request.get_json(silent=True) or {}
        try:
            sub_id = int(data.get("subscription_id", 1) or 1)
        except (ValueError, TypeError):
            return jsonify({"success": False, "message": "অবৈধ চাবস্ক্ৰিপশ্যন প্লেন আইডি।"}), 400

        custom_expiry = (data.get("custom_expiry") or "").strip() or None
        custom_duration = data.get("duration_days")

        if sub_id <= 1:
            # Free plan never stores an expiry date or duration
            custom_expiry = None
            duration = None
        else:
            if custom_expiry:
                try:
                    datetime.strptime(custom_expiry, "%Y-%m-%d")
                except ValueError:
                    return jsonify({"success": False, "message": "অবৈধ তাৰিখ ফৰ্মেট (YYYY-MM-DD হ'ব লাগে)।"}), 400

            conn = sqlite3.connect(DB_PATH, timeout=15.0)
            conn.row_factory = sqlite3.Row
            try:
                sub = conn.execute("SELECT duration_days FROM subscriptions WHERE id = ?", (sub_id,)).fetchone()
            finally:
                conn.close()

            if not sub:
                return jsonify({"success": False, "message": "চাবস্ক্ৰিপশ্যন প্লেন পোৱা নগল।"}), 404

            if custom_duration not in (None, ""):
                try:
                    duration = max(1, int(custom_duration))
                except (ValueError, TypeError):
                    duration = sub['duration_days']
            else:
                duration = sub['duration_days']

        success, message = admin_set_user_subscription(user_id, sub_id, duration, custom_expiry=custom_expiry)

        if success and "is_active" in data and data["is_active"] is not None:
            try:
                admin_toggle_user_active(user_id, 1 if int(data["is_active"]) else 0)
            except Exception as active_exc:
                logger.warning(f"Optional active status toggle skipped for user {user_id}: {active_exc}")

        updated_user = get_user_by_id(user_id) if success else None
        return jsonify({
            "success": success,
            "message": message,
            "subscription_id": updated_user.get("subscription_id") if updated_user else sub_id,
            "subscription_expiry": updated_user.get("subscription_expiry") if updated_user else None,
        }), (200 if success else 400)
    except Exception as exc:
        logger.error(f"admin_api_set_subscription error for user {user_id}: {exc}")
        return jsonify({"success": False, "message": f"চাবস্ক্ৰিপশ্যন আপডেট ত্ৰুটি: {exc}"}), 500


@app.route("/admin/api/user/<int:user_id>/end-subscription", methods=["POST"])
@admin_required
def admin_api_end_subscription(user_id):
    """API: Immediately terminate user's paid subscription and revert to Free plan."""
    try:
        success, message = admin_end_user_subscription(user_id)
        updated_user = get_user_by_id(user_id) if success else None
        return jsonify({
            "success": success,
            "message": message,
            "subscription_id": updated_user.get("subscription_id") if updated_user else 1,
            "subscription_expiry": updated_user.get("subscription_expiry") if updated_user else None,
        }), (200 if success else 400)
    except Exception as exc:
        logger.error(f"admin_api_end_subscription error for user {user_id}: {exc}")
        return jsonify({"success": False, "message": f"চাবস্ক্ৰিপশ্যন শেষ কৰিব পৰা নগল: {exc}"}), 500


@app.route("/admin/api/user/<int:user_id>/feature", methods=["POST"])
@admin_required
def admin_api_toggle_feature(user_id):
    """API: Toggle feature for a user."""
    data = request.get_json()
    feature_key = data.get("feature_key", "")
    enabled = data.get("enabled", True)
    success, message = admin_toggle_user_feature(user_id, feature_key, enabled)
    return jsonify({"success": success, "message": message})


@app.route("/admin/api/user/<int:user_id>/feature/reset", methods=["POST"])
@admin_required
def admin_api_reset_feature(user_id):
    """API: Reset feature override for a user."""
    data = request.get_json()
    feature_key = data.get("feature_key", "")
    success, message = admin_remove_user_feature_override(user_id, feature_key)
    return jsonify({"success": success, "message": message})


# ─── Admin: Global Settings API ───

@app.route("/admin/api/settings", methods=["GET"])
@admin_required
def admin_api_get_settings():
    """API: Get all admin settings."""
    from auth_module import get_admin_setting
    return jsonify({
        "user_auto_activate": get_admin_setting("user_auto_activate", "admin_approval")
    })


@app.route("/admin/api/settings", methods=["POST"])
@admin_required
def admin_api_set_settings():
    """API: Update an admin setting."""
    from auth_module import set_admin_setting
    data = request.get_json()
    key = data.get("key", "")
    value = data.get("value", "")
    if not key:
        return jsonify({"success": False, "message": "Setting key required."}), 400
    success = set_admin_setting(key, value)
    return jsonify({"success": success, "message": "ছেটিং আপডেট কৰা হৈছে।" if success else "ছেটিং আপডেট বিফল।"})


# ─── Admin: Image Management APIs ───

@app.route("/admin/api/images", methods=["GET"])
@admin_required
def admin_api_get_images():
    """API: Get all admin images."""
    images = get_all_images()
    # Remove image_data from response (too large), just send metadata
    for img in images:
        img.pop('image_data', None)
    return jsonify(images)


@app.route("/admin/api/images/upload", methods=["POST"])
@admin_required
def admin_api_upload_image():
    """API: Upload a new image."""
    if 'file' not in request.files:
        return jsonify({"success": False, "message": "কোনো ফাইল পোৱা নগল।"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"success": False, "message": "ফাইল নিৰ্বাচন কৰা হোৱা নাই।"}), 400

    if not allowed_file(file.filename):
        return jsonify({"success": False, "message": "অনুমোদিত ফাইল ধৰণ নহয়। PNG, JPG, GIF, WEBP, SVG ব্যৱহাৰ কৰক।"}), 400

    placement = request.form.get("placement", "general")
    page_target = request.form.get("page_target", "all")
    image_key = request.form.get("image_key", "").strip()
    alt_text = request.form.get("alt_text", "").strip()
    width = int(request.form.get("width", 200))
    height = int(request.form.get("height", 200))

    if not image_key:
        image_key = f"img_{datetime.now().strftime('%Y%m%d%H%M%S')}_{placement}"

    filename = secure_filename(file.filename)
    mime_type = file.content_type or 'image/png'
    image_data = file.read()

    # Also save to disk for direct serving
    file.seek(0)
    file.save(os.path.join(UPLOAD_FOLDER, filename))

    success = save_image_to_db(image_key, placement, page_target, filename, mime_type, width, height, alt_text, image_data)
    return jsonify({"success": success, "message": "ফটো আপলোড সফল হৈছে।" if success else "ফটো আপলোড বিফল।"})


@app.route("/admin/api/images/<int:image_id>", methods=["PUT"])
@admin_required
def admin_api_update_image(image_id):
    """API: Update image dimensions or metadata."""
    data = request.get_json()
    width = data.get("width")
    height = data.get("height")
    alt_text = data.get("alt_text")
    placement = data.get("placement")

    conn = sqlite3.connect(DB_PATH)
    try:
        if width is not None and height is not None:
            conn.execute(
                "UPDATE admin_images SET width=?, height=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (int(width), int(height), image_id)
            )
        if alt_text is not None:
            conn.execute(
                "UPDATE admin_images SET alt_text=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (alt_text, image_id)
            )
        if placement is not None:
            conn.execute(
                "UPDATE admin_images SET placement=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (placement, image_id)
            )
        conn.commit()
        return jsonify({"success": True, "message": "ফটো আপডেট কৰা হৈছে।"})
    finally:
        conn.close()


@app.route("/admin/api/images/<int:image_id>", methods=["DELETE"])
@admin_required
def admin_api_delete_image(image_id):
    """API: Delete an image."""
    success = delete_image_from_db(image_id)
    return jsonify({"success": success, "message": "ফটো বিলোপ কৰা হৈছে।" if success else "বিলোপ বিফল।"})


@app.route("/api/images/<int:image_id>")
def api_serve_image(image_id):
    """Serve an image by ID."""
    img = get_image_data(image_id)
    if img and img.get('image_data'):
        return send_file(
            io.BytesIO(img['image_data']),
            mimetype=img.get('mime_type', 'image/png')
        )
    return jsonify({"error": "Image not found"}), 404


@app.route("/api/images/placement/<placement>")
def api_images_by_placement(placement):
    """Get images metadata for a placement."""
    images = get_images_by_placement(placement)
    return jsonify(images)


# ─── Dhrubatara Ai Blog: Public Routes & Admin CMS APIs ───

def _abs_seo_image_url(img_url: str | None) -> str | None:
    if not img_url:
        return None
    u = str(img_url).strip()
    if not u:
        return None
    if u.startswith("http://") or u.startswith("https://"):
        return u
    if u.startswith("/"):
        return f"https://dhrubataraai.com{u}"
    return f"https://dhrubataraai.com/{u}"


@app.route("/blog")
def blog_list_page():
    """Public Dhrubatara Ai Blog listing page with Previous Posts sidebar & full SEO."""
    ensure_blog_tables()
    lang = get_current_language()
    category = (request.args.get("category") or "").strip()
    search_query = (request.args.get("q") or "").strip()
    try:
        page = max(1, int(request.args.get("page", 1) or 1))
    except (TypeError, ValueError):
        page = 1

    per_page = 12
    offset = (page - 1) * per_page

    posts = get_published_posts(
        category=category or None,
        search=search_query or None,
        limit=per_page,
        offset=offset,
    )
    total_filtered = count_published_posts(
        category=category or None,
        search=search_query or None,
    )
    total_all_count = count_published_posts()
    total_pages = max(1, (total_filtered + per_page - 1) // per_page)
    previous_posts = get_previous_posts(limit=15)
    categories = get_blog_categories()
    header_cfg = get_blog_header_config()

    seo_overrides = {}
    if search_query or category or page > 1:
        qs_url = request.full_path.rstrip("?")
        seo_overrides["canonical_url"] = f"https://dhrubataraai.com{qs_url}"
        seo_overrides["robots"] = "noindex, follow"
    else:
        seo_overrides["canonical_url"] = "https://dhrubataraai.com/blog"
    header_abs = _abs_seo_image_url(header_cfg.get("image_url"))
    if header_abs:
        seo_overrides["og_image"] = header_abs

    seo = build_seo_context("/blog", lang=lang, overrides=seo_overrides)
    g.seo_override = seo

    return render_template(
        "blog.html",
        lang=lang,
        posts=posts,
        previous_posts=previous_posts,
        categories=categories,
        active_category=category,
        search_query=search_query,
        current_page=page,
        total_pages=total_pages,
        total_all_count=total_all_count,
        header_cfg=header_cfg,
        seo=seo,
        blog_seo=seo,
    )


@app.route("/blog/<slug>")
def blog_post_detail(slug):
    """Single Blog Post reader with full Article SEO, Breadcrumbs & Previous Posts sidebar."""
    ensure_blog_tables()
    lang = get_current_language()
    is_admin = bool(session.get("admin_id"))
    post = get_post_by_slug(slug, published_only=not is_admin)
    header_cfg = get_blog_header_config()

    if not post:
        seo = build_seo_context("/blog", lang=lang, overrides={"robots": "noindex, follow"})
        g.seo_override = seo
        return render_template(
            "blog.html",
            lang=lang,
            posts=[],
            previous_posts=get_previous_posts(limit=15),
            categories=get_blog_categories(),
            active_category="",
            search_query="",
            current_page=1,
            total_pages=1,
            total_all_count=count_published_posts(),
            header_cfg=header_cfg,
            seo=seo,
            blog_seo=seo,
        ), 404

    if post.get("is_published") and not is_admin:
        increment_post_views(post["id"])
        post["views"] = int(post.get("views") or 0) + 1

    previous_posts = get_previous_posts(exclude_id=post["id"], limit=15)
    adjacent = get_adjacent_posts(post["id"])

    abs_img = (
        _abs_seo_image_url(post.get("og_image"))
        or _abs_seo_image_url(post.get("cover_image_url"))
        or _abs_seo_image_url(header_cfg.get("image_url"))
        or "https://dhrubataraai.com/static/icons/icon-512.png"
    )
    canonical = (post.get("canonical_url") or "").strip() or f"https://dhrubataraai.com/blog/{post['slug']}"
    seo_title = (post.get("seo_title") or "").strip() or f"{post['title']} | Dhrubatara Ai Blog"
    seo_desc = (post.get("meta_description") or "").strip() or (post.get("excerpt") or "")[:160]
    seo_kw = (post.get("meta_keywords") or "").strip() or f"{post.get('category', 'Astrology')}, Dhrubatara Ai Blog"
    date_pub = (post.get("published_at") or post.get("created_at") or datetime.utcnow().strftime("%Y-%m-%d"))[:10]
    date_mod = (post.get("updated_at") or post.get("published_at") or post.get("created_at") or datetime.utcnow().strftime("%Y-%m-%d"))[:10]

    article_payload = {
        "headline": post["title"],
        "description": seo_desc,
        "keywords": seo_kw,
        "image": abs_img,
        "date_published": date_pub,
        "date_modified": date_mod,
        "author": post.get("author_name") or "Ditul Sarma",
        "language": post.get("language") or lang,
    }
    seo = build_seo_context(
        f"/blog/{post['slug']}",
        lang=post.get("language") or lang,
        overrides={
            "title": seo_title,
            "description": seo_desc,
            "keywords": seo_kw,
            "canonical_url": canonical,
            "og_image": abs_img,
            "og_type": "article",
            "robots": "index, follow" if post.get("is_published") else "noindex, nofollow",
            "article": article_payload,
        },
    )
    g.seo_override = seo

    return render_template(
        "blog_post.html",
        lang=lang,
        post=post,
        previous_posts=previous_posts,
        adjacent=adjacent,
        header_cfg=header_cfg,
        seo=seo,
        blog_seo=seo,
        blog_seo_article=article_payload,
    )


@app.route("/api/blog/images/<int:image_id>")
def api_serve_blog_image(image_id):
    """Serve blog post/cover/header images stored in SQLite."""
    img = get_blog_image(image_id)
    if img and img.get("image_data"):
        resp = send_file(
            io.BytesIO(img["image_data"]),
            mimetype=img.get("mime_type", "image/png"),
        )
        resp.headers["Cache-Control"] = "public, max-age=86400"
        return resp
    return jsonify({"error": "Blog image not found"}), 404


@app.route("/admin/api/blog/posts", methods=["GET", "POST"])
@admin_required
def admin_api_blog_posts():
    """Admin API: List all posts or create a new post."""
    ensure_blog_tables()
    if request.method == "GET":
        return jsonify({
            "success": True,
            "posts": get_all_posts_admin(),
            "header": get_blog_header_config(),
        })
    data = request.get_json(silent=True) or {}
    ok, result = create_blog_post(data)
    if not ok:
        return jsonify({"success": False, "error": str(result)}), 400
    return jsonify({"success": True, "post": result, "message": "Blog post created successfully."}), 201


@app.route("/admin/api/blog/posts/<int:post_id>", methods=["GET", "PUT", "DELETE"])
@admin_required
def admin_api_blog_post_item(post_id):
    """Admin API: Fetch, update, or delete a specific blog post."""
    ensure_blog_tables()
    if request.method == "GET":
        post = get_post_by_id(post_id)
        if not post:
            return jsonify({"success": False, "error": "Post not found"}), 404
        return jsonify({"success": True, "post": post})
    if request.method == "PUT":
        data = request.get_json(silent=True) or {}
        ok, result = update_blog_post(post_id, data)
        if not ok:
            status = 404 if result == "Post not found." else 400
            return jsonify({"success": False, "error": str(result)}), status
        return jsonify({"success": True, "post": result, "message": "Blog post updated successfully."})
    deleted = delete_blog_post(post_id)
    if not deleted:
        return jsonify({"success": False, "error": "Post not found"}), 404
    return jsonify({"success": True, "message": "Blog post deleted successfully."})


@app.route("/admin/api/blog/upload-image", methods=["POST"])
@admin_required
def admin_api_blog_upload_image():
    """Admin API: Upload a file OR canvas-generated PNG data URL for blog posts/headers."""
    ensure_blog_tables()
    purpose = (request.form.get("purpose") or (request.get_json(silent=True) or {}).get("purpose") or "post").strip()
    if purpose not in ("post", "cover", "header"):
        purpose = "post"

    # Case 1: Multipart file upload
    if "file" in request.files and request.files["file"].filename:
        file = request.files["file"]
        if not allowed_file(file.filename):
            return jsonify({"success": False, "error": "Invalid file type. Allowed: PNG, JPG, GIF, WEBP, SVG."}), 400
        filename = secure_filename(file.filename)
        mime_type = file.content_type or "image/png"
        alt_text = (request.form.get("alt_text") or "").strip()
        try:
            width = int(request.form.get("width") or 0)
            height = int(request.form.get("height") or 0)
        except (TypeError, ValueError):
            width, height = 0, 0
        image_data = file.read()
        if not image_data:
            return jsonify({"success": False, "error": "Empty image file."}), 400
        img_id = save_blog_image(filename, mime_type, image_data, alt_text=alt_text, purpose=purpose, width=width, height=height)
        return jsonify({
            "success": True,
            "id": img_id,
            "url": f"/api/blog/images/{img_id}",
            "filename": filename,
            "mime_type": mime_type,
            "purpose": purpose,
        })

    # Case 2: Base64 data URL (from interactive Header Image Creator canvas)
    payload = request.get_json(silent=True) or {}
    data_url = (payload.get("data_url") or request.form.get("data_url") or "").strip()
    if data_url.startswith("data:image/"):
        try:
            header_part, b64_part = data_url.split(",", 1)
            mime_type = header_part.split(";")[0].replace("data:", "").strip()
            ext = "png" if "png" in mime_type else ("webp" if "webp" in mime_type else "jpg")
            filename = secure_filename(payload.get("filename") or f"blog_{purpose}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}")
            image_data = base64.b64decode(b64_part)
            alt_text = (payload.get("alt_text") or "").strip()
            width = int(payload.get("width") or 0)
            height = int(payload.get("height") or 0)
            img_id = save_blog_image(filename, mime_type, image_data, alt_text=alt_text, purpose=purpose, width=width, height=height)
            return jsonify({
                "success": True,
                "id": img_id,
                "url": f"/api/blog/images/{img_id}",
                "filename": filename,
                "mime_type": mime_type,
                "purpose": purpose,
            })
        except Exception as e:
            return jsonify({"success": False, "error": f"Failed to decode image data: {e}"}), 400

    return jsonify({"success": False, "error": "No image file or data_url provided."}), 400


@app.route("/admin/api/blog/images", methods=["GET"])
@admin_required
def admin_api_blog_images_list():
    """Admin API: List saved blog images (optionally filtered by purpose)."""
    ensure_blog_tables()
    purpose = request.args.get("purpose")
    return jsonify({"success": True, "images": list_blog_images(purpose=purpose, limit=80)})


@app.route("/admin/api/blog/images/<int:image_id>", methods=["DELETE"])
@admin_required
def admin_api_blog_image_delete(image_id):
    """Admin API: Delete a saved blog image."""
    ensure_blog_tables()
    ok = delete_blog_image(image_id)
    if not ok:
        return jsonify({"success": False, "error": "Image not found"}), 404
    return jsonify({"success": True})


@app.route("/admin/api/blog/header", methods=["GET", "POST"])
@admin_required
def admin_api_blog_header():
    """Admin API: Get or update Blog header banner image & text."""
    ensure_blog_tables()
    if request.method == "GET":
        return jsonify({
            "success": True,
            "header": get_blog_header_config(),
            "header_images": list_blog_images(purpose="header", limit=30),
        })
    data = request.get_json(silent=True) or {}
    cfg = set_blog_header_config(
        image_url=data.get("image_url") if "image_url" in data else None,
        title=data.get("title") if "title" in data else None,
        subtitle=data.get("subtitle") if "subtitle" in data else None,
        alt_text=data.get("alt_text") if "alt_text" in data else None,
    )
    return jsonify({"success": True, "header": cfg, "message": "Blog header updated successfully."})


# ─── Adv_Nakshatra API ───

@app.route("/api/adv-nakshatra/<int:nak_id>")
def api_adv_nakshatra(nak_id):
    """Return detailed nakshatra data from Adv_Nakshatra.json for a given nakshatra ID (1-27)."""
    try:
        json_path = os.path.join(os.path.dirname(__file__), "Adv_Nakshatra.json")
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for entry in data:
            if entry.get("nakshatra_id") == nak_id:
                return jsonify(entry)
        return jsonify({"error": "নক্ষত্ৰ পোৱা নগ'ল"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/adv-lagna/<int:lagna_id>")
def api_adv_lagna(lagna_id):
    """Return detailed lagna data from Adv_Lagna.json for a given lagna ID (0-11)."""
    try:
        json_path = os.path.join(os.path.dirname(__file__), "Adv_Lagna.json")
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for entry in data:
            if entry.get("lagna_id") == lagna_id:
                return jsonify(entry)
        return jsonify({"error": "লগ্ন পোৱা নগ'ল"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── Admin: Subscription Plan Management APIs ───

@app.route("/admin/api/subscription/<int:sub_id>", methods=["GET"])
@admin_required
def admin_api_get_subscription(sub_id):
    """API: Get subscription details with features."""
    sub = get_subscription_by_id(sub_id)
    if not sub:
        return jsonify({"error": "চাবস্ক্ৰিপশ্যন পোৱা নগল"}), 404

    features = get_all_feature_definitions()
    sub_features = get_subscription_features(sub_id)
    sub_feature_keys = {f['feature_key']: f['enabled'] for f in sub_features}

    return jsonify({
        "subscription": sub,
        "features": features,
        "sub_feature_keys": sub_feature_keys
    })


@app.route("/admin/api/subscription/<int:sub_id>/update", methods=["POST"])
@admin_required
def admin_api_update_subscription(sub_id):
    """API: Update subscription plan details."""
    try:
        data = request.get_json(silent=True) or {}
        name = data.get("name", "")
        name_asm = data.get("name_asm", "")
        price = float(data.get("price", 0))
        duration_days = int(data.get("duration_days", 30))
        description = data.get("description", "")

        success, message = admin_update_subscription(sub_id, name, name_asm, price, duration_days, description)
        return jsonify({"success": success, "message": message})
    except Exception as exc:
        logger.error(f"admin_api_update_subscription error: {exc}")
        return jsonify({"success": False, "message": f"আপডেট ত্ৰুটি: {exc}"}), 500


@app.route("/admin/api/subscription/<int:sub_id>/feature", methods=["POST"])
@admin_required
def admin_api_toggle_sub_feature(sub_id):
    """API: Toggle feature for a subscription plan."""
    try:
        data = request.get_json(silent=True) or {}
        feature_key = data.get("feature_key", "")
        enabled = data.get("enabled", True)
        success, message = admin_toggle_subscription_feature(sub_id, feature_key, enabled)
        return jsonify({"success": success, "message": message})
    except Exception as exc:
        logger.error(f"admin_api_toggle_sub_feature error: {exc}")
        return jsonify({"success": False, "message": f"ত্ৰুটি: {exc}"}), 500


# ═══════════════════════════════════════════
#  ADMIN ANALYTICS & ACTIVITY TRACKING ROUTES
# ═══════════════════════════════════════════

@app.route("/admin/api/analytics/dashboard")
@admin_required
def admin_api_analytics_dashboard():
    """API: Get comprehensive analytics dashboard data."""
    try:
        stats = get_admin_dashboard_stats()
        special_topics = get_special_topic_usage()
        stats['special_topics'] = special_topics
        return jsonify(stats)
    except Exception as exc:
        logger.error(f"admin_api_analytics_dashboard error: {exc}")
        return jsonify({"error": f"এনালাইটিক্স ডাটা লোড বিফল: {exc}"}), 500


@app.route("/admin/api/analytics/users-summary")
@admin_required
def admin_api_users_summary():
    """API: Get activity summary for all users."""
    users = get_all_users_activity_summary()
    return jsonify(users)


@app.route("/admin/api/analytics/user/<int:user_id>")
@admin_required
def admin_api_user_analytics(user_id):
    """API: Get detailed analytics for a specific user."""
    detail = get_user_activity_detail(user_id)
    if not detail:
        return jsonify({"error": "ব্যৱহাৰকাৰী পোৱা নগল"}), 404
    return jsonify(detail)


@app.route("/admin/api/analytics/special-topics")
@admin_required
def admin_api_special_topics():
    """API: Get special topic usage stats."""
    topics = get_special_topic_usage()
    return jsonify(topics)


# ═══════════════════════════════════════════
#  SAVED KUNDLIS ROUTES (Save & Search)
# ═══════════════════════════════════════════

@app.route("/api/save-kundli", methods=["POST"])
def api_save_kundli():
    """Save a kundli entry for the logged-in user."""
    if 'user_id' not in session:
        return jsonify({"success": False, "message": "প্ৰথমে লগইন কৰক।"}), 401

    user_id = session['user_id']
    name = request.form.get("name", "").strip()
    dob = request.form.get("dob", "").strip()
    tob = request.form.get("tob", "").strip()
    place = request.form.get("place", "").strip()
    gender = request.form.get("gender", "male")
    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

    try:
        lat = float(lat_str) if lat_str else 26.1445
        lon = float(lon_str) if lon_str else 91.7362
        tz = float(tz_str) if tz_str else 5.5
    except (ValueError, TypeError):
        lat, lon, tz = 26.1445, 91.7362, 5.5

    if not name or not dob or not tob:
        return jsonify({"success": False, "message": "নাম, জন্ম তাৰিখ আৰু সময় আৱশ্যক।"}), 400

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute('''
            INSERT INTO saved_kundlis (user_id, name, dob, tob, place, gender, lat, lon, timezone)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, name, dob, tob, place, gender, lat, lon, tz))
        conn.commit()
        return jsonify({"success": True, "message": "কুণ্ডলী সংৰক্ষণ সফল হৈছে।"})
    except Exception as e:
        return jsonify({"success": False, "message": f"সংৰক্ষণ বিফল: {str(e)}"}), 500
    finally:
        conn.close()


@app.route("/api/search-kundlis")
def api_search_kundlis():
    """Search saved kundlis by name for the logged-in user."""
    if 'user_id' not in session:
        return jsonify([])

    user_id = session['user_id']
    q = request.args.get("q", "").strip()
    if len(q) < 1:
        return jsonify([])

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT id, name, dob, tob, place, gender, lat, lon, timezone FROM saved_kundlis WHERE user_id = ? AND name LIKE ? ORDER BY created_at DESC LIMIT 10",
            (user_id, f"%{q}%")
        ).fetchall()
        results = [dict(r) for r in rows]
        return jsonify(results)
    finally:
        conn.close()


@app.route("/api/get-kundli/<int:kundli_id>")
def api_get_kundli(kundli_id):
    """Get a specific saved kundli by ID."""
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT id, name, dob, tob, place, gender, lat, lon, timezone FROM saved_kundlis WHERE id = ? AND user_id = ?",
            (kundli_id, session['user_id'])
        ).fetchone()
        if row:
            return jsonify(dict(row))
        return jsonify({"error": "Not found"}), 404
    finally:
        conn.close()


@app.route("/api/delete-kundli/<int:kundli_id>", methods=["DELETE"])
def api_delete_kundli(kundli_id):
    """Delete a saved kundli."""
    if 'user_id' not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("DELETE FROM saved_kundlis WHERE id = ? AND user_id = ?", (kundli_id, session['user_id']))
        conn.commit()
        return jsonify({"success": True, "message": "কুণ্ডলী বিলোপ কৰা হৈছে।"})
    finally:
        conn.close()


# ─── Chat Routes ─────────────────────────────────────────────────

@app.route("/api/calculate-kundli", methods=["POST"])
def api_calculate_kundli():
    """Calculate kundli data and return as JSON for the chat feature."""
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "Invalid request"}), 400

    name = data.get("name", "")
    dob = data.get("dob", "")
    tob = data.get("tob", "")
    place = data.get("place", "")
    gender = data.get("gender", "male")
    lat = float(data.get("lat", 26.1445))
    lon = float(data.get("lon", 91.7362))
    tz_offset = float(data.get("timezone", 5.5))

    try:
        ist_time = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                        (ist_time.hour + ist_time.minute / 60.0) - tz_offset)

        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)

        planets_dict = {
            "ৰবি": swe.SUN, "চন্দ্ৰ": swe.MOON, "মংগল": swe.MARS,
            "বুধ": swe.MERCURY, "বৃহস্পতি": swe.JUPITER, "শুক্ৰ": swe.VENUS,
            "শনি": swe.SATURN, "ৰাহু": swe.MEAN_NODE
        }

        planets_data = []
        p_sidereal_longitudes = {}
        planet_signs = {}
        planet_houses = {}
        # [i18n fix] Get user's language and planet name map
        req_lang = (data.get("lang") or "").strip().lower()
        _pdf_lang = req_lang if req_lang in SUPPORTED_LANGUAGES else get_current_language()
        pnames = get_planet_names_i18n(_pdf_lang)

        for p_name, p_id in planets_dict.items():
            pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            p_sidereal_longitudes[p_name] = pos[0]
            is_bakri = check_bakri_by_degree_diff(ist_time, p_id)
            r_idx, rasi, deg = get_rasi_and_degree(pos[0], lang=_pdf_lang)
            nak_idx, nak, lord = get_nakshatra_details(pos[0], lang=_pdf_lang)
            state = get_planet_state(p_name, r_idx, is_bakri,
                                     p_sidereal_longitudes.get("ৰবি", 0), pos[0], _pdf_lang)
            # Use language-localized planet name to fix the mixing bug
            display_name = pnames.get(p_name, p_name)
            planets_data.append({"name": display_name, "name_asm": p_name, "name_en": get_eng_planet(p_name), "rasi": rasi, "rasi_idx": r_idx, "degree": deg,
                                 "nakshatra": nak, "nak_idx": nak_idx, "lord": lord, "state": state})
            planet_signs[p_name] = r_idx

        p_sidereal_longitudes["কেতু"] = (p_sidereal_longitudes["ৰাহু"] + 180) % 360
        r_idx_k, ketu_rasi, ketu_deg = get_rasi_and_degree(p_sidereal_longitudes["কেতু"], lang=_pdf_lang)
        ketu_idx, ketu_nak, ketu_lord = get_nakshatra_details(p_sidereal_longitudes["কেতু"], lang=_pdf_lang)
        ketu_state = get_planet_state("কেতু", r_idx_k, True,
                                      p_sidereal_longitudes.get("ৰবি", 0), p_sidereal_longitudes["কেতু"], _pdf_lang)
        planets_data.append({"name": pnames.get("কেতু", "কেতু"), "name_asm": "কেতু", "name_en": "Ketu", "rasi": ketu_rasi, "rasi_idx": r_idx_k, "degree": ketu_deg,
                             "nakshatra": ketu_nak, "nak_idx": ketu_idx, "lord": ketu_lord, "state": ketu_state})
        planet_signs["কেতু"] = r_idx_k

        cusps, ascmc = swe.houses(jd, lat, lon, b'P')
        asc_sidereal = (ascmc[0] - ayanamsa) % 360
        p_sidereal_longitudes["লগ্ন"] = asc_sidereal
        asc_rasi_idx, asc_rasi, asc_deg = get_rasi_and_degree(asc_sidereal, lang=_pdf_lang)
        asc_rasi = get_rashi_name_i18n(asc_rasi_idx, _pdf_lang)
        asc_nak_idx, asc_nak, asc_nak_lord = get_nakshatra_details(asc_sidereal, lang=_pdf_lang)
        lagna_state = get_planet_state("লগ্ন", asc_rasi_idx, False,
                                       p_sidereal_longitudes.get("ৰবি", 0), asc_sidereal, _pdf_lang)
        planets_data.append({"name": pnames.get("লগ্ন", "লগ্ন"), "name_asm": "লগ্ন", "name_en": "Lagna", "rasi": asc_rasi, "rasi_idx": asc_rasi_idx, "degree": asc_deg,
                             "nakshatra": asc_nak, "nak_idx": asc_nak_idx, "lord": asc_nak_lord, "state": lagna_state})
        planet_signs["লগ্ন"] = asc_rasi_idx

        for p_name, p_lon in p_sidereal_longitudes.items():
            house_idx = (int(p_lon / 30) - asc_rasi_idx) % 12
            planet_houses[p_name] = house_idx

        moon_nak_idx = get_nakshatra_details(p_sidereal_longitudes["চন্দ্ৰ"])[0] + 1
        moon_rasi_idx = get_rasi_and_degree(p_sidereal_longitudes["চন্দ্ৰ"])[0]

        dasa_hierarchy = get_full_dasa_hierarchy(p_sidereal_longitudes["চন্দ্ৰ"], ist_time)
        dasa_hierarchy = localize_dasha_hierarchy(dasa_hierarchy, lang=get_current_language())
        dosha_results = get_complete_dosha_analysis(planet_houses, p_sidereal_longitudes, planet_signs=planet_signs, asc_rasi_idx=asc_rasi_idx)
        dosha_results = translate_dosha_result(dosha_results, get_current_language())

        lagna_lord = get_rashi_lord(asc_rasi_idx, lang=get_current_language())
        moon_rashi_lord = get_rashi_lord(moon_rasi_idx, lang=get_current_language())

        return jsonify({
            "success": True,
            "planets": planets_data,
            "planet_houses": planet_houses,
            "planet_signs": planet_signs,
            "asc_rasi": asc_rasi,
            "asc_rasi_idx": asc_rasi_idx,
            "moon_nak_name": get_nakshatra_name_i18n(moon_nak_idx - 1, get_current_language()),
            "moon_rasi": get_rashi_name_i18n(moon_rasi_idx, get_current_language()),
            "dosha_results": dosha_results,
            "dasa_data": dasa_hierarchy,
            "lagna_lord": lagna_lord,
            "moon_rashi_lord": moon_rashi_lord
        })
    except Exception as e:
        logger.error(f"API kundli calc error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/chat", methods=["GET"])
def chat_page():
    """Render the AI chat page."""
    # Get user's saved kundli data if logged in
    kundli_data = None
    if session.get('user_id'):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM saved_kundlis WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
            (session['user_id'],)
        ).fetchone()
        conn.close()
        if row:
            kundli_data = dict(row)

    return render_template("chat.html",
                           predefined_questions=PREDEFINED_QUESTIONS,
                           kundli_data=kundli_data,
                           user_features=get_user_features(session.get('user_id', 0)),
                           user_sub_info=get_user_sub_info(session.get('user_id', 0)))


@app.route("/api/chat", methods=["POST"])
def api_chat():
    """Handle AI chat requests with kundli context."""
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "Invalid request"}), 400

    question = data.get("question", "")
    name = data.get("name", "গ্ৰাহক")
    gender = data.get("gender", "male")

    # Get kundli data from request
    planets_data = data.get("planets", [])
    planet_houses = data.get("planet_houses", {})
    planet_signs = data.get("planet_signs", {})
    asc_rasi = data.get("asc_rasi", "")
    asc_rasi_idx = data.get("asc_rasi_idx", 0)
    moon_nak_name = data.get("moon_nak_name", "")
    moon_rasi = data.get("moon_rasi", "")
    dosha_results = data.get("dosha_results", [])
    dasa_data = data.get("dasa_data", [])
    lagna_lord = data.get("lagna_lord", "")
    moon_rashi_lord = data.get("moon_rashi_lord", "")

    if not question:
        return jsonify({"success": False, "message": "প্ৰশ্ন খালী"}), 400

    try:
        response = chat_with_ai(
            user_name=name,
            question=question,
            planets_data=planets_data,
            planet_houses=planet_houses,
            planet_signs=planet_signs,
            asc_rasi=asc_rasi,
            asc_rasi_idx=asc_rasi_idx,
            moon_nak_name=moon_nak_name,
            moon_rasi=moon_rasi,
            dosha_results=dosha_results,
            dasa_data=dasa_data,
            lagna_lord=lagna_lord,
            moon_rashi_lord=moon_rashi_lord,
            gender=gender
        )
        return jsonify({"success": True, "response": response})
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return jsonify({"success": False, "message": f"ত্ৰুটি: {str(e)}"}), 500


# ═══════════════════════════════════════════════════════════════
# KP AI CHAT ROUTES (6-Step Protocol + Gosar)
# ═══════════════════════════════════════════════════════════════

@app.route("/kp-chat", methods=["GET"])
def kp_chat_page():
    """Render the KP AI Chat page with 6-step protocol.

    Data source priority:
    1. URL query parameter `?use_form_data=1` → empty form (user must type)
    2. URL query parameter `?kundli_id=ID` → load that specific saved kundli
    3. No user_id OR session['kp_chat_use_form']=True → empty form (user types fresh)
    4. Otherwise → load latest saved kundli from DB
    """
    lang = get_current_language()
    kundli_data = None

    # If explicit URL params or session flag says "use form", start empty
    use_form = request.args.get('use_form_data') == '1' or \
               session.pop('kp_chat_use_form', False)
    kundli_id = request.args.get('kundli_id')

    if not use_form and kundli_id and session.get('user_id'):
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM saved_kundlis WHERE id = ? AND user_id = ?",
                (int(kundli_id), session['user_id'])
            ).fetchone()
            conn.close()
            if row:
                kundli_data = dict(row)
        except (ValueError, TypeError):
            pass
    elif not use_form and session.get('user_id'):
        # Load latest saved kundli from DB
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM saved_kundlis WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
                (session['user_id'],)
            ).fetchone()
            conn.close()
            if row:
                kundli_data = dict(row)
        except Exception:
            pass

    return render_template("kp_chat.html",
                           lang=lang,
                           kundli_data=kundli_data)


@app.route("/api/kp-chat", methods=["POST"])
def api_kp_chat():
    """API endpoint for KP AI Chat — runs 6-step protocol + Gosar + AI explanation."""
    from kp_chat_engine import kp_chat_predict, kp_chat_to_json
    from kp_engine import calculate_kp_chart

    data = request.get_json()
    if not data:
        return jsonify({"error": True, "message": "Invalid request"}), 400

    query = data.get("query", "").strip()
    if not query:
        return jsonify({"error": True, "message": "Please enter a query."}), 400

    lang = data.get("lang", get_current_language())
    name = data.get("name", "")
    gender = data.get("gender", "male")
    event_key = data.get("event_key") or None

    # ── Birth data source priority ──
    # 1. Request body (from form / sessionStorage) — use ONLY if explicitly provided
    # 2. If use_db=false is set, never load from DB
    # 3. Otherwise, optionally load from DB if user logged in AND no form data provided
    dob = data.get("dob", "")
    tob = data.get("tob", "")
    lat = data.get("lat")
    lon = data.get("lon")
    tz_offset = data.get("timezone")
    db_place = None
    db_name = name

    # Check if client wants fresh form data (no DB loading)
    use_db = data.get("use_db", None)
    has_form_data = bool(dob and tob)

    # Only load from DB if: user logged in AND no form data AND use_db not set to false
    if (use_db is None or use_db) and session.get('user_id') and not has_form_data:
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM saved_kundlis WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
                (session['user_id'],)
            ).fetchone()
            conn.close()
            if row:
                dob = row['dob']
                tob = row['tob']
                lat = float(row['lat'] or 26.1445)
                lon = float(row['lon'] or 91.7362)
                tz_offset = float(row['timezone'] or 5.5)
                if not name: db_name = row['name']
                db_place = row['place']
                logger.info(f"Loaded kundli from DB for user {session['user_id']}")
        except Exception as e:
            logger.warning(f"DB kundli load failed: {e}")

    # Default fallbacks if still missing
    if not dob or not tob:
        return jsonify({"error": True, "message": "Birth data missing. Please provide DOB, time, and place."}), 400
    if lat is None: lat = 26.1445
    if lon is None: lon = 91.7362
    if tz_offset is None: tz_offset = 5.5
    lat = float(lat)
    lon = float(lon)
    tz_offset = float(tz_offset)

    try:
        dt_parts = dob.split("-")
        tm_parts = tob.split(":")
        year, month, day = int(dt_parts[0]), int(dt_parts[1]), int(dt_parts[2])
        hour = int(tm_parts[0]) + int(tm_parts[1]) / 60.0

        # Calculate KP chart
        chart = calculate_kp_chart(
            year=year, month=month, day=day, hour=hour,
            lat=lat, lon=lon, tz_offset=tz_offset, lang=lang
        )

        # Run KP Chat prediction
        result = kp_chat_predict(
            chart=chart,
            query=query,
            lang=lang,
            user_name=name,
            gender=gender,
            event_key_override=event_key
        )

        # Add chart info for frontend display
        result["chart_info"] = {
            "asc_rasi": chart["ascendant"]["rasi_name"],
            "moon_rasi": chart["planets"]["Moon"]["rasi_name"],
            "moon_nak": chart["planets"]["Moon"]["nak_name"],
        }

        return jsonify(kp_chat_to_json(result))

    except Exception as e:
        logger.error(f"KP Chat error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({"error": True, "message": str(e)}), 500


# ═══════════════════════════════════════════
#  NUMEROLOGY (অংক জ্যোতিষ) ROUTES
# ═══════════════════════════════════════════

def get_admin_feature_toggles(category: str = None) -> dict:
    """Get admin feature toggles from DB. Returns {feature_key: is_enabled}."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        if category:
            rows = conn.execute(
                "SELECT feature_key, is_enabled FROM admin_feature_toggles WHERE category = ?",
                (category,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT feature_key, is_enabled FROM admin_feature_toggles"
            ).fetchall()
        return {r['feature_key']: bool(r['is_enabled']) for r in rows}
    except Exception:
        return {}
    finally:
        conn.close()


def set_admin_feature_toggle(feature_key: str, is_enabled: bool) -> bool:
    """Set an admin feature toggle."""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "UPDATE admin_feature_toggles SET is_enabled = ?, updated_at = CURRENT_TIMESTAMP WHERE feature_key = ?",
            (1 if is_enabled else 0, feature_key)
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()


@app.route("/numerology")
def numerology_page():
    """Numerology input form page (publicly indexable)."""
    user_id = session.get('user_id')
    if user_id and not check_feature_access(user_id, 'numerology'):
        return render_template('feature_locked.html', feature='numerology'), 403

    user_features = get_user_features(user_id) if user_id else None
    feature_defs = get_all_feature_definitions() if user_id else []
    admin_toggles = get_admin_feature_toggles('numerology')
    user_sub_info = get_user_sub_info(user_id) if user_id else None

    return render_template("numerology.html",
                           user_features=user_features,
                           feature_defs=feature_defs,
                           admin_toggles=admin_toggles,
                           user_name=session.get('user_name', ''),
                           user_sub_info=user_sub_info)


@app.route("/numerology/calculate", methods=["POST"])
def numerology_calculate():
    """Calculate numerology report."""
    if 'user_id' not in session:
        return jsonify({"success": False, "require_login": True, "message": "অংক জ্যোতিষ গণনা কৰিবলৈ প্ৰথমে লগইন কৰক।"}), 401
    if not check_feature_access(session['user_id'], 'numerology'):
        return jsonify({"success": False, "message": "অংক জ্যোতিষ ফিচাৰ আপোনাৰ বাবে উপলব্ধ নহয়।"}), 403

    name = request.form.get("name", "").strip()
    dob = request.form.get("dob", "").strip()
    gender = request.form.get("gender", "male").strip()

    if not name or not dob:
        return jsonify({"success": False, "message": "নাম আৰু জন্ম তাৰিখ আৱশ্যক।"}), 400

    try:
        report = get_full_numerology_report(name, dob, gender)

        # Save report to DB
        if session.get('user_id'):
            conn = sqlite3.connect(DB_PATH)
            try:
                conn.execute(
                    "INSERT INTO numerology_reports (user_id, name, dob, report_data) VALUES (?, ?, ?, ?)",
                    (session['user_id'], name, dob, json.dumps(report, ensure_ascii=False))
                )
                conn.commit()
            except Exception:
                pass
            finally:
                conn.close()

        # Get admin toggles
        admin_toggles = get_admin_feature_toggles('numerology')

        # Check pro features
        is_pro = check_feature_access(session['user_id'], 'numerology_varsha')
        has_pdf = check_feature_access(session['user_id'], 'numerology_pdf')

        return jsonify({
            "success": True,
            "report": report,
            "admin_toggles": admin_toggles,
            "is_pro": is_pro,
            "has_pdf": has_pdf
        })
    except Exception as e:
        logger.error(f"Numerology calc error: {e}")
        return jsonify({"success": False, "message": f"গণনা ত্ৰুটি: {str(e)}"}), 500


@app.route("/numerology/download-pdf", methods=["POST"])
@login_required
def numerology_download_pdf():
    """Generate and download numerology PDF report."""
    if not check_feature_access(session['user_id'], 'numerology_pdf'):
        return "<div style='padding:40px;font-family:Arial;text-align:center;'><h2 style='color:#c62828;'>🔒 প্ৰৱেশ নিষেধ</h2><p>PDF ডাউনলোড কৰিবলৈ প্ৰ' ভাৰ্চনলৈ আপগ্ৰেড কৰক।</p><a href='/numerology'>আকৌ চেষ্টা কৰক</a></div>"

    name = request.form.get("name", "").strip()
    dob = request.form.get("dob", "").strip()
    selected_sections = request.form.getlist("sections")

    if not name or not dob:
        return "<div style='padding:40px;font-family:Arial;text-align:center;'><h2 style='color:#c62828;'>ত্ৰুটি</h2><p>নাম আৰু জন্ম তাৰিখ আৱশ্যক।</p></div>"

    try:
        report = get_full_numerology_report(name, dob)
        astrologer_profile = get_astrologer_profile(session.get('user_id', 0))

        pdf_bytes = generate_numerology_pdf(report, selected_sections, astrologer_profile)

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Dhruvatara_AI_Numerology_{name.replace(" ", "_")}.pdf'
        )
    except Exception as e:
        logger.error(f"Numerology PDF error: {e}")
        return f"<div style='padding:40px;font-family:Arial;text-align:center;'><h2 style='color:#c62828;'>PDF নিৰ্মাণ ত্ৰুটি</h2><p>{str(e)}</p><a href='/numerology'>আকৌ চেষ্টা কৰক</a></div>"


@app.route("/numerology/chat")
def numerology_chat_page():
    """Numerology AI Chat page (publicly indexable)."""
    user_id = session.get('user_id')
    if user_id and not check_feature_access(user_id, 'numerology_chat'):
        return render_template('feature_locked.html', feature='numerology_chat'), 403

    return render_template("numerology_chat.html",
                           questions=NUMEROLOGY_QUESTIONS,
                           user_features=get_user_features(user_id) if user_id else None,
                           user_sub_info=get_user_sub_info(user_id) if user_id else None)


@app.route("/api/numerology/chat", methods=["POST"])
@login_required
def api_numerology_chat():
    """Handle numerology AI chat requests."""
    if not check_feature_access(session['user_id'], 'numerology_chat'):
        return jsonify({"success": False, "message": "AI চেট ফিচাৰ আপোনাৰ বাবে উপলব্ধ নহয়।"}), 403

    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "Invalid request"}), 400

    question = data.get("question", "")
    name = data.get("name", "")
    dob = data.get("dob", "")

    if not question:
        return jsonify({"success": False, "message": "প্ৰশ্ন খালী"}), 400

    if not name or not dob:
        return jsonify({"success": False, "message": "নাম আৰু জন্ম তাৰিখ আৱশ্যক।"}), 400

    try:
        report = get_full_numerology_report(name, dob)
        response = chat_numerology(name, question, report)
        return jsonify({"success": True, "response": response})
    except Exception as e:
        logger.error(f"Numerology chat error: {e}")
        return jsonify({"success": False, "message": f"ত্ৰুটি: {str(e)}"}), 500


# ─── Admin API: Numerology Feature Toggles ───

@app.route("/admin/api/numerology-toggles", methods=["GET"])
@admin_required
def admin_api_get_numerology_toggles():
    """API: Get all numerology admin feature toggles."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT * FROM admin_feature_toggles WHERE category = 'numerology' ORDER BY id"
        ).fetchall()
        return jsonify([dict(r) for r in rows])
    finally:
        conn.close()


@app.route("/admin/api/numerology-toggles", methods=["POST"])
@admin_required
def admin_api_set_numerology_toggle():
    """API: Set a numerology admin feature toggle."""
    data = request.get_json()
    feature_key = data.get("feature_key", "")
    is_enabled = data.get("is_enabled", True)

    if not feature_key:
        return jsonify({"success": False, "message": "Feature key required."}), 400

    success = set_admin_feature_toggle(feature_key, is_enabled)
    return jsonify({
        "success": success,
        "message": "ফিচাৰ টগল আপডেট কৰা হৈছে।" if success else "আপডেট বিফল।"
    })


# ═══════════════════════════════════════════
#  ASTROLOGER PROFILE ROUTES (Admin manages per-user astrologer details)
# ═══════════════════════════════════════════

def get_astrologer_profile(user_id: int) -> dict:
    """Get astrologer profile for a user. Falls back to admin (user_id=0) if not set."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM astrologer_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        if row:
            return dict(row)
        # Fallback to admin profile (user_id=0)
        row = conn.execute(
            "SELECT * FROM astrologer_profiles WHERE user_id = 0"
        ).fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


def save_astrologer_profile(user_id: int, data: dict) -> tuple:
    """Save or update astrologer profile for a user. Returns (success, message)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        existing = conn.execute(
            "SELECT id FROM astrologer_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        if existing:
            conn.execute('''
                UPDATE astrologer_profiles
                SET institution_name=?, astrologer_name=?, astrologer_bio=?,
                    address=?, mobile=?, updated_at=CURRENT_TIMESTAMP
                WHERE user_id=?
            ''', (
                data.get('institution_name', ''),
                data.get('astrologer_name', ''),
                data.get('astrologer_bio', ''),
                data.get('address', ''),
                data.get('mobile', ''),
                user_id
            ))
        else:
            conn.execute('''
                INSERT INTO astrologer_profiles (user_id, institution_name, astrologer_name, astrologer_bio, address, mobile)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                user_id,
                data.get('institution_name', ''),
                data.get('astrologer_name', ''),
                data.get('astrologer_bio', ''),
                data.get('address', ''),
                data.get('mobile', '')
            ))
        conn.commit()
        return True, "জ্যোতিষীৰ বিৱৰণ সফলভাৱে ছেভ কৰা হ'ল।"
    except Exception as e:
        return False, f"ছেভ কৰাত বিফল: {str(e)}"
    finally:
        conn.close()


@app.route("/admin/api/astrologer-profile/<int:user_id>", methods=["GET"])
@admin_required
def admin_api_get_astrologer_profile(user_id):
    """API: Get astrologer profile for a user."""
    profile = get_astrologer_profile(user_id)
    return jsonify({"success": True, "profile": profile})


@app.route("/admin/api/astrologer-profile/<int:user_id>", methods=["POST"])
@admin_required
def admin_api_save_astrologer_profile(user_id):
    """API: Save astrologer profile for a user."""
    data = request.get_json()
    success, message = save_astrologer_profile(user_id, data)
    return jsonify({"success": success, "message": message})


@app.route("/admin/api/astrologer-profile/admin", methods=["GET"])
@admin_required
def admin_api_get_admin_astrologer_profile():
    """API: Get admin's own astrologer profile (user_id=0)."""
    profile = get_astrologer_profile(0)
    return jsonify({"success": True, "profile": profile})


@app.route("/admin/api/astrologer-profile/admin", methods=["POST"])
@admin_required
def admin_api_save_admin_astrologer_profile():
    """API: Save admin's own astrologer profile (user_id=0)."""
    data = request.get_json()
    success, message = save_astrologer_profile(0, data)
    return jsonify({"success": success, "message": message})


# ═══════════════════════════════════════════════════════════════════════════════
# Matplotlib Kundli Chart Image Routes
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/api/chart-image", methods=["GET"])
def api_chart_image():
    """
    Generate a Kundli chart image using matplotlib.
    Query params:
        style: "bengali" (default), "north", "south", or "all"
        asc: ascendant rasi index (0-11, default 0)
        varga: which varga chart to use (default "D1")
        name, dob, tob, place, gender, lat, lon, timezone: for full calculation
    """
    style = request.args.get("style", "bengali")
    asc_str = request.args.get("asc", "0")
    # Allow explicit lang override (used by /kundli-view)
    lang = request.args.get("lang") or get_current_language()
    if lang not in ("as", "bn", "hi", "en"):
        lang = "as"

    try:
        ascendant_index = int(asc_str) % 12
    except (ValueError, TypeError):
        ascendant_index = 0
    
    # If full birth data is provided, calculate planet positions
    name = request.args.get("name", "")
    dob = request.args.get("dob", "")
    tob = request.args.get("tob", "")
    place = request.args.get("place", "")
    varga_code = request.args.get("varga", "D1")
    
    planet_data = {}
    title = ""
    
    if dob and tob:
        try:
            lat_str = request.args.get("lat", "")
            lon_str = request.args.get("lon", "")
            tz_str = request.args.get("timezone", "5.5")

            lat = float(lat_str) if lat_str else None
            lon = float(lon_str) if lon_str else None

            if (lat is None or lon is None) and place:
                coords = get_coordinates(place)
                if coords:
                    lat, lon = coords
                else:
                    lat, lon = 26.1445, 91.7362

            tz_offset = float(tz_str) if tz_str else 5.5

            # Parse date & time flexibly across YYYY-MM-DD / DD-MM-YYYY / HH:MM / HH:MM:SS
            dob_clean = dob.strip()
            tob_clean = tob.strip()
            dt_parsed = None
            for d_fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
                for t_fmt in ("%H:%M", "%H:%M:%S", "%I:%M %p"):
                    try:
                        dt_parsed = datetime.strptime(f"{dob_clean} {tob_clean}", f"{d_fmt} {t_fmt}")
                        break
                    except ValueError:
                        continue
                if dt_parsed:
                    break
            if not dt_parsed:
                raise ValueError(f"Unsupported date/time format: {dob} {tob}")

            ist_time = dt_parsed
            jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                            (ist_time.hour + ist_time.minute / 60.0) - tz_offset)
            
            swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
            ayanamsa = swe.get_ayanamsa(jd)
            
            planets_dict = {
                "ৰবি": swe.SUN, "চন্দ্ৰ": swe.MOON, "মংগল": swe.MARS,
                "বুধ": swe.MERCURY, "বৃহস্পতি": swe.JUPITER, "শুক্ৰ": swe.VENUS,
                "শনি": swe.SATURN, "ৰাহু": swe.MEAN_NODE
            }
            
            p_sidereal_longitudes = {}
            for p_name, p_id in planets_dict.items():
                pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
                p_sidereal_longitudes[p_name] = pos[0]
            p_sidereal_longitudes["কেতু"] = (p_sidereal_longitudes["ৰাহু"] + 180) % 360
            
            # Lagna
            cusps, ascmc = swe.houses(jd, lat, lon, b'P')
            asc_sidereal = (ascmc[0] - ayanamsa) % 360
            p_sidereal_longitudes["লগ্ন"] = asc_sidereal
            # Calculate divisional varga & its own divisional Lagna index
            varga_num = int(varga_code[1:]) if varga_code.startswith("D") else 1
            ascendant_index = calculate_varga(asc_sidereal, varga_num)
            for p_key, p_lon in p_sidereal_longitudes.items():
                v_idx = calculate_varga(p_lon, varga_num)
                if v_idx not in planet_data:
                    planet_data[v_idx] = []
                planet_data[v_idx].append(PLANET_SHORT.get(p_key, p_key[:2]))
            
            if name:
                title = f"{name} {get_text('result_title', lang)} ({varga_code})"
            else:
                title = f"{get_text('result_kundli_chart', lang)} ({varga_code})"
        except Exception as e:
            logger.error(f"Chart image calculation error: {e}")
            title = f"{get_text('result_kundli_chart', lang)} ({varga_code})"
    
    try:
        if style == "all":
            buf = draw_all_styles(ascendant_index=ascendant_index, planet_data=planet_data, lang=lang, title=title)
        else:
            buf = draw_kundli_chart(
                style=style,
                ascendant_index=ascendant_index,
                planet_data=planet_data,
                title=title,
                lang=lang
            )
        return send_file(buf, mimetype="image/png")
    except Exception as e:
        logger.error(f"Chart drawing error: {e}")
        return jsonify({"error": str(e)}), 500


# ═══════════════════════════════════════════════════════════════════════════════
#  JANMA KUNDALI / CUSPAL KUNDALI VIEW (multi-style, multi-language)
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/kundli-view", methods=["GET"])
def kundli_view():
    """
    Standalone viewer for Janma Kundali (D1) and Cuspal Kundali (Chalit).
    Supports all 3 chart styles (Bengali/East, North, South) and all 4 languages.
    """
    from prediction_i18n import (
        get_kundli_rashi_name_i18n, get_kundli_rashi_number_i18n
    )

    lang = request.args.get("lang", get_current_language())
    if lang not in ("as", "bn", "hi", "en"):
        lang = "as"

    style = request.args.get("style", "bengali")
    if style not in ("bengali", "north", "south", "all"):
        style = "bengali"

    chart_type = request.args.get("chart_type", "janma")
    if chart_type not in ("janma", "cuspal"):
        chart_type = "janma"

    # Read birth data from query string (passed in by the calling page)
    user_name = request.args.get("name", "")
    user_dob = request.args.get("dob", "")
    user_tob = request.args.get("tob", "")
    user_place = request.args.get("place", "")
    lat = request.args.get("lat", "26.1445")
    lon = request.args.get("lon", "91.7362")
    tz = request.args.get("tz", "5.5")

    # Try to compute ascendant rasi index from the dob/tob/lat/lon
    asc_rasi_index = 0
    asc_label = "—"
    try:
        from datetime import datetime as _dt
        ist_time = _dt.strptime(f"{user_dob} {user_tob}", "%Y-%m-%d %H:%M")
        jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                        (ist_time.hour + ist_time.minute / 60.0) - float(tz))
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)
        cusps, ascmc = swe.houses(jd, float(lat), float(lon), b'P')
        asc_sidereal = (ascmc[0] - ayanamsa) % 360
        asc_rasi_index = int(asc_sidereal / 30) % 12
        asc_label = f"{get_kundli_rashi_name_i18n(asc_rasi_index, lang)}"
    except Exception as e:
        logger.error(f"Kundli view ascendant calc error: {e}")

    # Style label for display
    style_labels = {
        "bengali": {"as": "বঙালী আৰ্হি", "bn": "বাংলা শৈলী", "hi": "बंगाली शैলी", "en": "Bengali Style"},
        "north":   {"as": "উত্তৰ ভাৰতীয়", "bn": "উত্তর ভারতীয়", "hi": "उत्तर भारतीय", "en": "North Indian"},
        "south":   {"as": "দক্ষিণ ভাৰতীয়", "bn": "দক্ষিণ ভারতীয়", "hi": "दक्षिण भारतीय", "en": "South Indian"},
        "all":     {"as": "সকলো আৰ্হি",   "bn": "সকলো শৈলী",   "hi": "सभी शैली",   "en": "All Styles"},
    }
    style_label = style_labels.get(style, style_labels["bengali"]).get(lang, style)

    varga_labels = {
        "as": {"D1": "ৰাশি (D1)", "D2": "হোৰা", "D3": "দ্ৰেক্কান", "D9": "নৱাংশ",
               "D10": "দশমাংশ", "D12": "দ্বাদশাংশ", "D30": "ত্ৰিংশাংশ", "D60": "ষষ্ট্যাংশ"},
        "bn": {"D1": "রাশি (D1)", "D2": "হোরা", "D3": "দ্রেক্কান", "D9": "নবমাংশ",
               "D10": "দশমাংশ", "D12": "দ্বাদশাংশ", "D30": "ত্রিংশাংশ", "D60": "ষষ্ট্যাংশ"},
        "hi": {"D1": "राशि (D1)", "D2": "होरा", "D3": "द्रेक्कण", "D9": "नवांश",
               "D10": "दशमांश", "D12": "द्वादशांश", "D30": "त्रिंशांश", "D60": "षष्ट्यांश"},
        "en": {"D1": "Rashi (D1)", "D2": "Hora", "D3": "Drekkana", "D9": "Navamsha",
               "D10": "Dashamsha", "D12": "Dwadashamsha", "D30": "Trimshamsha", "D60": "Shashtiamsha"},
    }
    varga_label = varga_labels.get(lang, varga_labels["en"]).get("D1", "D1")

    return render_template(
        "kundli_view.html",
        lang=lang,
        style=style,
        chart_type=chart_type,
        user_name=user_name,
        user_dob=user_dob,
        user_tob=user_tob,
        user_place=user_place,
        lat=lat,
        lon=lon,
        tz=tz,
        asc_rasi_index=asc_rasi_index,
        asc_label=asc_label,
        style_label=style_label,
        varga_label=varga_label,
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  যোটক মিলন / MARRIAGE MATCHING ROUTES (Jotok Milan)
# ═══════════════════════════════════════════════════════════════════════════════

@app.route("/jotok-milan")
def jotok_milan_page():
    """Marriage matching input form page."""
    user_features = get_user_features(session.get('user_id', 0))
    feature_defs = get_all_feature_definitions()
    return render_template("jotok_milan.html",
                           user_features=user_features,
                           feature_defs=feature_defs,
                           rashis=RASHIS,
                           nakshatras=NAKSHATRAS,
                           user_sub_info=get_user_sub_info(session.get('user_id', 0)))


@app.route("/jotok-milan/calculate", methods=["POST"])
def jotok_milan_calculate():
    """Calculate marriage matching (যোটক মিলন) result."""
    try:
        # Boy data - check for auto-calculated fields first, then fall back to manual
        boy_name = request.form.get("boy_name", "").strip()
        boy_rashi = request.form.get("boy_rashi_calc", "").strip() or request.form.get("boy_rashi", "").strip()
        boy_nakshatra = request.form.get("boy_nakshatra_calc", "").strip() or request.form.get("boy_nakshatra", "").strip()
        boy_charan = int(request.form.get("boy_charan_calc", "0") or request.form.get("boy_charan", "1"))
        boy_lagna = request.form.get("boy_lagna_calc", "").strip() or request.form.get("boy_lagna", "").strip()
        boy_mars_house = int(request.form.get("boy_mars_house_calc", "0") or request.form.get("boy_mars_house", "0"))

        # Girl data - check for auto-calculated fields first, then fall back to manual
        girl_name = request.form.get("girl_name", "").strip()
        girl_rashi = request.form.get("girl_rashi_calc", "").strip() or request.form.get("girl_rashi", "").strip()
        girl_nakshatra = request.form.get("girl_nakshatra_calc", "").strip() or request.form.get("girl_nakshatra", "").strip()
        girl_charan = int(request.form.get("girl_charan_calc", "0") or request.form.get("girl_charan", "1"))
        girl_lagna = request.form.get("girl_lagna_calc", "").strip() or request.form.get("girl_lagna", "").strip()
        girl_mars_house = int(request.form.get("girl_mars_house_calc", "0") or request.form.get("girl_mars_house", "0"))

        # Validate required fields
        if not boy_name or not girl_name:
            return render_template("jotok_milan.html",
                                   error="অনুগ্ৰহ কৰি পাত্ৰ আৰু পাত্ৰী উভয়ৰে নাম প্ৰদান কৰক।",
                                   rashis=RASHIS, nakshatras=NAKSHATRAS,
                                   user_features=get_user_features(session.get('user_id', 0)),
                                   feature_defs=get_all_feature_definitions())

        if not boy_rashi or not girl_rashi or not boy_nakshatra or not girl_nakshatra:
            return render_template("jotok_milan.html",
                                   error="অনুগ্ৰহ কৰি পাত্ৰ আৰু পাত্ৰী উভয়ৰে জন্মৰ সম্পূৰ্ণ তথ্য প্ৰদান কৰক। ৰাশি-নক্ষত্ৰ স্বয়ংক্ৰিয়ভাৱে গণনা কৰিবলৈ জন্ম তাৰিখ, সময়, আৰু স্থান দিয়ক।",
                                   rashis=RASHIS, nakshatras=NAKSHATRAS,
                                   user_features=get_user_features(session.get('user_id', 0)),
                                   feature_defs=get_all_feature_definitions())

        # Convert user inputs to Assamese for engine lookup
        from prediction_i18n import convert_nakshatra_to_asm, convert_rashi_to_asm
        user_lang = session.get('lang', 'as')
        boy_nakshatra_asm = convert_nakshatra_to_asm(boy_nakshatra, user_lang)
        girl_nakshatra_asm = convert_nakshatra_to_asm(girl_nakshatra, user_lang)
        boy_rashi_asm = convert_rashi_to_asm(boy_rashi, user_lang)
        girl_rashi_asm = convert_rashi_to_asm(girl_rashi, user_lang)

        boy_data = {
            "name": boy_name,
            "rashi": boy_rashi_asm,
            "nakshatra": boy_nakshatra_asm,
            "charan": boy_charan,
            "lagna": boy_lagna,
            "mars_house": boy_mars_house
        }

        girl_data = {
            "name": girl_name,
            "rashi": girl_rashi_asm,
            "nakshatra": girl_nakshatra_asm,
            "charan": girl_charan,
            "lagna": girl_lagna,
            "mars_house": girl_mars_house
        }

        # Calculate matching
        result = get_complete_jotok_milan(boy_data, girl_data)

        # Get subscription info for the result page
        user_subscription_name = "বিনামূলীয়া"
        user_subscription_id = 1
        all_subscriptions = []
        if session.get('user_id'):
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT s.name_asm, s.id FROM users u JOIN subscriptions s ON u.subscription_id = s.id WHERE u.id = ?",
                (session['user_id'],)
            ).fetchone()
            if row:
                user_subscription_name = row['name_asm']
                user_subscription_id = row['id']
            subs = conn.execute("SELECT * FROM subscriptions WHERE is_active = 1 ORDER BY id").fetchall()
            all_subscriptions = [dict(s) for s in subs]
            conn.close()

        # Check if user can download PDF (subscription_id > 1 = paid user)
        can_download_pdf = user_subscription_id > 1

        # Get i18n labels for Jotok Milan
        from prediction_i18n import get_jotok_labels, translate_jotok_result
        jotok_lang = session.get('lang', 'as')
        jotok_labels = get_jotok_labels(jotok_lang)
        
        # Translate engine result to target language
        translated_result = translate_jotok_result(result, jotok_lang)

        return render_template("jotok_milan_result.html",
                               result=translated_result,
                               boy=translated_result['boy'],
                               girl=translated_result['girl'],
                               get_koota_name_asm=get_koota_name_asm,
                               get_koota_icon=get_koota_icon,
                               jotok_labels=jotok_labels,
                               user_features=get_user_features(session.get('user_id', 0)),
                               user_subscription_name=user_subscription_name,
                               user_subscription_id=user_subscription_id,
                               all_subscriptions=all_subscriptions,
                               can_download_pdf=can_download_pdf,
                               user_sub_info=get_user_sub_info(session.get('user_id', 0)))

    except Exception as e:
        logger.error(f"Jotok Milan calculation error: {e}")
        logger.error(traceback.format_exc())
        return render_template("jotok_milan.html",
                               error=f"গণনা ত্ৰুটি: {str(e)}",
                               rashis=RASHIS, nakshatras=NAKSHATRAS,
                               user_features=get_user_features(session.get('user_id', 0)),
                               feature_defs=get_all_feature_definitions())


@app.route("/api/jotok-calc-planets", methods=["POST"])
def api_jotok_calc_planets():
    """API: Auto-calculate rashi, nakshatra, lagna, and mars house from DOB/Time/Place."""
    try:
        data = request.get_json()
        dob = data.get("dob", "")
        tob = data.get("tob", "")
        lat = float(data.get("lat", 26.1445))
        lon = float(data.get("lon", 91.7362))

        if not dob or not tob:
            return jsonify({"error": "জন্ম তাৰিখ আৰু সময় আৱশ্যক।"}), 400

        # Use IST (UTC+5:30) as default for India
        tz_offset = 5.5

        ist_time = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        jd = swe.julday(ist_time.year, ist_time.month, ist_time.day,
                        (ist_time.hour + ist_time.minute / 60.0) - tz_offset)

        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)

        # Moon position → Rashi & Nakshatra
        moon_pos, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
        moon_lon = moon_pos[0]
        rasi_idx, rasi_name, rasi_deg = get_rasi_and_degree(moon_lon)
        nak_idx, nak_name, nak_lord = get_nakshatra_details(moon_lon)

        # Charan/Pada (1-4) based on degree within nakshatra
        # Each nakshatra spans 13°20' = 13.3333°, each charan = 3°20' = 3.3333°
        deg_in_nak = moon_lon % 13.333333
        charan = int(deg_in_nak / 3.333333) + 1  # 1-4

        # Lagna (Ascendant)
        cusps, ascmc = swe.houses(jd, lat, lon, b'P')
        asc_sidereal = (ascmc[0] - ayanamsa) % 360
        asc_rasi_idx, asc_rasi, asc_deg = get_rasi_and_degree(asc_sidereal)

        # Mars position → House
        mars_pos, _ = swe.calc_ut(jd, swe.MARS, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
        mars_lon = mars_pos[0]
        mars_house = (int(mars_lon / 30) - asc_rasi_idx) % 12 + 1  # 1-indexed

        # Check if Mangalik
        mangalik = mars_house in [1, 4, 7, 8, 12]

        return jsonify({
            "rashi": rasi_name,
            "nakshatra": nak_name,
            "charan": charan,
            "lagna": asc_rasi,
            "mars_house": mars_house,
            "mangalik": mangalik
        })

    except Exception as e:
        logger.error(f"Jotok planet calc error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({"error": f"গণনা ত্ৰুটি: {str(e)}"}), 500


@app.route("/jotok-milan/download-pdf", methods=["POST"])
def jotok_milan_download_pdf():
    """Generate and download Jotok Milan PDF report."""
    try:
        # Boy data
        boy_name = request.form.get("boy_name", "").strip()
        boy_rashi = request.form.get("boy_rashi_calc", "").strip() or request.form.get("boy_rashi", "").strip()
        boy_nakshatra = request.form.get("boy_nakshatra_calc", "").strip() or request.form.get("boy_nakshatra", "").strip()
        boy_charan = int(request.form.get("boy_charan_calc", "0") or request.form.get("boy_charan", "1"))
        boy_lagna = request.form.get("boy_lagna_calc", "").strip() or request.form.get("boy_lagna", "").strip()
        boy_mars_house = int(request.form.get("boy_mars_house_calc", "0") or request.form.get("boy_mars_house", "0"))

        # Girl data
        girl_name = request.form.get("girl_name", "").strip()
        girl_rashi = request.form.get("girl_rashi_calc", "").strip() or request.form.get("girl_rashi", "").strip()
        girl_nakshatra = request.form.get("girl_nakshatra_calc", "").strip() or request.form.get("girl_nakshatra", "").strip()
        girl_charan = int(request.form.get("girl_charan_calc", "0") or request.form.get("girl_charan", "1"))
        girl_lagna = request.form.get("girl_lagna_calc", "").strip() or request.form.get("girl_lagna", "").strip()
        girl_mars_house = int(request.form.get("girl_mars_house_calc", "0") or request.form.get("girl_mars_house", "0"))

        # Convert user inputs to Assamese for engine lookup
        from prediction_i18n import convert_nakshatra_to_asm, convert_rashi_to_asm
        user_lang = session.get('lang', 'as')
        boy_nakshatra_asm = convert_nakshatra_to_asm(boy_nakshatra, user_lang)
        girl_nakshatra_asm = convert_nakshatra_to_asm(girl_nakshatra, user_lang)
        boy_rashi_asm = convert_rashi_to_asm(boy_rashi, user_lang)
        girl_rashi_asm = convert_rashi_to_asm(girl_rashi, user_lang)

        boy_data = {
            "name": boy_name, "rashi": boy_rashi_asm, "nakshatra": boy_nakshatra_asm,
            "charan": boy_charan, "lagna": boy_lagna, "mars_house": boy_mars_house
        }
        girl_data = {
            "name": girl_name, "rashi": girl_rashi_asm, "nakshatra": girl_nakshatra_asm,
            "charan": girl_charan, "lagna": girl_lagna, "mars_house": girl_mars_house
        }

        # Calculate matching
        result = get_complete_jotok_milan(boy_data, girl_data)

        # Get astrologer profile (user's profile first, fallback to admin)
        user_id = session.get('user_id', 0)
        astrologer_profile = get_astrologer_profile(user_id)

        # Generate PDF
        lang = session.get('lang', 'as')
        pdf_bytes = generate_jotok_milan_pdf(result, boy_data, girl_data, astrologer_profile, lang=lang)

        # Create filename
        filename = f"Jotok_Milan_{boy_name}_{girl_name}.pdf".replace(" ", "_")

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )

    except Exception as e:
        logger.error(f"Jotok Milan PDF error: {e}")
        logger.error(traceback.format_exc())
        return f"<div style='padding:40px;text-align:center;font-family:sans-serif;'><h2 style='color:#C62828;'>PDF নিৰ্মাণ ত্ৰুটি</h2><p>{str(e)}</p><a href='/jotok-milan'>আকৌ চেষ্টা কৰক</a></div>", 500


# ═══════════════════════════════════════════════════════════════
# KP ASTROLOGY ROUTES
# ═══════════════════════════════════════════════════════════════

@app.route("/kp-astrology", methods=["GET", "POST"])
def kp_astrology():
    """KP Astrology calculation and result page."""
    from kp_engine import (
        calculate_kp_chart, get_ruling_planets, get_julian_day,
        PLANET_NAMES_I18N, RASI_NAMES_I18N, NAKSHATRA_NAMES_I18N
    )
    from kp_prediction_engine import analyze_chart

    lang = get_current_language()

    if request.method == "GET":
        # Show the input form
        places = get_locations()
        return render_template("kp_result.html",
            lang=lang, user_name="", user_dob="", user_tob="", user_place="",
            lat=26.14, lon=91.74, tz_offset=5.5,
            ayanamsa=0, asc_info={}, dasha_data={"birth_data": {}},
            planets={}, cusps=[], kp_significators={"by_planet": {}},
            predictions={}, ruling_planets={},
            planet_order=[], event_keys=[], rasi_names=[],
            user_dob_raw="", show_results=False,
            places=places, timezones=get_all_timezones())

    # POST: Calculate KP chart
    name = request.form.get("name", "")
    dob = request.form.get("dob", "")
    tob = request.form.get("tob", "")
    place = request.form.get("place", "")

    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

    try:
        lat = float(lat_str) if lat_str else None
        lon = float(lon_str) if lon_str else None
    except (ValueError, TypeError):
        lat, lon = None, None

    if lat is None or lon is None:
        if place:
            coords = get_coordinates(place)
            if coords:
                lat, lon = coords
            else:
                lat, lon = 26.1445, 91.7362
        else:
            lat, lon = 26.1445, 91.7362

    try:
        tz_offset = float(tz_str)
    except (ValueError, TypeError):
        tz_offset = 5.5

    try:
        # Parse birth time
        dt_parts = dob.split("-")
        tm_parts = tob.split(":")
        year, month, day = int(dt_parts[0]), int(dt_parts[1]), int(dt_parts[2])
        hour = int(tm_parts[0]) + int(tm_parts[1]) / 60.0

        # Read True/Mean Node preference (default = Mean Node = standard KP)
        use_true_node = request.form.get("use_true_node", "").lower() in ("1", "true", "on", "yes")

        # Calculate KP chart
        chart = calculate_kp_chart(
            year=year, month=month, day=day, hour=hour,
            lat=lat, lon=lon, tz_offset=tz_offset, lang=lang,
            use_true_node=use_true_node
        )

        # Get ruling planets
        jd = get_julian_day(year, month, day, hour, tz_offset)
        rp = get_ruling_planets(jd, lat, lon, lang)
        chart['_ruling_planets'] = rp

        # Run prediction analysis
        analysis = analyze_chart(chart, lang)

        # Prepare template data
        planet_order = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter',
                        'Venus', 'Saturn', 'Rahu', 'Ketu']
        event_keys = [
            'marriage', 'love_affair', 'divorce', 'childbirth',
            'job_promotion', 'transfer', 'job_loss', 'business_success',
            'financial_gain', 'money_loss', 'buy_property', 'sell_property',
            'foreign_travel', 'settle_abroad', 'sickness', 'cure_recovery', 'litigation'
        ]

        # Add verdict_key and confidence_key for CSS classes
        for ek, pred in analysis['predictions'].items():
            v = pred.get('verdict', '').lower()
            if 'promised' in v or 'সম্ভৱ' in v or 'সম্ভব' in v or 'संभव' in v:
                pred['verdict_key'] = 'promised'
            elif 'likely' in v or 'প্ৰবল' in v or 'प्रबल' in v:
                pred['verdict_key'] = 'likely'
            elif 'delayed' in v or 'বিলম্বিত' in v or 'विलंबित' in v:
                pred['verdict_key'] = 'delayed'
            elif 'denied' in v or 'অস্বীকৃত' in v or 'अस्वीकृत' in v:
                pred['verdict_key'] = 'denied'
            else:
                pred['verdict_key'] = 'mixed'

            c = pred.get('confidence', '').lower()
            if 'high' in c or 'উচ্চ' in c or 'उच्च' in c:
                pred['confidence_key'] = 'high'
            elif 'medium' in c or 'মধ্যম' in c or 'मध्यम' in c:
                pred['confidence_key'] = 'medium'
            else:
                pred['confidence_key'] = 'low'

        rasi_names = RASI_NAMES_I18N.get(lang, RASI_NAMES_I18N['en'])

        return render_template("kp_result.html",
            lang=lang,
            user_name=name, user_dob=dob, user_tob=tob, user_place=place,
            lat=lat, lon=lon, tz_offset=tz_offset,
            ayanamsa=round(chart['ayanamsa'], 4),
            node_type=chart.get('node_type', 'Mean Node (Rahu)'),
            use_true_node=chart.get('use_true_node', False),
            asc_info=chart['ascendant'],
            dasha_data=chart['dasha'],
            planets=chart['planets'],
            cusps=chart['cusps'],
            kp_significators=chart['kp_significators'],
            predictions=analysis['predictions'],
            ruling_planets=rp,
            planet_order=planet_order,
            event_keys=event_keys,
            rasi_names=rasi_names,
            user_dob_raw=dob,
            show_results=True,
            places=get_locations(),
            timezones=get_all_timezones())

    except Exception as e:
        logger.error(f"KP Astrology error: {e}")
        logger.error(traceback.format_exc())
        flash(f"Error: {str(e)}", "error")
        places = get_locations()
        return render_template("kp_result.html",
            lang=lang, user_name=name, user_dob=dob, user_tob=tob,
            user_place=place, lat=lat, lon=lon, tz_offset=tz_offset,
            ayanamsa=0, asc_info={}, dasha_data={"birth_data": {}},
            planets={}, cusps=[], kp_significators={"by_planet": {}},
            predictions={}, ruling_planets={},
            planet_order=[], event_keys=[], rasi_names=[],
            user_dob_raw=dob, show_results=False,
            places=places, timezones=get_all_timezones())


def _kp_compute_chart_from_request():
    """Extract form fields, compute chart + analysis. Returns (chart, analysis, params, error)."""
    from kp_engine import (
        calculate_kp_chart, get_ruling_planets, get_julian_day
    )
    from kp_prediction_engine import analyze_chart

    name = request.form.get("name", "")
    dob = request.form.get("dob", "")
    tob = request.form.get("tob", "")
    place = request.form.get("place", "")
    lang = request.form.get("lang", get_current_language())

    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

    try:
        lat = float(lat_str) if lat_str else 26.1445
        lon = float(lon_str) if lon_str else 91.7362
    except (ValueError, TypeError):
        lat, lon = 26.1445, 91.7362

    try:
        tz_offset = float(tz_str)
    except (ValueError, TypeError):
        tz_offset = 5.5

    try:
        dt_parts = dob.split("-")
        tm_parts = tob.split(":")
        year, month, day = int(dt_parts[0]), int(dt_parts[1]), int(dt_parts[2])
        hour = int(tm_parts[0]) + int(tm_parts[1]) / 60.0

        chart = calculate_kp_chart(
            year=year, month=month, day=day, hour=hour,
            lat=lat, lon=lon, tz_offset=tz_offset, lang=lang
        )

        jd = get_julian_day(year, month, day, hour, tz_offset)
        rp = get_ruling_planets(jd, lat, lon, lang)
        chart['_ruling_planets'] = rp

        analysis = analyze_chart(chart, lang)

        return chart, analysis, dict(
            name=name, dob=dob, tob=tob, place=place,
            lat=lat, lon=lon, tz_offset=tz_offset, lang=lang
        ), None
    except Exception as e:
        logger.error(f"KP compute error: {e}")
        logger.error(traceback.format_exc())
        return None, None, None, str(e)


def _kp_send_pdf(pdf_bytes: bytes, name: str, mode: str) -> Response:
    """Return a Flask response with PDF as attachment."""
    safe = name.replace(" ", "_") or "report"
    label_map = {
        'none': 'Natal', '3level': '3Level', '4level': '4Level', 'custom': 'Custom',
    }
    label = label_map.get(mode, mode)
    filename = f"KP_{label}_{safe}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename
    )


@app.route("/kp-download-pdf", methods=["POST"])
def kp_download_pdf():
    """Generate and download KP Astrology PDF (default 4-level mode)."""
    from kp_pdf_generator import generate_kp_pdf

    chart, analysis, params, err = _kp_compute_chart_from_request()
    if err:
        return f"PDF generation error: {err}", 500

    pdf_bytes = generate_kp_pdf(
        chart, analysis,
        params['name'], params['dob'], params['tob'], params['place'],
        params['lat'], params['lon'], params['tz_offset'], params['lang'],
        dasha_mode='4level',
    )
    return _kp_send_pdf(pdf_bytes, params['name'], '4level')


@app.route("/kp-download-pdf-natal", methods=["POST"])
def kp_download_pdf_natal():
    """PDF mode 1: Natal chart only (no dasha section)."""
    from kp_pdf_generator import generate_kp_pdf
    chart, analysis, params, err = _kp_compute_chart_from_request()
    if err:
        return f"PDF generation error: {err}", 500
    pdf_bytes = generate_kp_pdf(
        chart, analysis,
        params['name'], params['dob'], params['tob'], params['place'],
        params['lat'], params['lon'], params['tz_offset'], params['lang'],
        dasha_mode='none',
    )
    return _kp_send_pdf(pdf_bytes, params['name'], 'none')


@app.route("/kp-download-pdf-3level", methods=["POST"])
def kp_download_pdf_3level():
    """PDF mode 2: Natal + Mahadasha + Antardasha + Pratyantardasha (no Sookshma)."""
    from kp_pdf_generator import generate_kp_pdf
    chart, analysis, params, err = _kp_compute_chart_from_request()
    if err:
        return f"PDF generation error: {err}", 500
    pdf_bytes = generate_kp_pdf(
        chart, analysis,
        params['name'], params['dob'], params['tob'], params['place'],
        params['lat'], params['lon'], params['tz_offset'], params['lang'],
        dasha_mode='3level',
    )
    return _kp_send_pdf(pdf_bytes, params['name'], '3level')


@app.route("/kp-download-pdf-custom", methods=["POST"])
def kp_download_pdf_custom():
    """PDF mode 4: User-selected sections via form field 'sections' (comma-separated)."""
    from kp_pdf_generator import (
        generate_kp_pdf, SECTION_COVER, SECTION_INFO, SECTION_PLANETS,
        SECTION_CUSPS, SECTION_SIGNIFICATORS, SECTION_PREDICTIONS,
        SECTION_RULING, SECTION_DASHA_3, SECTION_DASHA_4, ALL_SECTIONS,
    )
    chart, analysis, params, err = _kp_compute_chart_from_request()
    if err:
        return f"PDF generation error: {err}", 500

    # Parse sections from form (comma-separated)
    valid_sections = set(ALL_SECTIONS)
    raw = request.form.get("sections", "")
    selected = set()
    for s in raw.split(","):
        s = s.strip()
        if s in valid_sections:
            selected.add(s)

    # If nothing selected, default to all
    if not selected:
        selected = set(ALL_SECTIONS)

    pdf_bytes = generate_kp_pdf(
        chart, analysis,
        params['name'], params['dob'], params['tob'], params['place'],
        params['lat'], params['lon'], params['tz_offset'], params['lang'],
        dasha_mode='custom',
        sections=selected,
    )
    return _kp_send_pdf(pdf_bytes, params['name'], 'custom')


# ═══════════════════════════════════════════════════════════════
# KP QUERY PREDICTION ROUTE (6-Step Protocol)
# ═══════════════════════════════════════════════════════════════

@app.route("/kp-predict-query", methods=["POST"])
def kp_predict_query():
    """Run the 6-step KP protocol on a user query and return JSON."""
    from kp_prediction_engine import predict_query
    from kp_engine import calculate_kp_chart, get_ruling_planets, get_julian_day

    query = request.form.get("query", "").strip()
    if not query:
        return jsonify({"error": True, "message": "Please enter a query."}), 400

    lang = request.form.get("lang", get_current_language())
    name = request.form.get("name", "")
    dob = request.form.get("dob", "")
    tob = request.form.get("tob", "")
    place = request.form.get("place", "")

    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

    try:
        lat = float(lat_str) if lat_str else 26.1445
        lon = float(lon_str) if lon_str else 91.7362
    except (ValueError, TypeError):
        lat, lon = 26.1445, 91.7362

    try:
        tz_offset = float(tz_str)
    except (ValueError, TypeError):
        tz_offset = 5.5

    try:
        dt_parts = dob.split("-")
        tm_parts = tob.split(":")
        year, month, day = int(dt_parts[0]), int(dt_parts[1]), int(dt_parts[2])
        hour = int(tm_parts[0]) + int(tm_parts[1]) / 60.0

        chart = calculate_kp_chart(
            year=year, month=month, day=day, hour=hour,
            lat=lat, lon=lon, tz_offset=tz_offset, lang=lang
        )

        jd = get_julian_day(year, month, day, hour, tz_offset)
        rp = get_ruling_planets(jd, lat, lon, lang)
        chart['_ruling_planets'] = rp

        result = predict_query(chart, query, lang)
        return jsonify(result)

    except Exception as e:
        logger.error(f"KP query prediction error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({"error": True, "message": str(e)}), 500


# ═══════════════════════════════════════════════════════════════
# MARRIAGE TIMING ROUTE (বিবাহৰ সময় নিৰ্ণয়)
# ═══════════════════════════════════════════════════════════════

@app.route("/marriage-timing", methods=["GET", "POST"])
def marriage_timing():
    """বিবাহৰ সময় নিৰ্ণয় — KP বিশেষ নিয়ম অনুসৰি (Marriage Timing Engine)."""
    from marriage_timing_engine import find_marriage_timing_windows, marriage_timing_to_json
    from kp_engine import calculate_kp_chart

    lang = get_current_language()

    if request.method == "GET":
        places = get_locations()
        return render_template("marriage_timing.html",
            lang=lang, show_results=False,
            places=places, timezones=get_all_timezones(),
            result={})

    # POST: Calculate marriage timing
    name = request.form.get("name", "")
    dob = request.form.get("dob", "")
    tob = request.form.get("tob", "")
    place = request.form.get("place", "")

    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

    try:
        lat = float(lat_str) if lat_str else 26.1445
        lon = float(lon_str) if lon_str else 91.7362
    except (ValueError, TypeError):
        lat, lon = 26.1445, 91.7362

    try:
        tz_offset = float(tz_str)
    except (ValueError, TypeError):
        tz_offset = 5.5

    try:
        dt_parts = dob.split("-")
        tm_parts = tob.split(":")
        year, month, day = int(dt_parts[0]), int(dt_parts[1]), int(dt_parts[2])
        hour = int(tm_parts[0]) + int(tm_parts[1]) / 60.0

        # Calculate KP chart
        chart = calculate_kp_chart(
            year=year, month=month, day=day, hour=hour,
            lat=lat, lon=lon, tz_offset=tz_offset, lang=lang
        )

        # Run marriage timing engine
        result = find_marriage_timing_windows(chart, lang, min_age=18)

        places = get_locations()
        return render_template("marriage_timing.html",
            lang=lang, show_results=True,
            user_name=name, user_dob=dob, user_tob=tob, user_place=place,
            lat=lat, lon=lon, tz_offset=tz_offset,
            places=places, timezones=get_all_timezones(),
            result=result)

    except Exception as e:
        logger.error(f"Marriage timing error: {e}")
        logger.error(traceback.format_exc())
        places = get_locations()
        return render_template("marriage_timing.html",
            lang=lang, show_results=True,
            error=str(e),
            places=places, timezones=get_all_timezones(),
            result={})


@app.route("/api/marriage-timing", methods=["POST"])
def api_marriage_timing():
    """API endpoint for marriage timing — returns JSON."""
    from marriage_timing_engine import find_marriage_timing_windows, marriage_timing_to_json
    from kp_engine import calculate_kp_chart

    lang = request.form.get("lang", get_current_language())
    dob = request.form.get("dob", "")
    tob = request.form.get("tob", "")
    lat_str = request.form.get("lat", "")
    lon_str = request.form.get("lon", "")
    tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

    try:
        lat = float(lat_str) if lat_str else 26.1445
        lon = float(lon_str) if lon_str else 91.7362
    except (ValueError, TypeError):
        lat, lon = 26.1445, 91.7362

    try:
        tz_offset = float(tz_str)
    except (ValueError, TypeError):
        tz_offset = 5.5

    try:
        dt_parts = dob.split("-")
        tm_parts = tob.split(":")
        year, month, day = int(dt_parts[0]), int(dt_parts[1]), int(dt_parts[2])
        hour = int(tm_parts[0]) + int(tm_parts[1]) / 60.0

        chart = calculate_kp_chart(
            year=year, month=month, day=day, hour=hour,
            lat=lat, lon=lon, tz_offset=tz_offset, lang=lang
        )

        result = find_marriage_timing_windows(chart, lang, min_age=18)
        return jsonify(marriage_timing_to_json(result))

    except Exception as e:
        logger.error(f"API marriage timing error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({"error": True, "message": str(e)}), 500


# ═══════════════════════════════════════════════════════════════
# KP HORARY (PRASHNA) ROUTE
# ═══════════════════════════════════════════════════════════════

@app.route("/kp-horary", methods=["GET", "POST"])
def kp_horary():
    """KP Horary (Prashna Kundali) calculation and result page."""
    from kp_horary_engine import (
        calculate_horary_chart, get_horary_significator_summary,
        get_horary_ruling_planets, get_horary_label,
        KP_249_TOTAL, get_sub_division_by_number,
    )

    lang = get_current_language()

    if request.method == "GET":
        places = get_locations()
        return render_template("kp_horary.html",
            lang=lang, show_results=False,
            places=places, timezones=get_all_timezones(),
            max_seed=KP_249_TOTAL,
            chart={}, horary_sigs={}, horary_rp={})

    # POST: Calculate horary chart
    try:
        seed_str = request.form.get("seed_number", "1")
        seed_number = int(seed_str)

        dob = request.form.get("dob", "")
        tob = request.form.get("tob", "")
        place = request.form.get("place", "")

        lat_str = request.form.get("lat", "")
        lon_str = request.form.get("lon", "")
        tz_str = request.form.get("timezone") or request.form.get("tz_offset") or "5.5"

        try:
            lat = float(lat_str) if lat_str else 26.1445
            lon = float(lon_str) if lon_str else 91.7362
        except (ValueError, TypeError):
            lat, lon = 26.1445, 91.7362

        try:
            tz_offset = float(tz_str)
        except (ValueError, TypeError):
            tz_offset = 5.5

        dt_parts = dob.split("-")
        tm_parts = tob.split(":")
        year, month, day = int(dt_parts[0]), int(dt_parts[1]), int(dt_parts[2])
        hour = int(tm_parts[0]) + int(tm_parts[1]) / 60.0

        # Read True/Mean Node preference (default = Mean Node = standard KP)
        use_true_node = request.form.get("use_true_node", "").lower() in ("1", "true", "on", "yes")

        chart = calculate_horary_chart(
            seed_number=seed_number,
            year=year, month=month, day=day, hour=hour,
            lat=lat, lon=lon, tz_offset=tz_offset, lang=lang,
            use_true_node=use_true_node
        )

        horary_sigs = get_horary_significator_summary(chart)
        horary_rp = get_horary_ruling_planets(chart, lang)

        planet_order = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter',
                        'Venus', 'Saturn', 'Rahu', 'Ketu']

        return render_template("kp_horary.html",
            lang=lang, show_results=True,
            places=get_locations(), timezones=get_all_timezones(),
            max_seed=KP_249_TOTAL,
            chart=chart, horary_sigs=horary_sigs, horary_rp=horary_rp,
            planet_order=planet_order,
            seed_number=seed_number, dob=dob, tob=tob, place=place,
            lat=lat, lon=lon, tz_offset=tz_offset,
            use_true_node=chart.get('use_true_node', False))

    except Exception as e:
        logger.error(f"KP Horary error: {e}")
        logger.error(traceback.format_exc())
        flash(f"Error: {str(e)}", "error")
        places = get_locations()
        return render_template("kp_horary.html",
            lang=lang, show_results=False,
            places=places, timezones=get_all_timezones(),
            max_seed=KP_249_TOTAL,
            chart={}, horary_sigs={}, horary_rp={})


# ═══════════════════════════════════════════════════════════════
# KP BIRTH TIME RECTIFICATION (BTR) ROUTE
# ═══════════════════════════════════════════════════════════════

@app.route("/kp-btr", methods=["GET", "POST"])
def kp_btr():
    """KP Birth Time Rectification using Ruling Planets method."""
    from kp_btr_engine import (
        rectify_birth_time, get_btr_label, MAX_SCORE
    )

    lang = get_current_language()

    if request.method == "GET":
        places = get_locations()
        return render_template("kp_btr.html",
            lang=lang, show_results=False,
            places=places, timezones=get_all_timezones(),
            result={}, max_score=MAX_SCORE)

    # POST: Run BTR
    try:
        # Proposed birth data
        prop_dob = request.form.get("prop_dob", "")
        prop_tob = request.form.get("prop_tob", "")
        prop_place = request.form.get("prop_place", "")

        # Rectification data
        rect_dob = request.form.get("rect_dob", "")
        rect_tob = request.form.get("rect_tob", "")
        rect_place = request.form.get("rect_place", "")

        # Coordinates
        prop_lat_str = request.form.get("prop_lat", "26.1445")
        prop_lon_str = request.form.get("prop_lon", "91.7362")
        prop_tz_str = request.form.get("prop_tz", "5.5")

        rect_lat_str = request.form.get("rect_lat", "26.1445")
        rect_lon_str = request.form.get("rect_lon", "91.7362")
        rect_tz_str = request.form.get("rect_tz", "5.5")

        try:
            prop_lat = float(prop_lat_str)
            prop_lon = float(prop_lon_str)
            prop_tz = float(prop_tz_str)
            rect_lat = float(rect_lat_str)
            rect_lon = float(rect_lon_str)
            rect_tz = float(rect_tz_str)
        except (ValueError, TypeError):
            prop_lat = prop_lon = rect_lat = rect_lon = 26.1445
            prop_tz = rect_tz = 5.5

        # Parse proposed birth date/time
        p_dt = prop_dob.split("-")
        p_tm = prop_tob.split(":")
        prop_year, prop_month, prop_day = int(p_dt[0]), int(p_dt[1]), int(p_dt[2])
        prop_hour = int(p_tm[0]) + int(p_tm[1]) / 60.0

        # Parse rectification date/time
        r_dt = rect_dob.split("-")
        r_tm = rect_tob.split(":")
        rect_year, rect_month, rect_day = int(r_dt[0]), int(r_dt[1]), int(r_dt[2])
        rect_hour = int(r_tm[0]) + int(r_tm[1]) / 60.0

        # Run BTR
        result = rectify_birth_time(
            proposed_year=prop_year, proposed_month=prop_month,
            proposed_day=prop_day, proposed_hour=prop_hour,
            proposed_lat=prop_lat, proposed_lon=prop_lon,
            proposed_tz=prop_tz,
            rect_year=rect_year, rect_month=rect_month,
            rect_day=rect_day, rect_hour=rect_hour,
            rect_lat=rect_lat, rect_lon=rect_lon,
            rect_tz=rect_tz,
            scan_range_minutes=30, scan_step_seconds=10,
            lang=lang
        )

        return render_template("kp_btr.html",
            lang=lang, show_results=True,
            places=get_locations(), timezones=get_all_timezones(),
            result=result, max_score=MAX_SCORE,
            prop_dob=prop_dob, prop_tob=prop_tob, prop_place=prop_place,
            rect_dob=rect_dob, rect_tob=rect_tob, rect_place=rect_place)

    except Exception as e:
        logger.error(f"KP BTR error: {e}")
        logger.error(traceback.format_exc())
        flash(f"Error: {str(e)}", "error")
        places = get_locations()
        return render_template("kp_btr.html",
            lang=lang, show_results=False,
            places=places, timezones=get_all_timezones(),
            result={}, max_score=MAX_SCORE)


# ═══════════════════════════════════════════════════════════════
# KP TRANSIT-DASHA EVENT TIMING ROUTE
# ═══════════════════════════════════════════════════════════════

@app.route("/kp-event-timing", methods=["GET", "POST"])
def kp_event_timing():
    """KP DBAS + Transit synchronization for event timing prediction."""
    from kp_transit_timing_engine import (
        calculate_event_windows, EVENT_HOUSES, EVENT_LABELS_I18N
    )
    from kp_engine import calculate_kp_chart

    lang = get_current_language()
    event_labels = EVENT_LABELS_I18N.get(lang, EVENT_LABELS_I18N["en"])

    if request.method == "GET":
        places = get_locations()
        return render_template("kp_event_timing.html",
            lang=lang, show_results=False,
            places=places, timezones=get_all_timezones(),
            event_list=list(EVENT_HOUSES.keys()),
            event_labels=event_labels,
            result={})

    # POST: Run event timing analysis
    try:
        dob = request.form.get("dob", "").strip()
        tob = request.form.get("tob", "").strip()
        place = request.form.get("place", "").strip()
        tz_str = request.form.get("tz", "5.5").strip()
        event_name = request.form.get("event", "marriage").strip()
        year_start = int(request.form.get("year_start", "2026").strip())
        year_end = int(request.form.get("year_end", "2027").strip())

        if not dob or not tob:
            flash("Please provide date and time of birth.", "error")
            places = get_locations()
            return render_template("kp_event_timing.html",
                lang=lang, show_results=False,
                places=places, timezones=get_all_timezones(),
                event_list=list(EVENT_HOUSES.keys()),
                event_labels=event_labels, result={})

        # Parse date/time
        from datetime import datetime as dt_module
        ist_time = dt_module.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        tz_offset = float(tz_str)

        # Get coordinates
        lat, lon = get_coordinates(place)

        # Calculate KP chart
        chart = calculate_kp_chart(
            year=ist_time.year, month=ist_time.month, day=ist_time.day,
            hour=ist_time.hour + ist_time.minute / 60.0,
            lat=lat, lon=lon, tz_offset=tz_offset, lang=lang
        )

        # Run event timing
        result = calculate_event_windows(
            chart, event_name, year_start, year_end, lat, lon, lang
        )

        return render_template("kp_event_timing.html",
            lang=lang, show_results=True,
            places=get_locations(), timezones=get_all_timezones(),
            event_list=list(EVENT_HOUSES.keys()),
            event_labels=event_labels,
            result=result,
            user_dob=dob, user_tob=tob, user_place=place,
            user_tz=tz_str,
            year_start=year_start, year_end=year_end,
            selected_event=event_name)

    except Exception as e:
        logger.error(f"KP Event Timing error: {e}")
        logger.error(traceback.format_exc())
        flash(f"Error: {str(e)}", "error")
        places = get_locations()
        return render_template("kp_event_timing.html",
            lang=lang, show_results=False,
            places=places, timezones=get_all_timezones(),
            event_list=list(EVENT_HOUSES.keys()),
            event_labels=event_labels, result={})


# ═══════════════════════════════════════════
#  LAL KITAB ROUTES
# ═══════════════════════════════════════════

@app.route("/lal-kitab")
def lal_kitab_page():
    """Lal Kitab input form page (publicly indexable)."""
    places = get_locations()

    timezones = get_all_timezones()
    user_id = session.get('user_id')
    user_features = get_user_features(user_id) if user_id else None
    feature_defs = get_all_feature_definitions() if user_id else []
    user_sub_info = get_user_sub_info(user_id) if user_id else None

    return render_template("lal_kitab_input.html",
                           places=places, timezones=timezones,
                           user_features=user_features,
                           feature_defs=feature_defs,
                           user_sub_info=user_sub_info)


@app.route("/lal-kitab/calculate", methods=["POST"])
@login_required
def lal_kitab_calculate():
    """Calculate Lal Kitab kundli and show results."""
    import traceback
    from lal_kitab_engine import generate_full_lal_kitab_report
    from lal_kitab_i18n import get_planet_name_lk, get_rashi_name_lk, get_lk_text

    lang = get_current_language()

    try:
        name = request.form.get("name", "").strip()
        dob = request.form.get("dob", "").strip()
        tob = request.form.get("tob", "").strip()
        place = request.form.get("place", "").strip()
        lat = request.form.get("lat", "").strip()
        lon = request.form.get("lon", "").strip()
        timezone_str = request.form.get("timezone", "5.5").strip()
        gender = request.form.get("gender", "male").strip()

        # Validate required fields
        if not all([name, dob, tob, place, lat, lon]):
            error_msg = get_lk_text('lk_birth_details_required', lang)
            places = get_locations()
            return render_template("lal_kitab_input.html",
                                   places=places, timezones=get_all_timezones(),
                                   error=error_msg,
                                   user_features=get_user_features(session['user_id']),
                                   feature_defs=get_all_feature_definitions(),
                                   user_sub_info=get_user_sub_info(session['user_id']))

        # Parse date and time
        from datetime import datetime
        birth_datetime = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        tz_offset = float(timezone_str)

        # Calculate Julian day
        hour = birth_datetime.hour + birth_datetime.minute / 60.0
        jd = swe.julday(birth_datetime.year, birth_datetime.month, birth_datetime.day, hour - tz_offset)

        # Set sidereal mode
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)

        # Calculate planet positions
        planet_rashis = {}
        rahu_longitude = 0.0  # Store Rahu's actual longitude for Ketu calculation
        planet_names_swe = {
            'Sun': swe.SUN, 'Moon': swe.MOON, 'Mars': swe.MARS,
            'Mercury': swe.MERCURY, 'Jupiter': swe.JUPITER,
            'Venus': swe.VENUS, 'Saturn': swe.SATURN,
            'Rahu': swe.MEAN_NODE,
        }

        for pname, pid in planet_names_swe.items():
            pos, _ = swe.calc_ut(jd, pid, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            lon = pos[0]
            rashi_idx = int(lon / 30.0) % 12
            planet_rashis[pname] = rashi_idx
            if pname == 'Rahu':
                rahu_longitude = lon

        # Ketu is 180° opposite to Rahu
        ketu_lon = (rahu_longitude + 180.0) % 360.0
        planet_rashis['Ketu'] = int(ketu_lon / 30.0) % 12

        # Generate Lal Kitab report
        report = generate_full_lal_kitab_report(planet_rashis, birth_datetime, name, lang)

        # Store birth data in session for chart generation
        session['lk_birth_data'] = {
            'name': name,
            'dob': dob,
            'tob': tob,
            'place': place,
            'lat': lat,
            'lon': lon,
            'tz': timezone_str,
            'gender': gender,
        }

        # Build planet names and icons for template
        planet_icons = {
            'Sun': '☀️', 'Moon': '🌙', 'Mars': '🔴', 'Mercury': '🟢',
            'Jupiter': '🟡', 'Venus': '⚪', 'Saturn': '🪐', 'Rahu': '🐉', 'Ketu': '🐍'
        }

        planet_names_display = {}
        for p in planet_rashis.keys():
            planet_names_display[p] = get_planet_name_lk(p, lang)

        rashi_names_display = []
        for i in range(12):
            rashi_names_display.append(get_rashi_name_lk(i, lang))

        # Build dasha phala dict for interactive timeline
        import json as json_mod
        dasha_phala_dict = {}
        for ds in report['dasha']['dasha_sequence']:
            dasha_phala_dict[ds['planet']] = ds.get('phala', {})
        dasha_phala_json_str = json_mod.dumps(dasha_phala_dict, ensure_ascii=False)
        # Build full dasha sequence JSON for interactive timeline (includes antardasha)
        dasha_sequence_json_str = json_mod.dumps(report['dasha']['dasha_sequence'], ensure_ascii=False)

        return render_template("lal_kitab_result.html",
                               native_name=name,
                               birth_date=report['birth_date'],
                               age_years=report['age_years'],
                               teewa=report['teewa'],
                               varshphal=report['varshphal'],
                               chart_types=report['chart_types'],
                               grah_avastha=report['grah_avastha'],
                               drishti=report['drishti'],
                               rins=report['rins'],
                               pitri_rins=report['pitri_rins'],
                               dasha=report['dasha'],
                               upay=report['upay'],
                               planet_icons=planet_icons,
                               planet_names=planet_names_display,
                               rashi_names=rashi_names_display,
                               dasha_phala_json=dasha_phala_json_str,
                               dasha_phala_dict=dasha_phala_dict,
                               dasha_sequence_json=dasha_sequence_json_str,
                               user_sub_info=get_user_sub_info(session['user_id']))

    except Exception as e:
        logger.error(f"Lal Kitab calculation error: {e}")
        logger.error(traceback.format_exc())
        error_msg = f"Error: {str(e)}"
        places = get_locations()
        return render_template("lal_kitab_input.html",
                               places=places, timezones=get_all_timezones(),
                               error=error_msg,
                               user_features=get_user_features(session['user_id']),
                               feature_defs=get_all_feature_definitions(),
                               user_sub_info=get_user_sub_info(session['user_id']))


# ═══════════════════════════════════════════
#  LAL KITAB CHART ROUTES
# ═══════════════════════════════════════════

@app.route("/lal-kitab/chart/<style>")
@login_required
def lal_kitab_chart_image(style):
    """Serve Lal Kitab chart image in the requested style and language."""
    from lal_kitab_chart import draw_lal_kitab_chart
    import swisseph as swe

    lang = request.args.get('lang', get_current_language())
    if lang not in ('as', 'bn', 'hi', 'en'):
        lang = 'as'

    # Get birth data from session (stored during calculate)
    birth_data = session.get('lk_birth_data')
    if not birth_data:
        # Return a placeholder
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (400, 400), "#FFF8F0")
        d = ImageDraw.Draw(img)
        d.text((100, 180), "No birth data", fill="#C62828")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return send_file(buf, mimetype="image/png")

    try:
        dob = birth_data['dob']
        tob = birth_data['tob']
        tz_offset = float(birth_data.get('tz', 5.5))

        from datetime import datetime
        birth_datetime = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        hour = birth_datetime.hour + birth_datetime.minute / 60.0
        jd = swe.julday(birth_datetime.year, birth_datetime.month, birth_datetime.day, hour - tz_offset)
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)

        planet_rashis = {}
        rahu_longitude = 0.0
        planet_ids = {
            'Sun': swe.SUN, 'Moon': swe.MOON, 'Mars': swe.MARS,
            'Mercury': swe.MERCURY, 'Jupiter': swe.JUPITER,
            'Venus': swe.VENUS, 'Saturn': swe.SATURN, 'Rahu': swe.MEAN_NODE,
        }
        for pname, pid in planet_ids.items():
            pos, _ = swe.calc_ut(jd, pid, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            lon = pos[0]
            rashi_idx = int(lon / 30.0) % 12
            planet_rashis[pname] = rashi_idx
            if pname == 'Rahu':
                rahu_longitude = lon

        ketu_lon = (rahu_longitude + 180.0) % 360.0
        planet_rashis['Ketu'] = int(ketu_lon / 30.0) % 12

        title = {
            'as': f'লাল কিতাব কুণ্ডলী — {birth_data.get("name", "")}',
            'bn': f'লাল কিতাব কুণ্ডলী — {birth_data.get("name", "")}',
            'hi': f'लाल किताब कुंडली — {birth_data.get("name", "")}',
            'en': f'Lal Kitab Kundli — {birth_data.get("name", "")}',
        }.get(lang, f'Lal Kitab Kundli — {birth_data.get("name", "")}')

        buf = draw_lal_kitab_chart(
            style=style,
            planet_rashis=planet_rashis,
            title=title,
            width=700,
            height=700,
            lang=lang,
        )
        return send_file(buf, mimetype="image/png")

    except Exception as e:
        logger.error(f"Lal Kitab chart error: {e}")
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (400, 400), "#FFF8F0")
        d = ImageDraw.Draw(img)
        d.text((80, 180), f"Chart Error: {str(e)[:50]}", fill="#C62828")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return send_file(buf, mimetype="image/png")


@app.route("/lal-kitab/chart-all")
@login_required
def lal_kitab_chart_all():
    """Serve all 3 Lal Kitab chart styles in one image."""
    from lal_kitab_chart import draw_lal_kitab_all_styles
    import swisseph as swe

    lang = request.args.get('lang', get_current_language())
    if lang not in ('as', 'bn', 'hi', 'en'):
        lang = 'as'

    birth_data = session.get('lk_birth_data')
    if not birth_data:
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (1200, 400), "#FFF8F0")
        d = ImageDraw.Draw(img)
        d.text((400, 180), "No birth data", fill="#C62828")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return send_file(buf, mimetype="image/png")

    try:
        dob = birth_data['dob']
        tob = birth_data['tob']
        tz_offset = float(birth_data.get('tz', 5.5))

        from datetime import datetime
        birth_datetime = datetime.strptime(f"{dob} {tob}", "%Y-%m-%d %H:%M")
        hour = birth_datetime.hour + birth_datetime.minute / 60.0
        jd = swe.julday(birth_datetime.year, birth_datetime.month, birth_datetime.day, hour - tz_offset)
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)

        planet_rashis = {}
        rahu_longitude = 0.0
        planet_ids = {
            'Sun': swe.SUN, 'Moon': swe.MOON, 'Mars': swe.MARS,
            'Mercury': swe.MERCURY, 'Jupiter': swe.JUPITER,
            'Venus': swe.VENUS, 'Saturn': swe.SATURN, 'Rahu': swe.MEAN_NODE,
        }
        for pname, pid in planet_ids.items():
            pos, _ = swe.calc_ut(jd, pid, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            lon = pos[0]
            rashi_idx = int(lon / 30.0) % 12
            planet_rashis[pname] = rashi_idx
            if pname == 'Rahu':
                rahu_longitude = lon

        ketu_lon = (rahu_longitude + 180.0) % 360.0
        planet_rashis['Ketu'] = int(ketu_lon / 30.0) % 12

        buf = draw_lal_kitab_all_styles(
            planet_rashis=planet_rashis,
            width=2100,
            height=750,
            lang=lang,
        )
        return send_file(buf, mimetype="image/png")

    except Exception as e:
        logger.error(f"Lal Kitab all charts error: {e}")
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (1200, 400), "#FFF8F0")
        d = ImageDraw.Draw(img)
        d.text((400, 180), f"Error: {str(e)[:50]}", fill="#C62828")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return send_file(buf, mimetype="image/png")


def _format_astrologer_credit(user_id: int = 0) -> str:
    """Build single-line astrologer credit string if profile exists."""
    try:
        prof = get_astrologer_profile(user_id or 0) or {}
    except Exception:
        prof = {}
    parts = [
        (prof.get("institution_name") or "").strip(),
        (prof.get("astrologer_name") or "").strip(),
        (prof.get("astrologer_bio") or "").strip(),
        (prof.get("address") or "").strip(),
        (prof.get("mobile") or "").strip(),
    ]
    return "  |  ".join([p for p in parts if p])


@app.route("/ai-life-report", methods=["GET", "POST"])
def ai_life_report_page():
    """Render the responsive AI Life Report view driven by server-side expert SQLite DB."""
    lang = normalize_lang(request.values.get("lang") or get_current_language())
    user_id = session.get("user_id")
    kundli_data = None

    # Accept explicit parameters if posted or queried
    dob_param = (request.values.get("dob") or "").strip()
    if dob_param:
        kundli_data = {
            "name": (request.values.get("name") or "").strip() or "Native",
            "dob": dob_param,
            "tob": (request.values.get("tob") or "12:00").strip(),
            "place": (request.values.get("place") or "Dispur, Guwahati, Assam").strip(),
            "gender": (request.values.get("gender") or "male").strip(),
            "lat": float(request.values.get("lat") or 26.1445),
            "lon": float(request.values.get("lon") or 91.7362),
            "timezone": float(request.values.get("timezone") or request.values.get("tz") or 5.5),
        }
    elif user_id:
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM saved_kundlis WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
                (user_id,),
            ).fetchone()
            conn.close()
            if row:
                d = dict(row)
                kundli_data = {
                    "name": d.get("name") or "Native",
                    "dob": d.get("dob") or "",
                    "tob": d.get("tob") or "12:00",
                    "place": d.get("place") or "",
                    "gender": d.get("gender") or "male",
                    "lat": float(d.get("lat") or 26.1445),
                    "lon": float(d.get("lon") or 91.7362),
                    "timezone": float(d.get("timezone") or 5.5),
                }
        except Exception:
            kundli_data = None

    user_features = get_user_features(user_id or 0)
    user_sub_info = get_user_sub_info(user_id or 0)
    all_subscriptions = get_all_subscriptions()
    user_subscription_id = user_sub_info.get("id", 1) if user_id else 1
    user_subscription_name = user_sub_info.get("name_asm", "বিনামূলীয়া") if user_id else "বিনামূলীয়া"
    can_export_ai_report = bool(user_features and user_features.get("pdf_report", False))

    return render_template(
        "ai_life_report.html",
        lang=lang,
        kundli_data=kundli_data,
        astro_credit=_format_astrologer_credit(user_id or 0),
        user_features=user_features,
        user_sub_info=user_sub_info,
        all_subscriptions=all_subscriptions,
        user_subscription_id=user_subscription_id,
        user_subscription_name=user_subscription_name,
        can_export_ai_report=can_export_ai_report,
    )


def _compute_expert_report_from_payload(payload: dict):
    """Parse birth payload, run Swiss Ephemeris Lahiri + Dasha + Expert SQLite DB."""
    dob = (payload.get("dob") or "").strip()
    tob = (payload.get("tob") or "12:00").strip()
    if not dob:
        raise ValueError("Birth date (dob) is required.")

    name = (payload.get("name") or "").strip() or "Native"
    gender = (payload.get("gender") or "male").strip()
    place = (payload.get("place") or "Dispur, Guwahati, Assam").strip()
    lat = float(payload.get("lat") if payload.get("lat") not in (None, "") else 26.1445)
    lon = float(payload.get("lon") if payload.get("lon") not in (None, "") else 91.7362)
    tz_raw = payload.get("timezone") if payload.get("timezone") not in (None, "") else payload.get("tz")
    timezone = float(tz_raw if tz_raw not in (None, "") else 5.5)
    lang = normalize_lang(payload.get("lang") or payload.get("language") or get_current_language())
    maha_lord = (payload.get("maha_lord") or "").strip() or None
    antar_lord = (payload.get("antar_lord") or "").strip() or None

    parts_d = dob.split("-")
    parts_t = [int(x) for x in tob.split(":")[:3]]
    birth_dt = datetime(
        int(parts_d[0]), int(parts_d[1]), int(parts_d[2]),
        parts_t[0] if len(parts_t) > 0 else 12,
        parts_t[1] if len(parts_t) > 1 else 0,
        parts_t[2] if len(parts_t) > 2 else 0,
    )
    hour_val = birth_dt.hour + birth_dt.minute / 60.0 + birth_dt.second / 3600.0
    jd = swe.julday(birth_dt.year, birth_dt.month, birth_dt.day, hour_val - timezone)
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    moon_pos, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
    dasa_hierarchy = get_full_dasa_hierarchy(moon_pos[0] % 360.0, birth_dt)

    user_id = session.get("user_id", 0)
    astro_credit = _format_astrologer_credit(user_id)

    report = generate_expert_report(
        name=name,
        gender=gender,
        dob=dob,
        tob=tob,
        place=place,
        lat=lat,
        lon=lon,
        timezone=timezone,
        language=lang,
        maha_lord=maha_lord,
        antar_lord=antar_lord,
        dasa_hierarchy=dasa_hierarchy,
        astro_credit=astro_credit,
    )
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_") or "Native"
    return report, safe_name, lang


@app.route("/api/expert-report", methods=["POST"])
def api_expert_report():
    """Server-side multilingual Vedic Expert Report API (read-only SQLite + Swiss Ephemeris)."""
    try:
        payload = request.get_json(silent=True) or request.form.to_dict() or {}
        report, _, _ = _compute_expert_report_from_payload(payload)
        return jsonify({"success": True, **report})
    except ValueError as ve:
        return jsonify({"success": False, "message": f"Invalid birth input: {ve}"}), 400
    except Exception as e:
        logger.error(f"Expert report error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/expert-report-html", methods=["POST"])
def api_expert_report_html():
    """Return or download standalone A4-sized printable HTML for the AI Life Report."""
    try:
        uid = session.get("user_id")
        if uid and not check_feature_access(uid, "pdf_report"):
            return jsonify({
                "success": False,
                "upgrade_needed": True,
                "message": "Print/Save A4 HTML ব্যৱহাৰ কৰিবলৈ প্ৰ' (Pro/Basic/Premium) ভাৰ্চনলৈ আপগ্ৰেড কৰক।",
            }), 403
        payload = request.get_json(silent=True) or request.form.to_dict() or {}
        report, safe_name, lang = _compute_expert_report_from_payload(payload)
        html_doc = build_expert_a4_html(report, for_playwright_pdf=False)
        dl_flag = str(payload.get("download") or request.args.get("download") or "").lower() in ("1", "true", "yes")
        headers = {"Content-Type": "text/html; charset=utf-8"}
        if dl_flag:
            fname = f"Ai_Life_Report_{safe_name}_{lang}_A4.html"
            headers["Content-Disposition"] = f'attachment; filename="{fname}"'
        return Response(html_doc, status=200, headers=headers)
    except ValueError as ve:
        return jsonify({"success": False, "message": f"Invalid birth input: {ve}"}), 400
    except Exception as e:
        logger.error(f"Expert report HTML error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/expert-report-pdf", methods=["POST"])
def api_expert_report_pdf():
    """Render AI Life Report as A4 PDF via Playwright Chromium."""
    html_path = None
    pdf_path = None
    try:
        uid = session.get("user_id")
        if uid and not check_feature_access(uid, "pdf_report"):
            return jsonify({
                "success": False,
                "upgrade_needed": True,
                "message": "Save A4 PDF ডাউনলোড কৰিবলৈ প্ৰ' (Pro/Basic/Premium) ভাৰ্চনলৈ আপগ্ৰেড কৰক।",
            }), 403
        payload = request.get_json(silent=True) or request.form.to_dict() or {}
        report, safe_name, lang = _compute_expert_report_from_payload(payload)
        html_doc = build_expert_a4_html(report, for_playwright_pdf=True)

        worker_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf_worker.py")
        with tempfile.NamedTemporaryFile(mode="w", suffix=".html", encoding="utf-8", delete=False) as hf:
            hf.write(html_doc)
            html_path = hf.name
        pdf_path = html_path + ".pdf"

        res = subprocess.run(
            [sys.executable, worker_script, html_path, pdf_path],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if res.returncode != 0 or not os.path.exists(pdf_path):
            raise RuntimeError(f"A4 PDF generation failed: {res.stderr or 'worker error'}")

        with open(pdf_path, "rb") as pf:
            pdf_bytes = pf.read()

        buf = io.BytesIO(pdf_bytes)
        buf.seek(0)
        return send_file(
            buf,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"Ai_Life_Report_{safe_name}_{lang}_A4.pdf",
        )
    except ValueError as ve:
        return jsonify({"success": False, "message": f"Invalid birth input: {ve}"}), 400
    except Exception as e:
        logger.error(f"Expert report PDF error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        for fp in (html_path, pdf_path):
            if fp and os.path.exists(fp):
                try:
                    os.remove(fp)
                except OSError:
                    pass


if __name__ == "__main__":
    _start_midnight_sub_sweeper()
    app.run(debug=True, host="0.0.0.0", port=5000)

"""
ধ্ৰুৱতৰা AI - Language Utilities
Language detection, switching, and Jinja template helpers.
"""

from flask import session, request, g
from translations import get_text, SUPPORTED_LANGUAGES, DEFAULT_LANGUAGE, get_all_texts


# ─── Persistent language cookie ───
# Cookie name used to remember the user's last-chosen language across
# browser sessions. max_age is set to 1 year below.
LANG_COOKIE_NAME = "dhrubatara_lang"
LANG_COOKIE_MAX_AGE = 60 * 60 * 24 * 365  # 1 year


def detect_language() -> str:
    """
    Detect the current language from:
    1. URL prefix (e.g., /bn/...)
    2. Session cookie
    3. Persistent browser cookie (set on first language switch)
    4. Accept-Language header
    5. Default (Assamese)
    """
    # 1. Check session
    lang = session.get('lang', None)
    if lang and lang in SUPPORTED_LANGUAGES:
        return lang

    # 2. Check persistent browser cookie (remembers user's choice forever)
    if request:
        cookie_lang = request.cookies.get(LANG_COOKIE_NAME)
        if cookie_lang and cookie_lang in SUPPORTED_LANGUAGES:
            # Promote the cookie value to the session for this request
            session['lang'] = cookie_lang
            return cookie_lang

    # 3. Check Accept-Language header
    if request:
        accept_lang = request.headers.get('Accept-Language', '')
        if accept_lang:
            # Parse the first language
            first_lang = accept_lang.split(',')[0].split(';')[0].strip()
            # Map common browser language codes
            lang_map = {
                'as': 'as', 'asm': 'as',
                'bn': 'bn', 'ben': 'bn',
                'hi': 'hi', 'hin': 'hi',
                'en': 'en', 'eng': 'en', 'en-us': 'en', 'en-gb': 'en',
            }
            mapped = lang_map.get(first_lang.lower(), None)
            if mapped and mapped in SUPPORTED_LANGUAGES:
                return mapped

    # 4. Default
    return DEFAULT_LANGUAGE


def set_language(lang: str) -> bool:
    """Set the language in session and a persistent browser cookie.

    The cookie outlives the Flask session, so the user's choice is
    remembered on subsequent visits (even after closing the browser or
    clearing server-side session data).
    """
    if lang not in SUPPORTED_LANGUAGES:
        return False
    session['lang'] = lang
    # Store the choice in a long-lived cookie so the next visit
    # does not fall back to the default (Assamese) again.
    # We do this by setting a flag on `g` and letting the
    # `after_request` hook (registered in `register_template_helpers`)
    # actually write the cookie to the response.
    g.set_lang_cookie = lang
    return True


def get_current_language() -> str:
    """Get the current language, detecting if needed."""
    if 'lang' not in session:
        session['lang'] = detect_language()
    return session['lang']


def init_language_for_request():
    """Initialize language for the current request context."""
    lang = get_current_language()
    g.lang = lang
    g.t = lambda key: get_text(key, lang)
    g.supported_languages = SUPPORTED_LANGUAGES
    return lang


def register_template_helpers(app):
    """Register Jinja template helpers for translations."""

    @app.context_processor
    def inject_language():
        """Inject language-related variables into all templates."""
        lang = get_current_language()
        def _(key, default=None):
            text = get_text(key, lang)
            if text == key and default is not None:
                return default
            return text
        return {
            'lang': lang,
            '_': _,
            'supported_languages': SUPPORTED_LANGUAGES,
            'current_language': SUPPORTED_LANGUAGES.get(lang, SUPPORTED_LANGUAGES[DEFAULT_LANGUAGE]),
            'all_texts': get_all_texts(lang),
        }

    @app.after_request
    def _persist_language_cookie(response):
        """If a language switch was requested, persist it in a long-lived
        cookie so the user's choice is remembered on the next visit.
        """
        new_lang = getattr(g, 'set_lang_cookie', None)
        if new_lang and new_lang in SUPPORTED_LANGUAGES:
            response.set_cookie(
                LANG_COOKIE_NAME,
                new_lang,
                max_age=LANG_COOKIE_MAX_AGE,
                path='/',
                samesite='Lax',
            )
        return response

    # Add the _() function as a global Jinja function (with optional default)
    def _global(key, default=None):
        text = get_text(key, get_current_language())
        if text == key and default is not None:
            return default
        return text
    app.jinja_env.globals['_'] = _global
    app.jinja_env.globals['get_text'] = get_text
    app.jinja_env.globals['supported_languages'] = SUPPORTED_LANGUAGES
    # Add DMS formatter as a Jinja filter
    app.jinja_env.filters['dms'] = format_dms


# ═══════════════════════════════════════════════════════════════
# DMS (Degree-Minute-Second) Formatter
# ═══════════════════════════════════════════════════════════════

def format_dms(decimal_deg: float, precision: int = 0) -> str:
    """
    Convert a decimal degree value to D°M'S\" format.

    Standard Vedic/KP astrology displays degrees in Degree:Minute:Second
    format (e.g., 21°47'23" instead of 21.79°).

    Args:
        decimal_deg: Decimal degree value (e.g., 21.7897)
        precision: Seconds decimal places (0 = integer seconds, default)

    Returns:
        Formatted string like "21°47'23\""

    Examples:
        >>> format_dms(21.7897)    # "21°47'23\""
        >>> format_dms(0.5)        # "0°30'00\""
        >>> format_dms(287.628795) # "287°37'44\""
    """
    if decimal_deg is None:
        return "—"

    total_deg = float(decimal_deg)
    # Handle negative degrees (shouldn't happen in 0-360 range, but be safe)
    if total_deg < 0:
        total_deg += 360.0

    d = int(total_deg)
    remainder_m = (total_deg - d) * 60.0
    m = int(remainder_m)
    remainder_s = (remainder_m - m) * 60.0

    if precision == 0:
        s = int(round(remainder_s))
        # Handle rounding overflow (e.g., 59.9 → 60)
        if s >= 60:
            s = 0
            m += 1
        if m >= 60:
            m = 0
            d += 1
        return f"{d}°{m:02d}'{s:02d}\""
    else:
        s = round(remainder_s, precision)
        if s >= 60.0:
            s = 0.0
            m += 1
        if m >= 60:
            m = 0
            d += 1
        fmt = f"{d}°{m:02d}'{s:0{precision+3}.{precision}f}\""
        return fmt


def format_dms_rasi(decimal_deg: float, precision: int = 0) -> str:
    """
    Convert a decimal degree to D°M'S\" within its rasi (0-30° range).

    This is the standard KP display format: degree within the sign,
    not the absolute 0-360° longitude.

    Args:
        decimal_deg: Decimal degree (absolute 0-360 or already within rasi)
        precision: Seconds decimal places

    Returns:
        Formatted string like "17°47'23\""

    Examples:
        >>> format_dms_rasi(287.628795)  # "17°37'44\"" (within Capricorn)
        >>> format_dms_rasi(17.7897)     # "17°47'23\""
    """
    deg_in_rasi = float(decimal_deg) % 30.0
    return format_dms(deg_in_rasi, precision)

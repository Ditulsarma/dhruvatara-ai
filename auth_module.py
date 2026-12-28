"""
ধ্ৰুৱতৰা AI - Authentication & Authorization Module
Handles login, registration, email/mobile verification, and feature access control.
"""

import sqlite3
import random
import string
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from flask import session, redirect, url_for, request, jsonify
from config import DB_PATH

IST_OFFSET = timedelta(hours=5, minutes=30)
RESTRICTED_PAID_FEATURES = (
    'rashi_phala', 'pdf_report', 'custom_pdf', 'patrika_pdf', 'pratyantar_dasha_pdf'
)


def ist_now() -> datetime:
    """Return current Indian Standard Time (UTC+5:30) as naive datetime."""
    return (datetime.now(timezone.utc) + IST_OFFSET).replace(tzinfo=None)


def ist_today():
    """Return current Indian Standard Time calendar date."""
    return ist_now().date()


# ─── Database helpers ───

def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


# ─── Admin Settings ───

def get_admin_setting(key: str, default: str = "") -> str:
    """Get an admin setting value by key."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT setting_value FROM admin_settings WHERE setting_key = ?", (key,)
        ).fetchone()
        return row["setting_value"] if row else default
    finally:
        conn.close()


def set_admin_setting(key: str, value: str) -> bool:
    """Set an admin setting value. Creates if not exists."""
    conn = get_db()
    try:
        conn.execute('''
            INSERT INTO admin_settings (setting_key, setting_value, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value, updated_at = CURRENT_TIMESTAMP
        ''', (key, value))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()


def get_user_auto_activate_mode() -> str:
    """Get the current user auto-activate mode: 'direct' or 'admin_approval'."""
    return get_admin_setting('user_auto_activate', 'admin_approval')


# ─── OTP helpers ───

def generate_otp(length=6):
    """Generate a random numeric OTP."""
    return ''.join(random.choices(string.digits, k=length))


def generate_token(length=32):
    """Generate a random hex token."""
    return ''.join(random.choices(string.hexdigits.lower(), k=length))


# ─── Email OTP (simulated - in production use SMTP) ───

def send_email_otp(email, otp):
    """
    Send OTP via email. In production, integrate with SMTP/email service.
    For now, we store it and print to console (simulation).
    """
    print(f"\n{'='*50}")
    print(f"📧 EMAIL OTP for {email}: {otp}")
    print(f"{'='*50}\n")
    return True


# ─── Mobile OTP (simulated - in production use SMS gateway) ───

def send_mobile_otp(mobile, otp):
    """
    Send OTP via SMS. In production, integrate with SMS gateway.
    For now, we store it and print to console (simulation).
    """
    print(f"\n{'='*50}")
    print(f"📱 MOBILE OTP for {mobile}: {otp}")
    print(f"{'='*50}\n")
    return True


# ─── User Registration ───

def register_user(name, email, mobile, password):
    """Register a new user. Returns (success, message)."""
    conn = get_db()
    try:
        # Check if email already exists
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            return False, "এই ইমেইলৰে ইতিমধ্যে পঞ্জীয়ন কৰা হৈছে।"

        # Check if mobile already exists
        if mobile:
            existing_mob = conn.execute("SELECT id FROM users WHERE mobile = ?", (mobile,)).fetchone()
            if existing_mob:
                return False, "এই মোবাইল নম্বৰৰে ইতিমধ্যে পঞ্জীয়ন কৰা হৈছে।"

        password_hash = generate_password_hash(password)
        email_otp = generate_otp()
        mobile_otp = generate_otp() if mobile else None
        otp_expiry = datetime.now() + timedelta(minutes=10)

        # Check admin setting: auto-activate or require admin approval
        auto_activate_mode = get_user_auto_activate_mode()
        is_active = 1 if auto_activate_mode == 'direct' else 0

        cursor = conn.execute('''
            INSERT INTO users (name, email, mobile, password_hash, email_otp, mobile_otp, otp_expiry, is_active, is_verified_email, is_verified_mobile)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0)
        ''', (name, email, mobile, password_hash, email_otp, mobile_otp, otp_expiry, is_active))

        user_id = cursor.lastrowid
        conn.commit()

        # Send OTPs
        send_email_otp(email, email_otp)
        if mobile:
            send_mobile_otp(mobile, mobile_otp)

        if auto_activate_mode == 'direct':
            return True, "পঞ্জীয়ন সফল! আপোনাৰ একাউণ্ট সক্ৰিয় হৈছে। আপুনি এতিয়া লগইন কৰিব পাৰে। ইমেইললৈ OTP পঠিওৱা হৈছে।"
        else:
            return True, "পঞ্জীয়ন সফল! এডমিনৰ অনুমোদনৰ পিছত আপোনাৰ একাউণ্ট সক্ৰিয় হ'ব। আপোনাৰ ইমেইললৈ OTP পঠিওৱা হৈছে। OTPৰ ম্যাদ ১০ মিনিট।"

    except Exception as e:
        return False, f"পঞ্জীয়ন বিফল: {str(e)}"
    finally:
        conn.close()


# ─── Email Verification ───

def verify_email(email, otp):
    """Verify email with OTP."""
    conn = get_db()
    try:
        user = conn.execute(
            "SELECT id, email_otp, otp_expiry FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if not user:
            return False, "ব্যৱহাৰকাৰী পোৱা নগল।"

        if user["is_verified_email"]:
            return True, "ইমেইল ইতিমধ্যে ভেৰিফাইড।"

        if user["email_otp"] != otp:
            return False, "ভুল OTP।"

        if user["otp_expiry"]:
            expiry = datetime.strptime(user["otp_expiry"], "%Y-%m-%d %H:%M:%S.%f")
            if datetime.now() > expiry:
                return False, "OTPৰ ম্যাদ উকলিছে। নতুন OTPৰ বাবে অনুগ্ৰহ কৰি পুনৰ চেষ্টা কৰক।"

        conn.execute(
            "UPDATE users SET is_verified_email = 1, email_otp = NULL WHERE id = ?",
            (user["id"],)
        )
        conn.commit()
        return True, "ইমেইল সফলভাৱে ভেৰিফাইড হ'ল!"

    except Exception as e:
        return False, f"ভেৰিফিকেচন বিফল: {str(e)}"
    finally:
        conn.close()


# ─── Mobile Verification ───

def verify_mobile(mobile, otp):
    """Verify mobile with OTP."""
    conn = get_db()
    try:
        user = conn.execute(
            "SELECT id, mobile_otp, otp_expiry FROM users WHERE mobile = ?",
            (mobile,)
        ).fetchone()

        if not user:
            return False, "ব্যৱহাৰকাৰী পোৱা নগল।"

        if user["is_verified_mobile"]:
            return True, "মোবাইল ইতিমধ্যে ভেৰিফাইড।"

        if user["mobile_otp"] != otp:
            return False, "ভুল OTP।"

        if user["otp_expiry"]:
            expiry = datetime.strptime(user["otp_expiry"], "%Y-%m-%d %H:%M:%S.%f")
            if datetime.now() > expiry:
                return False, "OTPৰ ম্যাদ উকলিছে। নতুন OTPৰ বাবে অনুগ্ৰহ কৰি পুনৰ চেষ্টা কৰক।"

        conn.execute(
            "UPDATE users SET is_verified_mobile = 1, mobile_otp = NULL WHERE id = ?",
            (user["id"],)
        )
        conn.commit()
        return True, "মোবাইল সফলভাৱে ভেৰিফাইড হ'ল!"

    except Exception as e:
        return False, f"ভেৰিফিকেচন বিফল: {str(e)}"
    finally:
        conn.close()


# ─── Resend OTP ───

def resend_otp(email):
    """Resend OTP to user's email and mobile."""
    conn = get_db()
    try:
        user = conn.execute(
            "SELECT id, email, mobile, is_verified_email, is_verified_mobile FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if not user:
            return False, "ব্যৱহাৰকাৰী পোৱা নগল।"

        email_otp = generate_otp()
        mobile_otp = generate_otp() if user["mobile"] else None
        otp_expiry = datetime.now() + timedelta(minutes=10)

        conn.execute('''
            UPDATE users SET email_otp = ?, mobile_otp = ?, otp_expiry = ?
            WHERE id = ?
        ''', (email_otp, mobile_otp, otp_expiry, user["id"]))
        conn.commit()

        if not user["is_verified_email"]:
            send_email_otp(user["email"], email_otp)
        if user["mobile"] and not user["is_verified_mobile"]:
            send_mobile_otp(user["mobile"], mobile_otp)

        return True, "নতুন OTP পঠিওৱা হৈছে।"

    except Exception as e:
        return False, f"OTP পুনৰ পঠিওৱাত বিফল: {str(e)}"
    finally:
        conn.close()


# ─── User Login ───

def _record_login_log(conn, user_id, is_admin, ip_address, success):
    """Record login attempt in login_logs."""
    conn.execute(
        "INSERT INTO login_logs (user_id, is_admin, ip_address, success) VALUES (?, ?, ?, ?)",
        (user_id, 1 if is_admin else 0, ip_address, 1 if success else 0)
    )


def sync_expired_subscriptions(conn=None, user_id=None) -> int:
    """
    Automatically downgrade any paid subscription whose inclusive last valid date
    (`subscription_expiry`, `YYYY-MM-DD`) has passed after 12:00 AM midnight IST.
    For example, a 1-day plan added on 2026-12-28 sets expiry='2026-12-28'
    (valid up to 12:00 AM midnight ending 2026-12-28, NOT 24 hours); the moment
    IST midnight strikes 2026-12-29 (`expiry < today_iso`), it auto-converts to Free.
    """
    own_conn = conn is None
    if own_conn:
        conn = get_db()
    today_iso = ist_today().strftime("%Y-%m-%d")
    downgraded = 0
    try:
        if user_id is not None:
            rows = conn.execute(
                """
                SELECT id FROM users
                WHERE id = ? AND subscription_id > 1
                  AND subscription_expiry IS NOT NULL
                  AND TRIM(subscription_expiry) != ''
                  AND substr(TRIM(subscription_expiry), 1, 10) < ?
                """,
                (user_id, today_iso),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id FROM users
                WHERE subscription_id > 1
                  AND subscription_expiry IS NOT NULL
                  AND TRIM(subscription_expiry) != ''
                  AND substr(TRIM(subscription_expiry), 1, 10) < ?
                """,
                (today_iso,),
            ).fetchall()

        if rows:
            expired_ids = [r["id"] for r in rows]
            placeholders = ",".join("?" for _ in expired_ids)
            conn.execute(
                f"UPDATE users SET subscription_id = 1, subscription_expiry = NULL WHERE id IN ({placeholders})",
                expired_ids,
            )
            feat_placeholders = ",".join("?" for _ in RESTRICTED_PAID_FEATURES)
            conn.execute(
                f"DELETE FROM user_feature_overrides WHERE user_id IN ({placeholders}) AND feature_key IN ({feat_placeholders})",
                (*expired_ids, *RESTRICTED_PAID_FEATURES),
            )
            conn.commit()
            downgraded = len(expired_ids)
    except Exception:
        pass
    finally:
        if own_conn:
            conn.close()
    return downgraded


def _refresh_user_subscription(conn, user):
    """Downgrade expired paid subscription to free (id=1) at 12:00 AM IST and return fresh Row."""
    if user and user["subscription_expiry"]:
        if sync_expired_subscriptions(conn=conn, user_id=user["id"]):
            user = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    return user


def login_user(email, password, ip_address=None):
    """Authenticate a user. Returns (success, message, user_data_or_None)."""
    conn = get_db()
    try:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if not user:
            _record_login_log(conn, None, False, ip_address, False)
            conn.commit()
            return False, "ইমেইল বা পাছৱৰ্ড ভুল।", None

        if not check_password_hash(user["password_hash"], password):
            _record_login_log(conn, user["id"], False, ip_address, False)
            conn.commit()
            return False, "ইমেইল বা পাছৱৰ্ড ভুল।", None

        if not user["is_active"]:
            _record_login_log(conn, user["id"], False, ip_address, False)
            conn.commit()
            return False, "আপোনাৰ একাউণ্ট এতিয়াও এডমিনৰ দ্বাৰা সক্ৰিয় কৰা হোৱা নাই। অনুগ্ৰহ কৰি অপেক্ষা কৰক।", None

        user = _refresh_user_subscription(conn, user)

        _record_login_log(conn, user["id"], False, ip_address, True)
        conn.commit()

        user_data = dict(user)
        return True, "লগিন সফল!", user_data

    except Exception as e:
        return False, f"লগিন বিফল: {str(e)}", None
    finally:
        conn.close()


def login_or_register_google_user(email, name, picture="", ip_address=None):
    """Find existing user by email or create a new auto-activated Google OAuth user."""
    norm_email = (email or "").strip().lower()
    if not norm_email:
        return False, "Google account email not found.", None

    display_name = (name or "").strip() or norm_email.split("@")[0]
    pic_url = (picture or "").strip()

    conn = get_db()
    try:
        existing_cols = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
        has_oauth_cols = "profile_picture" in existing_cols and "auth_provider" in existing_cols

        user = conn.execute(
            "SELECT * FROM users WHERE LOWER(email) = LOWER(?)",
            (norm_email,)
        ).fetchone()

        if user:
            # Activate & verify email if user previously signed up via email without activation
            if has_oauth_cols:
                conn.execute(
                    """
                    UPDATE users
                    SET is_active = 1,
                        is_verified_email = 1,
                        profile_picture = CASE WHEN ? != '' THEN ? ELSE profile_picture END
                    WHERE id = ?
                    """,
                    (pic_url, pic_url, user["id"])
                )
            else:
                conn.execute(
                    "UPDATE users SET is_active = 1, is_verified_email = 1 WHERE id = ?",
                    (user["id"],)
                )
            conn.commit()
            user = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
            user = _refresh_user_subscription(conn, user)
        else:
            # Password hash is required by schema; Google users authenticate via OAuth token
            placeholder_pw = generate_password_hash(secrets.token_urlsafe(32))
            if has_oauth_cols:
                cursor = conn.execute(
                    """
                    INSERT INTO users (
                        name, email, mobile, password_hash,
                        is_active, is_verified_email, is_verified_mobile,
                        subscription_id, profile_picture, auth_provider
                    )
                    VALUES (?, ?, NULL, ?, 1, 1, 0, 1, ?, 'google')
                    """,
                    (display_name, norm_email, placeholder_pw, pic_url)
                )
            else:
                cursor = conn.execute(
                    """
                    INSERT INTO users (
                        name, email, mobile, password_hash,
                        is_active, is_verified_email, is_verified_mobile,
                        subscription_id
                    )
                    VALUES (?, ?, NULL, ?, 1, 1, 0, 1)
                    """,
                    (display_name, norm_email, placeholder_pw)
                )
            user_id = cursor.lastrowid
            conn.commit()
            user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

        _record_login_log(conn, user["id"], False, ip_address, True)
        conn.commit()
        return True, "লগিন সফল!", dict(user)

    except Exception as e:
        return False, f"Google login error: {str(e)}", None
    finally:
        conn.close()


# ─── Admin Login ───

def login_admin(username, password, ip_address=None):
    """Authenticate an admin. Returns (success, message, admin_data_or_None)."""
    conn = get_db()
    try:
        admin = conn.execute(
            "SELECT * FROM admins WHERE username = ?",
            (username,)
        ).fetchone()

        if not admin:
            conn.execute(
                "INSERT INTO login_logs (user_id, is_admin, ip_address, success) VALUES (NULL, 1, ?, 0)",
                (ip_address,)
            )
            conn.commit()
            return False, "ইউজাৰনেম বা পাছৱৰ্ড ভুল।", None

        if not check_password_hash(admin["password_hash"], password):
            conn.execute(
                "INSERT INTO login_logs (user_id, is_admin, ip_address, success) VALUES (?, 1, ?, 0)",
                (admin["id"], ip_address)
            )
            conn.commit()
            return False, "ইউজাৰনেম বা পাছৱৰ্ড ভুল।", None

        conn.execute(
            "INSERT INTO login_logs (user_id, is_admin, ip_address, success) VALUES (?, 1, ?, 1)",
            (admin["id"], ip_address)
        )
        conn.commit()

        admin_data = dict(admin)
        return True, "এডমিন লগিন সফল!", admin_data

    except Exception as e:
        return False, f"লগিন বিফল: {str(e)}", None
    finally:
        conn.close()


# ─── Feature Access Control ───

def get_user_features(user_id):
    """
    Get all features available to a user, considering:
    1. Auto-downgrade at 12:00 AM IST if subscription expired
    2. Subscription plan features
    3. Per-user overrides (admin can enable/disable per user)
    Returns dict of {feature_key: enabled_bool}
    """
    conn = get_db()
    try:
        # Ensure expired subscription converts immediately to Free before reading features
        sync_expired_subscriptions(conn=conn, user_id=user_id)

        # Get user's subscription
        user = conn.execute(
            "SELECT subscription_id FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if not user:
            return {}

        sub_id = user["subscription_id"]

        # Get subscription features
        sub_features = conn.execute('''
            SELECT sf.feature_key, sf.enabled
            FROM subscription_features sf
            WHERE sf.subscription_id = ?
        ''', (sub_id,)).fetchall()

        features = {}
        for row in sub_features:
            features[row["feature_key"]] = bool(row["enabled"])

        # Apply per-user overrides
        overrides = conn.execute('''
            SELECT feature_key, enabled FROM user_feature_overrides
            WHERE user_id = ?
        ''', (user_id,)).fetchall()

        for row in overrides:
            features[row["feature_key"]] = bool(row["enabled"])

        return features

    finally:
        conn.close()


def check_feature_access(user_id, feature_key):
    """Check if a user has access to a specific feature."""
    features = get_user_features(user_id)
    return features.get(feature_key, False)


def get_all_feature_definitions():
    """Get all feature definitions."""
    conn = get_db()
    try:
        features = conn.execute(
            "SELECT * FROM feature_definitions ORDER BY display_order"
        ).fetchall()
        return [dict(f) for f in features]
    finally:
        conn.close()


def get_all_subscriptions():
    """Get all subscription plans."""
    conn = get_db()
    try:
        subs = conn.execute(
            "SELECT * FROM subscriptions WHERE is_active = 1 ORDER BY id"
        ).fetchall()
        return [dict(s) for s in subs]
    finally:
        conn.close()


def get_subscription_features(subscription_id):
    """Get features for a specific subscription."""
    conn = get_db()
    try:
        features = conn.execute('''
            SELECT sf.feature_key, sf.enabled, fd.feature_name_asm
            FROM subscription_features sf
            JOIN feature_definitions fd ON sf.feature_key = fd.feature_key
            WHERE sf.subscription_id = ?
            ORDER BY fd.display_order
        ''', (subscription_id,)).fetchall()
        return [dict(f) for f in features]
    finally:
        conn.close()


# ─── Admin: User Management ───

def get_all_users():
    """Get all registered users (for admin panel)."""
    conn = get_db()
    try:
        users = conn.execute('''
            SELECT u.*, s.name_asm as subscription_name
            FROM users u
            LEFT JOIN subscriptions s ON u.subscription_id = s.id
            ORDER BY u.created_at DESC
        ''').fetchall()
        return [dict(u) for u in users]
    finally:
        conn.close()


def get_user_by_id(user_id):
    """Get a single user by ID."""
    conn = get_db()
    try:
        user = conn.execute('''
            SELECT u.*, s.name_asm as subscription_name
            FROM users u
            LEFT JOIN subscriptions s ON u.subscription_id = s.id
            WHERE u.id = ?
        ''', (user_id,)).fetchone()
        return dict(user) if user else None
    finally:
        conn.close()


def admin_toggle_user_active(user_id, is_active):
    """Admin: Activate or deactivate a user."""
    conn = get_db()
    try:
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (is_active, user_id))
        conn.commit()
        return True, "ব্যৱহাৰকাৰীৰ স্থিতি সলনি কৰা হ'ল।"
    except Exception as e:
        return False, f"ত্ৰুটি: {str(e)}"
    finally:
        conn.close()


def admin_set_user_subscription(user_id, subscription_id, duration_days=None, custom_expiry=None):
    """Admin: Set user's subscription plan with IST midnight expiry or Free lifetime (NULL expiry)."""
    conn = get_db()
    try:
        sub_id = int(subscription_id or 1)
        if sub_id <= 1:
            # Free plan has no expiry date
            conn.execute(
                "UPDATE users SET subscription_id = 1, subscription_expiry = NULL WHERE id = ?",
                (user_id,)
            )
            feat_ph = ",".join("?" for _ in RESTRICTED_PAID_FEATURES)
            conn.execute(
                f"DELETE FROM user_feature_overrides WHERE user_id = ? AND feature_key IN ({feat_ph})",
                (user_id, *RESTRICTED_PAID_FEATURES),
            )
        else:
            expiry = None
            if custom_expiry:
                expiry = str(custom_expiry).strip()[:10]
            elif duration_days is not None:
                d_count = max(1, int(duration_days))
                expiry = (ist_today() + timedelta(days=d_count - 1)).strftime("%Y-%m-%d")

            if expiry:
                conn.execute(
                    "UPDATE users SET subscription_id = ?, subscription_expiry = ? WHERE id = ?",
                    (sub_id, expiry, user_id)
                )
            else:
                conn.execute(
                    "UPDATE users SET subscription_id = ? WHERE id = ?",
                    (sub_id, user_id)
                )
            conn.execute("DELETE FROM user_feature_overrides WHERE user_id = ?", (user_id,))
        conn.commit()
        return True, "চাবস্ক্ৰিপশ্যন সফলভাৱে আপডেট কৰা হ'ল।"
    except Exception as e:
        return False, f"ত্ৰুটি: {str(e)}"
    finally:
        conn.close()


def admin_end_user_subscription(user_id):
    """Admin: Immediately end a user's paid subscription and revert to Free plan."""
    return admin_set_user_subscription(user_id, 1, duration_days=None, custom_expiry=None)


def admin_toggle_user_feature(user_id, feature_key, enabled):
    """Admin: Enable or disable a specific feature for a user."""
    conn = get_db()
    try:
        conn.execute('''
            INSERT INTO user_feature_overrides (user_id, feature_key, enabled)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, feature_key) DO UPDATE SET enabled = ?
        ''', (user_id, feature_key, enabled, enabled))
        conn.commit()
        status = "সক্ষম" if enabled else "অক্ষম"
        return True, f"ফিচাৰ {status} কৰা হ'ল।"
    except Exception as e:
        return False, f"ত্ৰুটি: {str(e)}"
    finally:
        conn.close()


def admin_remove_user_feature_override(user_id, feature_key):
    """Admin: Remove per-user feature override (revert to subscription default)."""
    conn = get_db()
    try:
        conn.execute(
            "DELETE FROM user_feature_overrides WHERE user_id = ? AND feature_key = ?",
            (user_id, feature_key)
        )
        conn.commit()
        return True, "ফিচাৰ অভাৰৰাইড আঁতৰোৱা হ'ল।"
    except Exception as e:
        return False, f"ত্ৰুটি: {str(e)}"
    finally:
        conn.close()


def get_user_feature_overrides(user_id):
    """Get all feature overrides for a user."""
    conn = get_db()
    try:
        overrides = conn.execute('''
            SELECT ufo.*, fd.feature_name_asm
            FROM user_feature_overrides ufo
            JOIN feature_definitions fd ON ufo.feature_key = fd.feature_key
            WHERE ufo.user_id = ?
            ORDER BY fd.display_order
        ''', (user_id,)).fetchall()
        return [dict(o) for o in overrides]
    finally:
        conn.close()


# ─── Admin: Subscription Plan Management ───

def admin_update_subscription(subscription_id, name, name_asm, price, duration_days, description):
    """Admin: Update a subscription plan's details."""
    conn = get_db()
    try:
        conn.execute('''
            UPDATE subscriptions
            SET name = ?, name_asm = ?, price = ?, duration_days = ?, description = ?
            WHERE id = ?
        ''', (name, name_asm, price, duration_days, description, subscription_id))
        conn.commit()
        return True, "চাবস্ক্ৰিপশ্যন প্লেন আপডেট কৰা হ'ল।"
    except Exception as e:
        return False, f"ত্ৰুটি: {str(e)}"
    finally:
        conn.close()


def admin_toggle_subscription_feature(subscription_id, feature_key, enabled):
    """Admin: Enable/disable a feature for a subscription plan."""
    conn = get_db()
    try:
        conn.execute('''
            INSERT INTO subscription_features (subscription_id, feature_key, enabled)
            VALUES (?, ?, ?)
            ON CONFLICT(subscription_id, feature_key) DO UPDATE SET enabled = ?
        ''', (subscription_id, feature_key, enabled, enabled))
        conn.commit()
        status = "সক্ষম" if enabled else "অক্ষম"
        return True, f"ছাবস্ক্ৰিপশ্যন ফিচাৰ {status} কৰা হ'ল।"
    except Exception as e:
        return False, f"ত্ৰুটি: {str(e)}"
    finally:
        conn.close()


def get_subscription_by_id(subscription_id):
    """Get a single subscription by ID."""
    conn = get_db()
    try:
        sub = conn.execute("SELECT * FROM subscriptions WHERE id = ?", (subscription_id,)).fetchone()
        return dict(sub) if sub else None
    finally:
        conn.close()


# ─── Decorators ───

def login_required(f):
    """Decorator to require user login."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Decorator to require admin login; returns clean 401 JSON for /admin/api/* calls."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            if request.path.startswith('/admin/api/'):
                return jsonify({
                    "success": False,
                    "error": "এডমিন ছেচন ম্যাদ উকলিছে — অনুগ্ৰহ কৰি পুনৰ লগইন কৰক।",
                    "require_login": True
                }), 401
            return redirect(url_for('admin_login_page'))
        return f(*args, **kwargs)
    return decorated_function


def feature_required(feature_key):
    """Decorator to check feature access."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login_page'))
            if not check_feature_access(session['user_id'], feature_key):
                from flask import render_template as rt
                return rt('feature_locked.html', feature=feature_key), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator

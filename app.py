import streamlit as st
import hashlib
import secrets
import os
import uuid
from pathlib import Path
from datetime import datetime
from io import BytesIO
import pandas as pd
import base64

from demo_data import DEMO_REPORTS, DEMO_NEWS, DEMO_VENDORS

from database.db import (
    get_connection, create_user, get_user_by_email, save_report,
    get_reports, update_report, verify_report, reject_report,
    get_public_reports, create_news_post, verify_news_post,
    get_public_news, get_location_hotspots
)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ------------------------------------------------------------
# CONFIGURATION
# ------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

MAX_IMAGE_BYTES = 1 * 1024 * 1024       # 1 MB
MAX_VIDEO_BYTES = 10 * 1024 * 1024      # 10 MB

st.set_page_config(
    page_title="CivicFix | Better Communities",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------
# SESSION STATE
# ------------------------------------------------------------
DEFAULTS = {
    "user": None,
    "page": "Community",
    "login_email": "",
    "demo_mode": False,
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ------------------------------------------------------------
# VISUAL SYSTEM
# ------------------------------------------------------------
hero_svg_path = BASE_DIR / "assets" / "ilorin_community_illustration.svg"
hero_svg_b64 = base64.b64encode(hero_svg_path.read_bytes()).decode("ascii") if hero_svg_path.exists() else ""

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --green: #087A50;
    --green-dark: #075C3D;
    --green-soft: #E8F5EF;
    --ink: #172B24;
    --muted: #718078;
    --line: #E5ECE8;
    --surface: #FFFFFF;
    --canvas: #F5F8F6;
}
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: var(--canvas); color: var(--ink); }
.block-container { padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1500px; }
/* SIDEBAR BACKGROUND */
[data-testid="stSidebar"] {
    background: #FFFFFF !important;
    border-right: 1px solid #E5ECE8;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.2rem;
}

/* SIDEBAR NAVIGATION: HIGH-CONTRAST, READABLE TEXT */
[data-testid="stSidebar"] [data-testid="stRadio"] {
    width: 100%;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label,
[data-testid="stSidebar"] [data-testid="stRadio"] label p,
[data-testid="stSidebar"] [data-testid="stRadio"] label span,
[data-testid="stSidebar"] [data-testid="stRadio"] label div,
[data-testid="stSidebar"] div[role="radiogroup"] label,
[data-testid="stSidebar"] div[role="radiogroup"] label p,
[data-testid="stSidebar"] div[role="radiogroup"] label span,
[data-testid="stSidebar"] div[role="radiogroup"] label div {
    color: #17352A !important;
    opacity: 1 !important;
    font-size: 15px !important;
    font-weight: 600 !important;
}

/* Make each navigation choice easy to distinguish */
[data-testid="stSidebar"] [data-testid="stRadio"] label,
[data-testid="stSidebar"] div[role="radiogroup"] label {
    background-color: transparent !important;
    border-radius: 9px !important;
    padding: 5px 8px !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover,
[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background-color: #E8F5EF !important;
}

/* Selected navigation option */
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked),
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
    background-color: #E1F3E9 !important;
}

/* Sidebar brand, account details and supporting text */
[data-testid="stSidebar"] .brand {
    color: #087A50 !important;
}
[data-testid="stSidebar"] .brand-sub,
[data-testid="stSidebar"] .stCaption {
    color: #586B60 !important;
    opacity: 1 !important;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label {
    color: #17352A;
}

/* Sidebar action buttons */
[data-testid="stSidebar"] div.stButton > button {
    background-color: #087A50 !important;
    color: #FFFFFF !important;
    border: 0 !important;
    font-weight: 700 !important;
    border-radius: 9px !important;
}
[data-testid="stSidebar"] div.stButton > button:hover {
    background-color: #075C3D !important;
    color: #FFFFFF !important;
}
.brand {
    font-size: 1.55rem; font-weight: 800; letter-spacing: -0.8px;
    color: var(--green); margin-bottom: 0;
}
.brand-sub { color: var(--muted); font-size: .78rem; margin-top: -4px; }
.eyebrow { color: var(--green); text-transform: uppercase; letter-spacing: 1.4px;
    font-size: .72rem; font-weight: 800; margin-bottom: .35rem; }
.hero {
    background: linear-gradient(90deg, rgba(4,57,39,.94) 0%, rgba(7,92,61,.82) 56%, rgba(7,92,61,.28) 100%), url("data:image/svg+xml;base64,CIVICFIX_HERO_DATA") center/cover no-repeat;
    color: white; padding: 2.2rem 2.4rem; border-radius: 20px;
    box-shadow: 0 12px 30px rgba(7,92,61,.12); margin-bottom: 1.35rem;
}
.hero h1 { color: white; font-size: 2.25rem; line-height: 1.12; margin: 0 0 .6rem 0; }
.hero p { color: #E4F5EC; font-size: 1rem; max-width: 680px; margin-bottom: 0; }
.page-title { font-size: 1.8rem; font-weight: 800; color: var(--ink); letter-spacing: -.7px; }
.page-subtitle { color: var(--muted); margin-top: -.5rem; margin-bottom: 1.25rem; }
.section-heading { font-size: 1.12rem; font-weight: 800; color: var(--ink); margin: .5rem 0 .8rem; }
.metric-card {
    background: white; border: 1px solid var(--line); border-radius: 15px;
    padding: 1rem 1.15rem; min-height: 112px;
}
.metric-label { color: var(--muted); font-size: .82rem; font-weight: 600; }
.metric-value { color: var(--ink); font-size: 1.85rem; font-weight: 800; margin-top: .25rem; }
.metric-note { color: var(--green); font-size: .75rem; margin-top: .1rem; }
.issue-card {
    background: white; border: 1px solid var(--line); border-radius: 15px;
    padding: 1.05rem 1.1rem; margin-bottom: .75rem;
}
.issue-title { color: var(--ink); font-weight: 800; font-size: 1rem; margin-bottom: .25rem; }
.issue-meta { color: var(--muted); font-size: .78rem; margin-bottom: .55rem; }
.issue-body { color: #53635B; font-size: .88rem; }
.status {
    display: inline-block; padding: 4px 9px; border-radius: 20px;
    font-size: .7rem; font-weight: 800; background: #F0F3F1; color: #56645D;
}
.status-green { background: #E5F5EC; color: #087A50; }
.status-yellow { background: #FFF4D8; color: #966A00; }
.status-red { background: #FDE9E7; color: #B33A32; }
.status-blue { background: #E8F0FF; color: #315EAA; }
.info-panel { background: #EAF5EF; border: 1px solid #D5EADF; padding: 1rem 1.1rem; border-radius: 13px; }
div.stButton > button, div.stFormSubmitButton > button {
    background: var(--green); color: white; border: 0; border-radius: 9px;
    font-weight: 700; min-height: 2.55rem;
}
div.stButton > button:hover, div.stFormSubmitButton > button:hover {
    background: var(--green-dark); color: white; border: 0;
}
/* --------------------------------------------------------
   GLOBAL HIGH-CONTRAST FORM CONTROLS
   Fixes pale labels and dark input boxes on light pages.
   -------------------------------------------------------- */
/* Widget labels: text such as Full name, Email address, etc. */
div[data-testid="stWidgetLabel"] p,
div[data-testid="stWidgetLabel"] label,
div[data-testid="stWidgetLabel"] span,
[data-testid="stTextInput"] label,
[data-testid="stTextArea"] label,
[data-testid="stNumberInput"] label,
[data-testid="stSelectbox"] label,
[data-testid="stMultiSelect"] label,
[data-testid="stFileUploader"] label,
[data-testid="stDateInput"] label,
[data-testid="stTimeInput"] label,
[data-testid="stCheckbox"] label,
[data-testid="stRadio"] label,
[data-testid="stSlider"] label {
    color: #172B24 !important;
    opacity: 1 !important;
    font-weight: 700 !important;
}

/* Text, email, password and number fields */
div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea,
div[data-testid="stNumberInput"] input,
div[data-testid="stDateInput"] input,
div[data-testid="stTimeInput"] input {
    background: #FFFFFF !important;
    color: #172B24 !important;
    -webkit-text-fill-color: #172B24 !important;
    border: 1px solid #87968E !important;
    border-radius: 9px !important;
    opacity: 1 !important;
}

/* Placeholder text must also be readable */
div[data-testid="stTextInput"] input::placeholder,
div[data-testid="stTextArea"] textarea::placeholder {
    color: #66756D !important;
    -webkit-text-fill-color: #66756D !important;
    opacity: 1 !important;
}

/* Select boxes and their displayed values */
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div {
    background: #FFFFFF !important;
    color: #172B24 !important;
    border-color: #87968E !important;
}
div[data-testid="stSelectbox"] *,
div[data-testid="stMultiSelect"] * {
    color: #172B24;
}

/* File uploader, checkbox and radio helper text */
div[data-testid="stFileUploader"],
div[data-testid="stFileUploader"] section,
div[data-testid="stFileUploader"] small,
div[data-testid="stCheckbox"] p,
div[data-testid="stRadio"] p,
div[data-testid="stCaptionContainer"] p,
.stMarkdown, .stMarkdown p, .stMarkdown li {
    color: #263B31;
}

/* Focus state: clear green outline */
div[data-testid="stTextInput"] input:focus,
div[data-testid="stTextArea"] textarea:focus,
div[data-testid="stNumberInput"] input:focus {
    border: 2px solid #087A50 !important;
    box-shadow: 0 0 0 2px rgba(8,122,80,.12) !important;
}

hr { border-color: var(--line); }
footer { visibility: hidden; }
.small-muted { color: var(--muted); font-size: .78rem; }
</style>
""".replace("CIVICFIX_HERO_DATA", hero_svg_b64), unsafe_allow_html=True)

# ------------------------------------------------------------
# HELPERS
# ------------------------------------------------------------
def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 310000
    ).hex()
    return hashed, salt

def verify_password(password, stored_hash, salt):
    hashed, _ = hash_password(password, salt)
    return secrets.compare_digest(hashed, stored_hash)

def admin_exists():
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT COUNT(*) FROM users WHERE role = 'admin'"
        ).fetchone()
        return row[0] > 0
    finally:
        conn.close()

def promote_to_admin(email):
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE users SET role='admin' WHERE email=?",
            (email.strip().lower(),)
        )
        conn.commit()
    finally:
        conn.close()

def save_uploaded_file(uploaded_file):
    if uploaded_file is None:
        return None
    extension = Path(uploaded_file.name).suffix.lower()
    filename = f"{uuid.uuid4().hex}{extension}"
    with open(UPLOAD_DIR / filename, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return filename

def display_evidence(image_name=None, video_name=None):
    if image_name:
        path = UPLOAD_DIR / Path(image_name).name
        if path.exists():
            st.image(str(path), use_container_width=True)
    if video_name:
        path = UPLOAD_DIR / Path(video_name).name
        if path.exists():
            st.video(str(path))

def page_header(title, subtitle=None, eyebrow=None):
    if eyebrow:
        st.markdown(f'<div class="eyebrow">{eyebrow}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)

def metric_card(label, value, note=""):
    st.markdown(
        f"""<div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        <div class="metric-note">{note}</div></div>""",
        unsafe_allow_html=True
    )

def status_badge(status):
    s = (status or "").lower()
    css = "status-green" if s in ("verified", "resolved", "completed", "published") else (
        "status-yellow" if s in ("pending", "unverified", "in progress") else (
            "status-red" if s in ("rejected", "critical") else "status-blue"
        )
    )
    return f'<span class="status {css}">{status}</span>'

def get_my_reports(user_id):
    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT * FROM reports WHERE reporter_id=?
               ORDER BY date_submitted DESC""", (user_id,)
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()

def get_report_verification(report_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT verification_status, is_published FROM reports WHERE id=?",
            (report_id,)
        ).fetchone()
        return dict(row) if row else {"verification_status": "Unverified", "is_published": 0}
    finally:
        conn.close()

def set_published(report_id, published):
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE reports SET is_published=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (1 if published else 0, report_id)
        )
        conn.commit()
    finally:
        conn.close()

def get_user_count():
    conn = get_connection()
    try:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        conn.close()

# ------------------------------------------------------------
# CIVICFIX ADMIN UPGRADES: DATABASE MIGRATIONS + HELPERS
# These additions run against the existing SQLite connection.
# No manual editing of database/db.py is required.
# ------------------------------------------------------------
def initialise_admin_upgrades():
    """Safely add new columns/tables without deleting existing records."""
    conn = get_connection()
    try:
        report_columns = {
            row[1] for row in conn.execute("PRAGMA table_info(reports)").fetchall()
        }
        additions = {
            "assigned_to": "TEXT",
            "assigned_at": "TEXT",
            "resolution_notes": "TEXT",
            "completion_evidence": "TEXT",
            "resolved_at": "TEXT",
            "resident_confirmed": "INTEGER NOT NULL DEFAULT 0",
            "resident_confirmed_at": "TEXT",
        }
        for column, definition in additions.items():
            if column not in report_columns:
                conn.execute(f"ALTER TABLE reports ADD COLUMN {column} {definition}")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS report_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_id INTEGER NOT NULL,
                updated_by INTEGER,
                status TEXT,
                progress_note TEXT,
                assigned_to TEXT,
                evidence_file TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS broadcasts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                category TEXT NOT NULL,
                impact_level TEXT NOT NULL,
                location TEXT,
                source_name TEXT,
                source_url TEXT,
                created_by INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                expires_at TEXT,
                is_active INTEGER NOT NULL DEFAULT 1
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vendor_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                business_name TEXT NOT NULL,
                contact_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT NOT NULL,
                business_address TEXT NOT NULL,
                service_areas TEXT NOT NULL,
                service_categories TEXT NOT NULL,
                services_description TEXT NOT NULL,
                years_experience INTEGER DEFAULT 0,
                registration_type TEXT NOT NULL,
                registration_number TEXT,
                qualifications TEXT,
                portfolio TEXT,
                public_contact INTEGER NOT NULL DEFAULT 0,
                application_status TEXT NOT NULL DEFAULT 'Pending Review',
                admin_notes TEXT,
                reviewed_by INTEGER,
                reviewed_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        vendor_columns = {row[1] for row in conn.execute("PRAGMA table_info(vendor_profiles)").fetchall()}
        if "registration_source" not in vendor_columns:
            conn.execute("ALTER TABLE vendor_profiles ADD COLUMN registration_source TEXT NOT NULL DEFAULT 'Self-registration'")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS vendor_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor_id INTEGER NOT NULL,
                document_type TEXT NOT NULL,
                file_name TEXT NOT NULL,
                uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(vendor_id) REFERENCES vendor_profiles(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vendor_assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_id INTEGER NOT NULL,
                vendor_id INTEGER NOT NULL,
                assigned_by INTEGER NOT NULL,
                instructions TEXT,
                agreed_fee TEXT,
                status TEXT NOT NULL DEFAULT 'Offered',
                vendor_response TEXT,
                progress_note TEXT,
                completion_evidence TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vendor_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                review_text TEXT NOT NULL,
                is_visible INTEGER NOT NULL DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(vendor_id, user_id),
                FOREIGN KEY(vendor_id) REFERENCES vendor_profiles(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        conn.close()


def get_active_broadcasts():
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT * FROM broadcasts
            WHERE is_active = 1
              AND (expires_at IS NULL OR expires_at = '' OR expires_at > CURRENT_TIMESTAMP)
            ORDER BY
              CASE impact_level
                WHEN 'Critical' THEN 1 WHEN 'High' THEN 2
                WHEN 'Moderate' THEN 3 ELSE 4 END,
              created_at DESC
        """).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def save_broadcast(title, message, category, impact_level, location,
                   source_name, source_url, expires_at, admin_id):
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO broadcasts
            (title, message, category, impact_level, location,
             source_name, source_url, expires_at, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (title, message, category, impact_level, location,
              source_name, source_url, expires_at, admin_id))
        conn.commit()
    finally:
        conn.close()


def deactivate_broadcast(broadcast_id):
    conn = get_connection()
    try:
        conn.execute("UPDATE broadcasts SET is_active=0 WHERE id=?", (broadcast_id,))
        conn.commit()
    finally:
        conn.close()


def save_resolution_update(report_id, admin_id, status, priority,
                            assigned_to, note, evidence_filename):
    conn = get_connection()
    try:
        conn.execute("""
            UPDATE reports
            SET status = ?, priority = ?,
                assigned_to = ?,
                assigned_at = CASE
                    WHEN ? <> '' AND (assigned_at IS NULL OR assigned_at = '')
                    THEN CURRENT_TIMESTAMP ELSE assigned_at END,
                resolution_notes = ?,
                completion_evidence = COALESCE(?, completion_evidence),
                resolved_at = CASE
                    WHEN ? = 'Resolved' THEN CURRENT_TIMESTAMP
                    ELSE NULL END,
                resident_confirmed = CASE
                    WHEN ? = 'Resolved' THEN resident_confirmed ELSE 0 END,
                resident_confirmed_at = CASE
                    WHEN ? = 'Resolved' THEN resident_confirmed_at ELSE NULL END,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (status, priority, assigned_to, assigned_to, note,
              evidence_filename, status, status, status, report_id))
        conn.execute("""
            INSERT INTO report_activity
            (report_id, updated_by, status, progress_note, assigned_to, evidence_file)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (report_id, admin_id, status, note, assigned_to, evidence_filename))
        conn.commit()
    finally:
        conn.close()


def confirm_report_resolution(report_id, reporter_id):
    conn = get_connection()
    try:
        cursor = conn.execute("""
            UPDATE reports
            SET resident_confirmed=1, resident_confirmed_at=CURRENT_TIMESTAMP
            WHERE id=? AND reporter_id=? AND status='Resolved'
        """, (report_id, reporter_id))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def get_report_activity(report_id):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT * FROM report_activity
            WHERE report_id=? ORDER BY created_at DESC
        """, (report_id,)).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def build_risk_intelligence():
    """Create transparent, rule-based early-risk signals from existing reports.

    This is an operational screening score, not a trained predictive model.
    It uses report recurrence, unresolved share, priority and recent activity.
    """
    conn = get_connection()
    try:
        df = pd.read_sql_query("SELECT * FROM reports", conn)
    finally:
        conn.close()

    required = {"category", "location", "status", "priority", "date_submitted"}
    missing = required.difference(df.columns)
    if missing or df.empty:
        return pd.DataFrame(), f"Not enough report data. Missing fields: {', '.join(sorted(missing))}" if missing else "No reports have been submitted yet."

    df["location"] = df["location"].fillna("Unknown location").astype(str).str.strip()
    df["category"] = df["category"].fillna("Uncategorised").astype(str).str.strip()
    df["status_norm"] = df["status"].fillna("Pending").astype(str).str.lower()
    df["priority_norm"] = df["priority"].fillna("Medium").astype(str).str.lower()
    df["submitted_dt"] = pd.to_datetime(df["date_submitted"], errors="coerce")
    cutoff = pd.Timestamp.now() - pd.Timedelta(days=30)

    rows = []
    for (location, category), group in df.groupby(["location", "category"], dropna=False):
        count = len(group)
        unresolved_share = (group["status_norm"] != "resolved").mean()
        high_share = group["priority_norm"].isin(["high", "critical"]).mean()
        recent_count = int((group["submitted_dt"] >= cutoff).sum())

        recurrence_points = 0 if count == 1 else 15 if count == 2 else 30
        unresolved_points = round(25 * unresolved_share)
        priority_points = round(25 * high_share)
        recent_points = min(20, recent_count * 5)
        score = min(100, recurrence_points + unresolved_points + priority_points + recent_points)
        level = "Critical" if score >= 75 else "High" if score >= 55 else "Moderate" if score >= 30 else "Low"
        rows.append({
            "Location": location,
            "Issue category": category,
            "Reports": count,
            "Unresolved": int((group["status_norm"] != "resolved").sum()),
            "High/Critical priority": int(group["priority_norm"].isin(["high", "critical"]).sum()),
            "Reports in last 30 days": recent_count,
            "Early-risk score": score,
            "Signal level": level,
            "Suggested attention": (
                "Urgent field assessment" if level == "Critical" else
                "Prioritise inspection" if level == "High" else
                "Monitor and review" if level == "Moderate" else
                "Routine monitoring"
            ),
        })

    result = pd.DataFrame(rows)
    if not result.empty:
        result = result.sort_values(["Early-risk score", "Reports"], ascending=False).reset_index(drop=True)
    return result, None


def build_reports_excel():
    """Export all report columns and an outstanding-only worksheet."""
    conn = get_connection()
    try:
        reports_df = pd.read_sql_query(
            "SELECT * FROM reports ORDER BY date_submitted DESC", conn
        )
    finally:
        conn.close()

    if "status" in reports_df.columns:
        outstanding_df = reports_df[
            reports_df["status"].fillna("").str.lower() != "resolved"
        ].copy()
    else:
        outstanding_df = reports_df.copy()

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        reports_df.to_excel(writer, sheet_name="All Reports", index=False)
        outstanding_df.to_excel(writer, sheet_name="Outstanding Reports", index=False)
        for sheet in writer.book.worksheets:
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for column_cells in sheet.columns:
                max_length = max(
                    (len(str(cell.value)) if cell.value is not None else 0)
                    for cell in column_cells
                )
                sheet.column_dimensions[column_cells[0].column_letter].width = min(max(max_length + 2, 12), 45)
    output.seek(0)
    return output.getvalue()


def display_broadcasts():
    alerts = get_active_broadcasts()
    if not alerts:
        return
    st.markdown("### 📢 CivicFix public alerts")
    for alert in alerts:
        message = (
            f"**{alert['title']}**\n\n{alert['message']}\n\n"
            f"Category: {alert.get('category') or 'General'} · "
            f"Impact: {alert.get('impact_level') or 'General'} · "
            f"Affected area: {alert.get('location') or 'Not specified'}"
        )
        level = alert.get("impact_level", "General")
        if level == "Critical":
            st.error(message)
        elif level == "High":
            st.warning(message)
        else:
            st.info(message)
        source = alert.get("source_name")
        if source:
            st.caption(f"Information source: {source}")
        if alert.get("source_url"):
            st.link_button("View information source", alert["source_url"])


# Apply safe, repeatable schema updates at application startup.
initialise_admin_upgrades()

VENDOR_DOC_DIR = UPLOAD_DIR / "vendor_documents"
VENDOR_DOC_DIR.mkdir(parents=True, exist_ok=True)


def save_vendor_document(uploaded_file):
    if uploaded_file is None:
        return None
    suffix = Path(uploaded_file.name).suffix.lower()
    allowed = {".pdf", ".jpg", ".jpeg", ".png"}
    if suffix not in allowed:
        raise ValueError("Documents must be PDF, JPG or PNG files.")
    if uploaded_file.size > 5 * 1024 * 1024:
        raise ValueError("Each document must be 5 MB or smaller.")
    safe_name = f"{uuid.uuid4().hex}{suffix}"
    (VENDOR_DOC_DIR / safe_name).write_bytes(uploaded_file.getvalue())
    return safe_name


def get_vendor_for_user(user_id):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM vendor_profiles WHERE user_id=?", (user_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_verified_vendors(search_text="", category="All", area=""):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT v.*, u.full_name AS account_name
            FROM vendor_profiles v JOIN users u ON u.id=v.user_id
            WHERE v.application_status='Verified'
            ORDER BY v.business_name COLLATE NOCASE
        """).fetchall()
        vendors = [dict(r) for r in rows]
        filtered = []
        for v in vendors:
            haystack = " ".join([v.get("business_name") or "", v.get("services_description") or "", v.get("service_categories") or "", v.get("service_areas") or ""]).lower()
            if search_text and search_text.lower() not in haystack:
                continue
            if category != "All" and category.lower() not in (v.get("service_categories") or "").lower():
                continue
            if area and area.lower() not in (v.get("service_areas") or "").lower():
                continue
            filtered.append(v)
        return filtered
    finally:
        conn.close()


def get_vendor_review_summary(vendor_id):
    conn = get_connection()
    try:
        row = conn.execute("""SELECT COUNT(*) AS review_count, ROUND(AVG(rating), 1) AS average_rating
            FROM vendor_reviews WHERE vendor_id=? AND is_visible=1""", (vendor_id,)).fetchone()
        return dict(row) if row else {"review_count": 0, "average_rating": None}
    finally:
        conn.close()


def get_vendor_reviews(vendor_id, include_hidden=False):
    conn = get_connection()
    try:
        sql = """SELECT vr.*, u.full_name AS reviewer_name FROM vendor_reviews vr
                 JOIN users u ON u.id=vr.user_id WHERE vr.vendor_id=?"""
        if not include_hidden:
            sql += " AND vr.is_visible=1"
        sql += " ORDER BY vr.created_at DESC"
        return [dict(r) for r in conn.execute(sql, (vendor_id,)).fetchall()]
    finally:
        conn.close()


def get_user_vendor_review(vendor_id, user_id):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM vendor_reviews WHERE vendor_id=? AND user_id=?", (vendor_id, user_id)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def save_vendor_review(vendor_id, user_id, rating, review_text):
    conn = get_connection()
    try:
        vendor = conn.execute("SELECT user_id, application_status FROM vendor_profiles WHERE id=?", (vendor_id,)).fetchone()
        if not vendor or vendor["application_status"] != "Verified":
            raise ValueError("Only currently verified vendors can receive reviews.")
        if int(vendor["user_id"]) == int(user_id):
            raise ValueError("You cannot review your own business.")
        conn.execute("""INSERT INTO vendor_reviews (vendor_id,user_id,rating,review_text)
            VALUES (?,?,?,?) ON CONFLICT(vendor_id,user_id) DO UPDATE SET
            rating=excluded.rating, review_text=excluded.review_text,
            is_visible=1, updated_at=CURRENT_TIMESTAMP""",
            (vendor_id, user_id, int(rating), review_text.strip()))
        conn.commit()
    finally:
        conn.close()


def set_vendor_review_visibility(review_id, visible):
    conn = get_connection()
    try:
        conn.execute("UPDATE vendor_reviews SET is_visible=? WHERE id=?", (int(visible), review_id))
        conn.commit()
    finally:
        conn.close()


def get_vendor_documents(vendor_id):
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM vendor_documents WHERE vendor_id=? ORDER BY id", (vendor_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_vendor_assignments(vendor_id=None):
    conn = get_connection()
    try:
        sql = """SELECT a.*, r.category, r.location, r.description, v.business_name
                 FROM vendor_assignments a
                 JOIN reports r ON r.id=a.report_id
                 JOIN vendor_profiles v ON v.id=a.vendor_id"""
        args = ()
        if vendor_id is not None:
            sql += " WHERE a.vendor_id=?"
            args = (vendor_id,)
        sql += " ORDER BY a.created_at DESC"
        return [dict(r) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


def save_vendor_application(user_id, data, documents):
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM vendor_profiles WHERE user_id=?", (user_id,)).fetchone()
        values = (data["business_name"], data["contact_name"], data["email"], data["phone"],
                  data["business_address"], data["service_areas"], data["service_categories"],
                  data["services_description"], data["years_experience"], data["registration_type"],
                  data["registration_number"], data["qualifications"], data["portfolio"], data["public_contact"])
        if existing:
            vendor_id = existing[0]
            conn.execute("""UPDATE vendor_profiles SET business_name=?,contact_name=?,email=?,phone=?,
                business_address=?,service_areas=?,service_categories=?,services_description=?,years_experience=?,
                registration_type=?,registration_number=?,qualifications=?,portfolio=?,public_contact=?,
                application_status='Pending Review',admin_notes=NULL,updated_at=CURRENT_TIMESTAMP WHERE id=?""", values + (vendor_id,))
        else:
            cur = conn.execute("""INSERT INTO vendor_profiles
                (user_id,business_name,contact_name,email,phone,business_address,service_areas,service_categories,
                 services_description,years_experience,registration_type,registration_number,qualifications,portfolio,public_contact)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (user_id,) + values)
            vendor_id = cur.lastrowid
        for doc_type, filename in documents:
            conn.execute("INSERT INTO vendor_documents (vendor_id,document_type,file_name) VALUES (?,?,?)", (vendor_id, doc_type, filename))
        conn.commit()
        return vendor_id
    finally:
        conn.close()


def review_vendor(vendor_id, decision, notes, admin_id):
    conn = get_connection()
    try:
        row = conn.execute("SELECT user_id FROM vendor_profiles WHERE id=?", (vendor_id,)).fetchone()
        if not row:
            return False
        conn.execute("""UPDATE vendor_profiles SET application_status=?,admin_notes=?,reviewed_by=?,
            reviewed_at=CURRENT_TIMESTAMP,updated_at=CURRENT_TIMESTAMP WHERE id=?""",
            (decision, notes, admin_id, vendor_id))
        # A vendor gets contractor permissions only after approval; a rejected/suspended vendor loses them.
        conn.execute("UPDATE users SET role=? WHERE id=?", ("contractor" if decision == "Verified" else "user", row[0]))
        conn.commit()
        return True
    finally:
        conn.close()


def create_vendor_assignment(report_id, vendor_id, admin_id, instructions, agreed_fee):
    conn = get_connection()
    try:
        conn.execute("""INSERT INTO vendor_assignments (report_id,vendor_id,assigned_by,instructions,agreed_fee)
            VALUES (?,?,?,?,?)""", (report_id, vendor_id, admin_id, instructions, agreed_fee))
        conn.commit()
    finally:
        conn.close()


def update_vendor_assignment(assignment_id, status, response, progress, evidence):
    conn = get_connection()
    try:
        conn.execute("""UPDATE vendor_assignments SET status=?,vendor_response=?,progress_note=?,
            completion_evidence=COALESCE(?,completion_evidence),updated_at=CURRENT_TIMESTAMP WHERE id=?""",
            (status, response, progress, evidence, assignment_id))
        conn.commit()
    finally:
        conn.close()

# ------------------------------------------------------------
# SIDEBAR NAVIGATION
# ------------------------------------------------------------
user = st.session_state.user
role = user["role"] if user else None

with st.sidebar:
    st.markdown('<div class="brand">◈ CivicFix</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">Better communities, together.</div>', unsafe_allow_html=True)
    st.divider()

    if user:
        st.markdown(f"**{user.get('full_name') or user['email']}**")
        st.caption(f"{role.title()} account")
        st.divider()

    if not user:
        nav_items = ["Community", "Community News", "Verified Vendors", "Login", "Register", "Admin Setup"]
    elif role == "admin":
        nav_items = [
            "Admin Overview", "Manage Reports", "Reports Export", "Risk Intelligence",
            "Broadcast Centre", "Vendor Management", "Publish News", "Community", "Community News", "Verified Vendors", "Hotspot Monitor"
        ]
    elif role == "contractor":
        nav_items = ["Contractor Workspace", "Community", "Community News", "Verified Vendors"]
    else:
        nav_items = ["Community", "Report an Issue", "My Reports", "Community News", "Verified Vendors", "Vendor Application"]

    if st.session_state.page not in nav_items:
        st.session_state.page = nav_items[0]

    selected = st.radio(
        "WORKSPACE", nav_items,
        index=nav_items.index(st.session_state.page),
        label_visibility="collapsed"
    )
    st.session_state.page = selected

    st.divider()
    st.session_state.demo_mode = st.toggle(
        "Show demonstration content",
        value=st.session_state.demo_mode,
        help="Displays fictional Ilorin examples. Demo records are never saved to the database."
    )
    if st.session_state.demo_mode:
        st.caption("DEMO MODE ON · Sample content only")
    if user:
        if st.button("＋  Report an issue", use_container_width=True):
            if role == "admin":
                st.session_state.page = "Manage Reports"
            else:
                st.session_state.page = "Report an Issue"
            st.rerun()
        if st.button("Log out", use_container_width=True):
            st.session_state.user = None
            st.session_state.page = "Community"
            st.rerun()
    else:
        st.caption("Report local problems. Follow verified updates. Help improve your community.")

page = st.session_state.page

# ------------------------------------------------------------
# COMMUNITY HOME
# ------------------------------------------------------------
if page == "Community":
    display_broadcasts()
    reports = get_public_reports()
    news = get_public_news()
    if st.session_state.demo_mode:
        reports = list(reports) + DEMO_REPORTS
        news = list(news) + DEMO_NEWS
        st.info("DEMO MODE: Fictional sample reports and news for Ilorin are displayed. They are not verified real incidents.")

    st.markdown("""
    <div class="hero">
      <div class="eyebrow" style="color:#BCEBD3">YOUR COMMUNITY. YOUR VOICE.</div>
      <h1>Let's fix what matters<br>in our communities.</h1>
      <p>Report infrastructure problems, follow verified updates and help make your neighbourhood safer and better informed.</p>
    </div>
    """, unsafe_allow_html=True)

    a, b, c = st.columns(3)
    with a: metric_card("Verified community reports", len(reports), "Publicly confirmed issues")
    with b: metric_card("Published updates", len(news), "News and infrastructure alerts")
    with c: metric_card("Your role", role.title() if role else "Visitor", "Civic participation starts here")

    st.write("")
    left, right = st.columns([1.65, 1])
    with left:
        st.markdown('<div class="section-heading">Recently verified issues</div>', unsafe_allow_html=True)
        if not reports:
            st.info("No verified community reports have been published yet.")
        else:
            for report in reports[:6]:
                with st.container(border=True):
                    top1, top2 = st.columns([4, 1])
                    with top1:
                        st.markdown(f'<div class="issue-title">{report["category"]}</div>', unsafe_allow_html=True)
                        st.markdown(f'<div class="issue-meta">📍 {report["location"]} · {report["date_submitted"]}</div>', unsafe_allow_html=True)
                    with top2:
                        st.markdown(status_badge("DEMO SAMPLE" if str(report.get("id", "")).startswith("DEMO-") else "Verified"), unsafe_allow_html=True)
                    st.write(report["description"])
                    display_evidence(report.get("image_name"), report.get("video_name"))
    with right:
        st.markdown('<div class="section-heading">Latest community updates</div>', unsafe_allow_html=True)
        if not news:
            st.info("Verified community news and alerts will appear here.")
        for post in news[:5]:
            with st.container(border=True):
                st.markdown(f"**{post['title']}**")
                st.caption(f"{post.get('post_type', post.get('type', 'Update'))} · {post.get('location') or 'Community update'}")
                st.write(post["body"][:240] + ("…" if len(post["body"]) > 240 else ""))
        st.markdown('<div class="info-panel"><b>Travel and safety reminder</b><br><span class="small-muted">Conditions can change quickly. Use CivicFix reports as public-awareness information and confirm local conditions before travelling.</span></div>', unsafe_allow_html=True)

    if not user:
        st.info("Create an account or log in to submit a report and track your submissions.")
    st.divider()
    st.markdown("### Need a trusted professional?")
    st.write("Browse CivicFix-approved service providers for personal projects and repairs.")
    if st.button("Browse verified vendors", key="community_vendor_directory"):
        st.session_state.page = "Verified Vendors"
        st.rerun()

# ------------------------------------------------------------
# REGISTRATION
# ------------------------------------------------------------
elif page == "Register":
    page_header("Create your account", "Join your community and help make local problems visible.", "GET STARTED")
    with st.container(border=True):
        with st.form("registration_form"):
            full_name = st.text_input("Full name")
            email = st.text_input("Email address")
            password = st.text_input("Password", type="password", help="Use at least 8 characters.")
            confirm = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button("Create account", use_container_width=True)
        if submitted:
            if not full_name.strip() or not email.strip():
                st.error("Please complete your name and email.")
            elif "@" not in email or "." not in email:
                st.error("Enter a valid email address.")
            elif len(password) < 8:
                st.error("Password must contain at least 8 characters.")
            elif password != confirm:
                st.error("Your passwords do not match.")
            else:
                pw_hash, salt = hash_password(password)
                created = create_user(email.strip().lower(), pw_hash, salt, full_name.strip())
                if created:
                    st.session_state.login_email = email.strip().lower()
                    st.success("Account created. You can now log in.")
                    st.session_state.page = "Login"
                    st.rerun()
                else:
                    st.error("An account with this email already exists.")

# ------------------------------------------------------------
# LOGIN
# ------------------------------------------------------------
elif page == "Login":
    page_header("Welcome back", "Log in to continue to your CivicFix workspace.", "ACCOUNT ACCESS")
    with st.container(border=True):
        with st.form("login_form"):
            email = st.text_input("Email address", value=st.session_state.login_email)
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in", use_container_width=True)
        if submitted:
            account = get_user_by_email(email)
            if account and account.get("password_hash") and verify_password(
                password, account["password_hash"], account["password_salt"]
            ):
                st.session_state.user = account
                st.session_state.page = "Admin Overview" if account["role"] == "admin" else (
                    "Contractor Workspace" if account["role"] == "contractor" else "Community"
                )
                st.rerun()
            else:
                st.error("Incorrect email or password.")
    st.caption("Google sign-in is not enabled in this version.")

# ------------------------------------------------------------
# INITIAL ADMIN SETUP
# ------------------------------------------------------------
elif page == "Admin Setup":
    page_header("Administrator setup", "Set up administrator access for your CivicFix account.", "SECURE ACCOUNT SETUP")
    setup_key = os.getenv("CIVICFIX_ADMIN_SETUP_KEY")

    if not setup_key:
        st.error("Set CIVICFIX_ADMIN_SETUP_KEY in your .env file before continuing.")
    elif admin_exists():
        st.success("An administrator account already exists in this database.")
        st.info(
            "If you already registered with your own email address, you do not need to create another account. "
            "Use this secure option to change that existing account's role to Administrator."
        )
        with st.form("promote_existing_admin_form"):
            promote_email = st.text_input("Email address of your existing CivicFix account")
            supplied_key = st.text_input("Administrator setup key", type="password")
            promote_submit = st.form_submit_button("Make this account an administrator")

        if promote_submit:
            normalized_email = promote_email.strip().lower()
            if not secrets.compare_digest(supplied_key, setup_key):
                st.error("Incorrect setup key.")
            elif not normalized_email:
                st.error("Enter the email address you use to log in to CivicFix.")
            else:
                existing = get_user_by_email(normalized_email)
                if not existing:
                    st.error("No account was found with that email. Register that account first, then try again.")
                elif existing.get("role") == "admin":
                    st.success("This account is already an administrator. Log out and log in again to refresh your access.")
                    st.session_state.login_email = normalized_email
                else:
                    promote_to_admin(normalized_email)
                    st.success("Your existing account has been promoted to Administrator. Log in again to open the Admin Overview.")
                    st.session_state.user = None
                    st.session_state.login_email = normalized_email
                    st.session_state.page = "Login"
                    st.rerun()
    else:
        st.caption("No administrator account exists yet. Create the first one below.")
        with st.form("admin_setup_form"):
            email = st.text_input("Administrator email")
            name = st.text_input("Administrator name")
            password = st.text_input("Administrator password", type="password")
            supplied_key = st.text_input("Setup key", type="password")
            submit = st.form_submit_button("Create administrator")
        if submit:
            normalized_email = email.strip().lower()
            if not secrets.compare_digest(supplied_key, setup_key):
                st.error("Incorrect setup key.")
            elif not normalized_email or not name.strip() or len(password) < 8:
                st.error("Complete all fields. Password must be at least 8 characters.")
            else:
                existing = get_user_by_email(normalized_email)
                if existing:
                    promote_to_admin(normalized_email)
                else:
                    pw_hash, salt = hash_password(password)
                    if create_user(normalized_email, pw_hash, salt, name.strip()):
                        promote_to_admin(normalized_email)
                    else:
                        st.error("Could not create administrator.")
                        st.stop()
                st.success("Administrator account is ready. Log in with this email and password.")
                st.session_state.login_email = normalized_email
                st.session_state.page = "Login"
                st.rerun()

# ------------------------------------------------------------
# REPORT SUBMISSION
# ------------------------------------------------------------
elif page == "Report an Issue":
    if not user:
        st.warning("Please log in before submitting a report.")
    else:
        page_header("Report a community problem", "Give clear details and attach evidence so the issue can be reviewed.", "MAKE A REPORT")
        with st.container(border=True):
            with st.form("report_form"):
                category = st.selectbox("Problem category *", [
                    "Select a problem category",
                    "Damaged Road", "Blocked Drainage", "Waste Accumulation",
                    "Flooding", "Broken Streetlight", "Water Supply Problem", "Unsafe Public Facility", "Other"
                ])
                location = st.text_input("Location", placeholder="e.g. Tanke, Ilorin")
                description = st.text_area("Describe the problem", height=130)
                st.markdown("**Location coordinates (optional)**")
                consent = st.checkbox("I confirm that I understand and consent to the location information being used for this report. *")
                lat, lon = None, None
                if consent:
                    st.caption("Enter coordinates from your device's location service. This form does not capture GPS automatically.")
                    x, y = st.columns(2)
                    with x:
                        lat = st.number_input("Latitude", min_value=-90.0, max_value=90.0, value=0.0, format="%.6f")
                    with y:
                        lon = st.number_input("Longitude", min_value=-180.0, max_value=180.0, value=0.0, format="%.6f")
                st.markdown("**Supporting evidence**")
                image_file = st.file_uploader(
                    "Upload an image * (required, maximum 1 MB)",
                    type=["jpg", "jpeg", "png"],
                    max_upload_size=1,
                )
                video_file = st.file_uploader(
                    "Upload a video (optional, maximum 10 MB)",
                    type=["mp4", "mov", "avi", "mkv"],
                    max_upload_size=10,
                )
                submitted = st.form_submit_button("Submit report", use_container_width=True)
            if submitted:
                image_size = image_file.size if image_file is not None else 0
                video_size = video_file.size if video_file is not None else 0

                if category == "Select a problem category":
                    st.error("Please select a problem category.")
                elif not location.strip():
                    st.error("Please enter the problem location.")
                elif not description.strip():
                    st.error("Please describe the problem.")
                elif image_file is None:
                    st.error("Please upload an image. An image is required for every report.")
                elif not consent:
                    st.error("Please confirm your consent to the use of location information before submitting.")
                elif image_size > MAX_IMAGE_BYTES:
                    st.error("The image is too large. Please upload an image of 1 MB or less.")
                elif video_file is not None and video_size > MAX_VIDEO_BYTES:
                    st.error("The video is too large. Please upload a video of 10 MB or less.")
                elif consent and lat == 0 and lon == 0:
                    st.error("The coordinates appear to be empty. Enter the correct coordinates.")
                else:
                    image_name = save_uploaded_file(image_file)
                    video_name = save_uploaded_file(video_file)
                    save_report(
                        category, location.strip(), description.strip(),
                        image_name, video_name, user["id"],
                        lat if consent else None, lon if consent else None, consent
                    )
                    st.success("Your report has been submitted and is awaiting administrator verification.")
                    st.session_state.page = "My Reports"
                    st.rerun()

# ------------------------------------------------------------
# MY REPORTS
# ------------------------------------------------------------
elif page == "My Reports":
    if not user:
        st.warning("Please log in to view your reports.")
    else:
        page_header("My reports", "Manage and track the community issues you have submitted.", "YOUR ACTIVITY")
        reports = get_my_reports(user["id"])
        total = len(reports)
        in_progress = sum(r["status"] == "In Progress" for r in reports)
        pending = sum(r["status"] == "Pending" for r in reports)
        completed = sum(r["status"] == "Resolved" for r in reports)
        a, b, c, d = st.columns(4)
        with a: metric_card("Total reports", total)
        with b: metric_card("In progress", in_progress)
        with c: metric_card("Pending", pending)
        with d: metric_card("Resolved", completed)
        st.write("")
        query = st.text_input("Search your reports", placeholder="Search by issue or location...")
        status_filter = st.selectbox("Filter by status", ["All", "Pending", "In Progress", "Resolved"])
        filtered = reports
        if query:
            filtered = [r for r in filtered if query.lower() in (r["category"] + " " + r["location"] + " " + r["description"]).lower()]
        if status_filter != "All":
            filtered = [r for r in filtered if r["status"] == status_filter]
        if not filtered:
            st.info("No reports match your search. Submit a report to get started.")
        for report in filtered:
            verification = report.get("verification_status", "Unverified")
            with st.container(border=True):
                top, badge = st.columns([4, 1])
                with top:
                    st.markdown(f"**{report['category']}**")
                    st.caption(f"📍 {report['location']} · Submitted {report.get('date_submitted', report.get('date', 'Demo date'))}")
                with badge:
                    st.markdown(status_badge(report["status"]), unsafe_allow_html=True)
                st.write(report["description"])
                st.caption(f"Verification: {verification}")
                if report.get("image_name") or report.get("video_name"):
                    with st.expander("View submitted evidence"):
                        display_evidence(report.get("image_name"), report.get("video_name"))
                st.progress(1.0 if report["status"] == "Resolved" else 0.65 if report["status"] == "In Progress" else 0.15)
                st.caption(f"Resolution progress: {report['status']}")
                if report["status"] == "Resolved":
                    if report.get("completion_evidence"):
                        with st.expander("View completion evidence"):
                            display_evidence(report.get("completion_evidence"), None)
                    if report.get("resident_confirmed"):
                        st.success("You confirmed that this issue has been fixed.")
                    else:
                        if st.button("Confirm that this issue has been fixed", key=f"confirm_resolution_{report['id']}"):
                            if confirm_report_resolution(report["id"], user["id"]):
                                st.success("Thank you. Your confirmation has been recorded.")
                                st.rerun()
                            else:
                                st.error("We could not record your confirmation. Please refresh and try again.")

# ------------------------------------------------------------
# VENDOR APPLICATION
# ------------------------------------------------------------
elif page == "Vendor Application":
    if not user:
        st.warning("Please create a CivicFix account or log in before applying as a vendor.")
    elif role == "admin":
        st.info("Administrators manage vendor applications from Vendor Management.")
    else:
        page_header("Apply to become a CivicFix vendor", "Tell us about your business and upload evidence for administrator review.", "SERVICE PROVIDER REGISTRATION")
        existing_vendor = get_vendor_for_user(user["id"])
        if existing_vendor:
            st.info(f"Application status: {existing_vendor['application_status']}")
            if existing_vendor.get("admin_notes"):
                st.caption(f"Administrator feedback: {existing_vendor['admin_notes']}")
        st.warning("Submitting documents does not automatically make a business verified. An administrator must review and approve the application.")
        with st.form("vendor_application_form"):
            business_name = st.text_input("Business / trading name", value=(existing_vendor or {}).get("business_name", ""))
            contact_name = st.text_input("Owner / authorised representative", value=(existing_vendor or {}).get("contact_name", user.get("full_name", "")))
            vendor_email = st.text_input("Business email", value=(existing_vendor or {}).get("email", user.get("email", "")))
            phone = st.text_input("Business phone number", value=(existing_vendor or {}).get("phone", ""))
            business_address = st.text_area("Business address", value=(existing_vendor or {}).get("business_address", ""))
            service_areas = st.text_input("Areas served", value=(existing_vendor or {}).get("service_areas", ""), placeholder="e.g. Tanke, Sango, Ilorin West")
            categories = st.multiselect("Services offered", ["Road repairs", "Plumbing", "Electrical services", "Waste management", "Drainage / flood control", "Building / civil works", "Environmental services", "Welding / fabrication", "Pest control", "Other"], default=[x.strip() for x in (existing_vendor or {}).get("service_categories", "").split(",") if x.strip()])
            services_description = st.text_area("Describe your services and capacity", value=(existing_vendor or {}).get("services_description", ""))
            years_experience = st.number_input("Years of experience", min_value=0, max_value=80, value=int((existing_vendor or {}).get("years_experience") or 0))
            registration_type = st.selectbox("Business registration / legal status", ["CAC Business Name", "CAC Limited Company", "Registered Cooperative", "Sole proprietor / artisan (not CAC registered)", "Other"])
            registration_number = st.text_input("CAC / registration number (if applicable)", value=(existing_vendor or {}).get("registration_number", ""))
            qualifications = st.text_area("Professional licences, trade certificates and staff qualifications", value=(existing_vendor or {}).get("qualifications", ""))
            portfolio = st.text_area("Previous projects, references or portfolio links", value=(existing_vendor or {}).get("portfolio", ""))
            st.markdown("**Upload supporting documents**")
            cac_doc = st.file_uploader("CAC / business registration document (where applicable)", type=["pdf", "jpg", "jpeg", "png"], key="vendor_cac_doc")
            licence_doc = st.file_uploader("Trade licence / professional certificate (if applicable)", type=["pdf", "jpg", "jpeg", "png"], key="vendor_licence_doc")
            identity_doc = st.file_uploader("Owner / representative identity evidence", type=["pdf", "jpg", "jpeg", "png"], key="vendor_identity_doc")
            address_doc = st.file_uploader("Business address evidence (optional)", type=["pdf", "jpg", "jpeg", "png"], key="vendor_address_doc")
            portfolio_doc = st.file_uploader("Work portfolio / reference evidence (optional)", type=["pdf", "jpg", "jpeg", "png"], key="vendor_portfolio_doc")
            public_contact = st.checkbox("I agree that my business phone, email and service areas may be displayed publicly after approval.", value=bool((existing_vendor or {}).get("public_contact", 0)))
            accuracy = st.checkbox("I confirm that the information and documents submitted are genuine and I am authorised to represent this business.")
            submitted = st.form_submit_button("Submit vendor application", use_container_width=True)
        if submitted:
            if not all([business_name.strip(), contact_name.strip(), vendor_email.strip(), phone.strip(), business_address.strip(), service_areas.strip(), categories, services_description.strip()]):
                st.error("Please complete all required business and service details.")
            elif not accuracy or not public_contact:
                st.error("Please confirm the accuracy declaration and public business-contact consent. Contact details will only be displayed after approval.")
            elif registration_type.startswith("CAC") and not (cac_doc or (existing_vendor and get_vendor_documents(existing_vendor["id"]))):
                st.error("Please upload the relevant CAC registration document.")
            else:
                try:
                    uploads = []
                    for label, file_obj in [("Business registration", cac_doc), ("Professional licence", licence_doc), ("Identity evidence", identity_doc), ("Address evidence", address_doc), ("Portfolio evidence", portfolio_doc)]:
                        if file_obj:
                            saved = save_vendor_document(file_obj)
                            uploads.append((label, saved))
                    if not identity_doc and not (existing_vendor and any(d["document_type"] == "Identity evidence" for d in get_vendor_documents(existing_vendor["id"]))):
                        st.error("Please upload identity evidence for the owner or representative.")
                    else:
                        save_vendor_application(user["id"], {
                            "business_name": business_name.strip(), "contact_name": contact_name.strip(),
                            "email": vendor_email.strip(), "phone": phone.strip(), "business_address": business_address.strip(),
                            "service_areas": service_areas.strip(), "service_categories": ", ".join(categories),
                            "services_description": services_description.strip(), "years_experience": int(years_experience),
                            "registration_type": registration_type, "registration_number": registration_number.strip(),
                            "qualifications": qualifications.strip(), "portfolio": portfolio.strip(), "public_contact": int(public_contact)
                        }, uploads)
                        st.success("Your application has been submitted for administrator review.")
                        st.rerun()
                except Exception as exc:
                    st.error(f"Could not save the application: {exc}")

# ------------------------------------------------------------
# VERIFIED VENDOR DIRECTORY (PUBLIC)
# ------------------------------------------------------------
elif page == "Verified Vendors":
    page_header("Verified service providers", "Browse businesses and professionals reviewed by CivicFix administrators.", "COMMUNITY SERVICE DIRECTORY")
    st.info("Only approved vendors appear here. CivicFix verification means documents and profile details were reviewed; it is not a guarantee of workmanship or a payment guarantee. Always agree on scope, price and terms directly.")
    qcol, ccol, acol = st.columns([2, 1, 1])
    with qcol: vendor_search = st.text_input("Search vendors or services", placeholder="e.g. electrician, drainage, waste collection")
    with ccol: vendor_category = st.selectbox("Service", ["All", "Road repairs", "Plumbing", "Electrical services", "Waste management", "Drainage / flood control", "Building / civil works", "Environmental services", "Welding / fabrication", "Pest control", "Other"])
    with acol: vendor_area = st.text_input("Area", placeholder="e.g. Ilorin")
    public_vendors = get_verified_vendors(vendor_search, vendor_category, vendor_area)
    if st.session_state.demo_mode:
        public_vendors = list(public_vendors) + DEMO_VENDORS
        st.info("DEMO MODE: Fictional vendor profiles are shown for demonstration only. They are not real businesses and are not verified providers.")
    if not public_vendors:
        st.info("No verified vendors match these filters yet. Approved providers will appear here.")
    for vendor in public_vendors:
        with st.container(border=True):
            st.markdown(f"### {vendor['business_name']}  ")
            st.markdown(status_badge("DEMO PROFILE" if "demo only" in str(vendor.get("registration_type", "")).lower() else "Verified"), unsafe_allow_html=True)
            st.caption(f"{vendor['service_categories']} · Serving: {vendor['service_areas']}")
            st.write(vendor["services_description"])
            st.caption(f"Experience: {vendor['years_experience']} year(s) · Registration: {vendor['registration_type']}")
            if vendor.get("qualifications"):
                st.write(f"**Qualifications:** {vendor['qualifications']}")
            if vendor.get("public_contact"):
                st.write(f"**Contact:** {vendor['phone']} · {vendor['email']}")
                st.caption(f"Business address: {vendor['business_address']}")
            else:
                st.caption("Contact the CivicFix administrator for business enquiries.")
            if vendor.get("portfolio"):
                st.write(f"**Portfolio / references:** {vendor['portfolio']}")

            if str(vendor.get("registration_type", "")).lower().find("demo only") >= 0:
                st.caption("Demo profile · ratings and reviews are disabled for fictional businesses.")
            else:
                summary = get_vendor_review_summary(vendor["id"])
                avg = summary.get("average_rating")
                if avg is None:
                    st.write("**Customer rating:** No reviews yet")
                else:
                    st.write(f"**Customer rating:** {'★' * int(round(avg))}{'☆' * (5 - int(round(avg)))}  {avg}/5 ({summary['review_count']} review(s))")

                if user:
                    if int(user["id"]) == int(vendor["user_id"]):
                        st.caption("You cannot review your own business.")
                    else:
                        previous_review = get_user_vendor_review(vendor["id"], user["id"])
                        with st.expander("Write a review" if not previous_review else "Update your review"):
                            with st.form(f"vendor_review_form_{vendor['id']}"):
                                review_rating = st.select_slider("Your rating", options=[1, 2, 3, 4, 5], value=int(previous_review["rating"]) if previous_review else 5, format_func=lambda x: f"{x} star" if x == 1 else f"{x} stars")
                                review_text = st.text_area("Share your experience", value=previous_review["review_text"] if previous_review else "", max_chars=1000, placeholder="Describe the service, professionalism, communication and quality of work.")
                                review_confirm = st.checkbox("I confirm this review is based on my genuine experience with this business.")
                                review_submit = st.form_submit_button("Submit review", use_container_width=True)
                            if review_submit:
                                if not review_text.strip() or len(review_text.strip()) < 10:
                                    st.error("Please write at least 10 characters about your experience.")
                                elif not review_confirm:
                                    st.error("Please confirm that this is a genuine review.")
                                else:
                                    try:
                                        save_vendor_review(vendor["id"], user["id"], review_rating, review_text)
                                        st.success("Thank you. Your review has been saved.")
                                        st.rerun()
                                    except ValueError as exc:
                                        st.error(str(exc))
                else:
                    st.caption("Log in to CivicFix to leave a review.")

                reviews = get_vendor_reviews(vendor["id"])
                with st.expander(f"Customer reviews ({len(reviews)})", expanded=bool(reviews)):
                    if not reviews:
                        st.caption("Be the first to review this service provider after using their service.")
                    for review in reviews:
                        stars = "★" * int(review["rating"]) + "☆" * (5 - int(review["rating"]))
                        st.markdown(f"**{review['reviewer_name']}** · {stars}")
                        st.write(review["review_text"])
                        st.caption(f"Posted: {review['created_at']}")
                        st.divider()

# ------------------------------------------------------------
# ADMIN VENDOR MANAGEMENT
# ------------------------------------------------------------
elif page == "Vendor Management":
    if not user or role != "admin":
        st.error("Administrator access required.")
    else:
        page_header("Vendor management", "Review business applications, inspect evidence and control directory access.", "VERIFICATION & PROCUREMENT")
        with st.expander("＋ Add a vendor on behalf of a business"):
            st.info("Use this for a business that has contacted CivicFix or given consent to be listed. Enter the email address of its existing CivicFix account. This creates a Pending Review application; it does not verify the business.")
            with st.form("admin_assisted_vendor_form"):
                assisted_email = st.text_input("Vendor's registered CivicFix account email")
                assisted_business = st.text_input("Business / trading name")
                assisted_contact = st.text_input("Owner / authorised representative")
                assisted_phone = st.text_input("Business phone")
                assisted_address = st.text_area("Business address")
                assisted_areas = st.text_input("Areas served")
                assisted_categories = st.multiselect("Services offered", ["Road repairs", "Plumbing", "Electrical services", "Waste management", "Drainage / flood control", "Building / civil works", "Environmental services", "Welding / fabrication", "Pest control", "Other"], key="assisted_vendor_categories")
                assisted_description = st.text_area("Describe services and capacity")
                assisted_experience = st.number_input("Years of experience", min_value=0, max_value=80, value=0, key="assisted_vendor_experience")
                assisted_registration = st.selectbox("Registration / legal status", ["CAC Business Name", "CAC Limited Company", "Registered Cooperative", "Sole proprietor / artisan (not CAC registered)", "Other"], key="assisted_vendor_registration")
                assisted_reg_number = st.text_input("CAC / registration number, if applicable")
                assisted_qualifications = st.text_area("Qualifications and licences")
                assisted_portfolio = st.text_area("Portfolio / references")
                assisted_consent = st.checkbox("The business has consented to CivicFix creating this application and has agreed to the submitted details.")
                assisted_submit = st.form_submit_button("Create application for review")
            if assisted_submit:
                email_norm = assisted_email.strip().lower()
                if not all([email_norm, assisted_business.strip(), assisted_contact.strip(), assisted_phone.strip(), assisted_address.strip(), assisted_areas.strip(), assisted_categories, assisted_description.strip()]):
                    st.error("Complete all required fields.")
                elif not assisted_consent:
                    st.error("Confirm that the business has consented before proceeding.")
                else:
                    db = get_connection()
                    try:
                        account = db.execute("SELECT id FROM users WHERE lower(email)=?", (email_norm,)).fetchone()
                        if not account:
                            st.error("No CivicFix user account matches this email. Ask the vendor to register first, then add them here.")
                        else:
                            existing = db.execute("SELECT id FROM vendor_profiles WHERE user_id=?", (account[0],)).fetchone()
                            if existing:
                                st.error("This account already has a vendor profile. Review or update its existing application instead.")
                            else:
                                db.execute("""INSERT INTO vendor_profiles
                                    (user_id,business_name,contact_name,email,phone,business_address,service_areas,service_categories,
                                     services_description,years_experience,registration_type,registration_number,qualifications,portfolio,
                                     public_contact,application_status,registration_source)
                                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,'Pending Review','Administrator-assisted')""",
                                    (account[0], assisted_business.strip(), assisted_contact.strip(), email_norm, assisted_phone.strip(),
                                     assisted_address.strip(), assisted_areas.strip(), ", ".join(assisted_categories), assisted_description.strip(),
                                     int(assisted_experience), assisted_registration, assisted_reg_number.strip(),
                                     assisted_qualifications.strip(), assisted_portfolio.strip()))
                                db.commit()
                                st.success("Vendor application created as Pending Review. The vendor must sign in and complete any missing documents/consents before approval.")
                                st.rerun()
                    finally:
                        db.close()
        conn = get_connection()
        try:
            applications = [dict(r) for r in conn.execute("""SELECT v.*,u.full_name AS account_name FROM vendor_profiles v JOIN users u ON u.id=v.user_id ORDER BY CASE v.application_status WHEN 'Pending Review' THEN 0 WHEN 'Under Review' THEN 1 ELSE 2 END, v.created_at DESC""").fetchall()]
        finally:
            conn.close()
        if not applications:
            st.info("No vendor applications have been submitted yet.")
        for vendor in applications:
            with st.expander(f"{vendor['business_name']} · {vendor['application_status']}"):
                st.write(f"**Representative:** {vendor['contact_name']} · {vendor['email']} · {vendor['phone']}")
                st.caption(f"Registration channel: {vendor.get('registration_source') or 'Self-registration'}")
                st.write(f"**Address:** {vendor['business_address']}")
                st.write(f"**Service areas:** {vendor['service_areas']}")
                st.write(f"**Services:** {vendor['service_categories']}")
                st.write(vendor['services_description'])
                st.write(f"**Registration:** {vendor['registration_type']} · {vendor.get('registration_number') or 'Not supplied'}")
                st.write(f"**Experience:** {vendor['years_experience']} years")
                st.write(f"**Qualifications:** {vendor.get('qualifications') or 'Not supplied'}")
                st.write(f"**Portfolio:** {vendor.get('portfolio') or 'Not supplied'}")
                for doc in get_vendor_documents(vendor['id']):
                    path = VENDOR_DOC_DIR / doc['file_name']
                    if path.exists():
                        st.download_button(f"Download {doc['document_type']}", path.read_bytes(), file_name=doc['file_name'], key=f"vendor_doc_{doc['id']}")
                st.markdown("#### Customer review moderation")
                vendor_reviews = get_vendor_reviews(vendor['id'], include_hidden=True)
                if not vendor_reviews:
                    st.caption("No customer reviews yet.")
                for review in vendor_reviews:
                    st.write(f"**{review['reviewer_name']} · {review['rating']}/5** — {review['review_text']}")
                    rev_col1, rev_col2 = st.columns([3, 1])
                    with rev_col1:
                        st.caption(f"{review['created_at']} · {'Visible' if review['is_visible'] else 'Hidden'}")
                    with rev_col2:
                        if review['is_visible']:
                            if st.button("Hide review", key=f"hide_vendor_review_{review['id']}"):
                                set_vendor_review_visibility(review['id'], False)
                                st.rerun()
                        else:
                            if st.button("Restore review", key=f"show_vendor_review_{review['id']}"):
                                set_vendor_review_visibility(review['id'], True)
                                st.rerun()
                admin_notes = st.text_area("Review notes / reason", value=vendor.get("admin_notes") or "", key=f"vendor_notes_{vendor['id']}")
                left, middle, right = st.columns(3)
                with left:
                    if st.button("Approve & verify", key=f"vendor_approve_{vendor['id']}"):
                        review_vendor(vendor['id'], "Verified", admin_notes.strip(), user['id'])
                        st.success("Vendor approved and added to the public directory.")
                        st.rerun()
                with middle:
                    if st.button("Request more information", key=f"vendor_more_{vendor['id']}"):
                        review_vendor(vendor['id'], "More Information Required", admin_notes.strip(), user['id'])
                        st.info("Vendor application returned for further information.")
                        st.rerun()
                with right:
                    if st.button("Reject / suspend", key=f"vendor_reject_{vendor['id']}"):
                        review_vendor(vendor['id'], "Rejected", admin_notes.strip(), user['id'])
                        st.warning("Vendor access removed from the directory.")
                        st.rerun()

# ------------------------------------------------------------
# COMMUNITY NEWS
# ------------------------------------------------------------
elif page == "Community News":
    display_broadcasts()
    page_header("Community news & verified alerts", "Public updates about infrastructure, local incidents and development.", "STAY INFORMED")
    reports = get_public_reports()
    news = get_public_news()
    if st.session_state.demo_mode:
        reports = list(reports) + DEMO_REPORTS
        news = list(news) + DEMO_NEWS
        st.info("DEMO MODE: Sample content is fictional and is not an official announcement or verified incident.")
    tab1, tab2 = st.tabs(["Verified community reports", "Development & infrastructure news"])
    with tab1:
        if not reports:
            st.info("No verified public reports available yet.")
        for report in reports:
            with st.container(border=True):
                c1, c2 = st.columns([4, 1])
                with c1:
                    st.markdown(f"**{report['category']}**")
                    st.caption(f"📍 {report['location']} · {report.get('date_submitted', report.get('date', 'Demo date'))}")
                with c2:
                    st.markdown(status_badge("DEMO SAMPLE" if str(report.get("id", "")).startswith("DEMO-") else "Verified"), unsafe_allow_html=True)
                st.write(report["description"])
                display_evidence(report.get("image_name"), report.get("video_name"))
    with tab2:
        if not news:
            st.info("No published news articles available yet.")
        for post in news:
            with st.container(border=True):
                st.markdown(f"### {post['title']}")
                st.caption(f"{post.get('post_type', post.get('type', 'Update'))} · {post.get('location') or 'Location not specified'} · {post.get('created_at', 'Sample content')}")
                st.write(post["body"])
                if post.get("source_name"):
                    st.caption(f"Source: {post['source_name']}")
                if post.get("source_url"):
                    st.link_button("Read original source", post["source_url"])
                st.markdown(status_badge("DEMO SAMPLE" if "Demonstration article:" in str(post.get("body", "")) else "Verified & Published"), unsafe_allow_html=True)

# ------------------------------------------------------------
# ADMIN OVERVIEW
# ------------------------------------------------------------
elif page == "Admin Overview":
    if not user or user["role"] != "admin":
        st.error("Administrator access required.")
    else:
        reports = get_reports()
        conn = get_connection()
        try:
            verified = conn.execute("SELECT COUNT(*) FROM reports WHERE verification_status='Verified'").fetchone()[0]
            rejected = conn.execute("SELECT COUNT(*) FROM reports WHERE verification_status='Rejected'").fetchone()[0]
            pending_review = conn.execute("SELECT COUNT(*) FROM reports WHERE verification_status='Unverified'").fetchone()[0]
            news_count = conn.execute("SELECT COUNT(*) FROM news_posts WHERE is_published=1").fetchone()[0]
        finally:
            conn.close()
        page_header("Dashboard overview", "Monitor community reports, verification activity and published updates.", "ADMINISTRATION")
        if st.session_state.demo_mode:
            st.info("DEMO MODE: Sample records are illustrative only. They are excluded from database totals and official Excel exports.")
        a, b, c, d = st.columns(4)
        with a: metric_card("Total reports", len(reports) + (len(DEMO_REPORTS) if st.session_state.demo_mode else 0), "Live records" + (" + demo samples" if st.session_state.demo_mode else ""))
        with b: metric_card("Awaiting review", pending_review, "Needs verification")
        with c: metric_card("Verified", verified, "Confirmed reports")
        with d: metric_card("Published news", news_count, "Community updates")
        st.write("")
        left, right = st.columns([1.4, 1])
        with left:
            st.markdown('<div class="section-heading">Recent submissions</div>', unsafe_allow_html=True)
            for report in reports[:8]:
                rid, cat, loc, desc, img, date, status, priority, vid = report
                extra = get_report_verification(rid)
                with st.container(border=True):
                    st.markdown(f"**#{rid} · {cat}**")
                    st.caption(f"📍 {loc} · {date}")
                    st.write(desc[:180] + ("…" if len(desc) > 180 else ""))
                    x, y = st.columns(2)
                    with x: st.caption(f"Resolution: {status}")
                    with y: st.caption(f"Verification: {extra['verification_status']}")
        if st.session_state.demo_mode:
            st.markdown("#### Demonstration submissions · not stored")
            for sample in DEMO_REPORTS:
                with st.container(border=True):
                    st.markdown(f"**{sample['id']} · {sample['category']}**")
                    st.caption(f"📍 {sample['location']} · {sample['severity']} priority · {sample['status']}")
                    st.write(sample['description'])
        with right:
            st.markdown('<div class="section-heading">Verification summary</div>', unsafe_allow_html=True)
            st.metric("Awaiting review", pending_review)
            st.metric("Verified reports", verified)
            st.metric("Rejected reports", rejected)
            st.metric("Registered users", get_user_count())
            st.info("Use Manage Reports to review evidence, verify submissions and update resolution progress.")

# ------------------------------------------------------------
# ADMIN REPORT MANAGEMENT
# ------------------------------------------------------------
elif page == "Manage Reports":
    if not user or user["role"] != "admin":
        st.error("Administrator access required.")
    else:
        page_header("Manage reports", "Review submissions, verify evidence and update resolution progress.", "REPORT MANAGEMENT")
        reports = get_reports()
        verification_filter = st.selectbox("Verification status", ["All", "Unverified", "Verified", "Rejected"])
        search = st.text_input("Search reports", placeholder="Report ID, category or location...")
        for report in reports:
            rid, category, location, description, image_name, date, status, priority, video_name = report
            extra = get_report_verification(rid)
            vstatus = extra["verification_status"]
            if verification_filter != "All" and vstatus != verification_filter:
                continue
            if search and search.lower() not in f"{rid} {category} {location}".lower():
                continue
            with st.expander(f"#{rid} · {category} · {location} · {vstatus}", expanded=False):
                st.write(description)
                st.caption(f"Submitted: {date}")
                st.markdown(status_badge(vstatus), unsafe_allow_html=True)
                display_evidence(image_name, video_name)
                st.markdown("#### Select a verified vendor for this civic report")
                eligible_vendors = get_verified_vendors()
                if eligible_vendors:
                    vendor_options = {f"{v['business_name']} · {v['service_categories']} · {v['service_areas']}": v['id'] for v in eligible_vendors}
                    selected_vendor_label = st.selectbox("Verified vendor", list(vendor_options.keys()), key=f"vendor_select_{rid}")
                    assignment_instructions = st.text_area("Work scope / instructions for selected vendor", key=f"vendor_scope_{rid}")
                    agreed_fee = st.text_input("Agreed fee / procurement reference (optional)", key=f"vendor_fee_{rid}")
                    if st.button("Create official vendor assignment", key=f"vendor_assign_{rid}"):
                        create_vendor_assignment(rid, vendor_options[selected_vendor_label], user['id'], assignment_instructions.strip(), agreed_fee.strip())
                        st.success("Assignment sent to the selected vendor's private workspace.")
                        st.rerun()
                else:
                    st.info("No verified vendors are available yet. Approve vendors in Vendor Management first.")
                existing_assignments = get_vendor_assignments()
                report_assignments = [a for a in existing_assignments if a['report_id'] == rid]
                for assignment in report_assignments:
                    with st.expander(f"Official assignment: {assignment['business_name']} · {assignment['status']}"):
                        st.caption(f"Created: {assignment['created_at']} · Fee/reference: {assignment.get('agreed_fee') or 'Not recorded'}")
                        if assignment.get("instructions"):
                            st.write(f"**Instructions:** {assignment['instructions']}")
                        if assignment.get("vendor_response"):
                            st.write(f"**Vendor response:** {assignment['vendor_response']}")
                        if assignment.get("progress_note"):
                            st.write(f"**Progress update:** {assignment['progress_note']}")
                        if assignment.get("completion_evidence"):
                            st.write("**Vendor completion evidence:**")
                            display_evidence(assignment['completion_evidence'], None)
                st.markdown("#### Assignment and resolution")
                conn = get_connection()
                try:
                    current_detail = conn.execute(
                        "SELECT assigned_to, resolution_notes, completion_evidence, resident_confirmed FROM reports WHERE id=?",
                        (rid,)
                    ).fetchone()
                    detail = dict(current_detail) if current_detail else {}
                finally:
                    conn.close()
                assigned_to = st.text_input(
                    "Assigned officer / contractor", value=detail.get("assigned_to") or "",
                    key=f"assigned_to_{rid}"
                )
                progress_note = st.text_area(
                    "Progress note / action taken", value=detail.get("resolution_notes") or "",
                    key=f"resolution_note_{rid}"
                )
                completion_file = st.file_uploader(
                    "Completion photograph (required when marking Resolved)",
                    type=["jpg", "jpeg", "png"], max_upload_size=5,
                    key=f"completion_evidence_{rid}"
                )
                col1, col2 = st.columns(2)
                with col1:
                    new_status = st.selectbox("Resolution status", ["Pending", "In Progress", "Resolved"],
                        index=["Pending", "In Progress", "Resolved"].index(status) if status in ["Pending", "In Progress", "Resolved"] else 0,
                        key=f"status_{rid}")
                with col2:
                    new_priority = st.selectbox("Priority", ["Low", "Medium", "High", "Critical"],
                        index=["Low", "Medium", "High", "Critical"].index(priority) if priority in ["Low", "Medium", "High", "Critical"] else 1,
                        key=f"priority_{rid}")
                if st.button("Save report updates", key=f"save_{rid}"):
                    if new_status == "Resolved" and completion_file is None and not detail.get("completion_evidence"):
                        st.error("Please upload a completion photograph before marking this report Resolved.")
                    elif new_status == "Resolved" and not progress_note.strip():
                        st.error("Please enter the action taken before marking this report Resolved.")
                    else:
                        evidence_filename = save_uploaded_file(completion_file) if completion_file else None
                        save_resolution_update(
                            rid, user["id"], new_status, new_priority,
                            assigned_to.strip(), progress_note.strip(), evidence_filename
                        )
                        st.success("Report assignment and resolution details saved.")
                        st.rerun()
                if detail.get("completion_evidence"):
                    st.caption("Previously uploaded completion evidence:")
                    display_evidence(detail.get("completion_evidence"), None)
                if detail.get("resident_confirmed"):
                    st.success("Resident has confirmed the resolution.")
                elif status == "Resolved":
                    st.info("Awaiting resident confirmation.")
                activity = get_report_activity(rid)
                if activity:
                    with st.expander("View update history"):
                        for entry in activity:
                            st.caption(f"{entry['created_at']} · {entry['status']} · {entry.get('assigned_to') or 'Unassigned'}")
                            if entry.get("progress_note"):
                                st.write(entry["progress_note"])
                x, y, z = st.columns(3)
                if vstatus == "Unverified":
                    with x:
                        if st.button("Verify & publish", key=f"verify_{rid}"):
                            verify_report(rid, user["id"], True)
                            st.success("Report verified and published.")
                            st.rerun()
                    with y:
                        if st.button("Verify only", key=f"verify_only_{rid}"):
                            verify_report(rid, user["id"], False)
                            st.success("Report verified but not published.")
                            st.rerun()
                    with z:
                        if st.button("Reject report", key=f"reject_{rid}"):
                            reject_report(rid, user["id"])
                            st.warning("Report rejected.")
                            st.rerun()
                elif vstatus == "Verified":
                    if extra["is_published"]:
                        if st.button("Remove from public feed", key=f"unpub_{rid}"):
                            set_published(rid, False)
                            st.success("Removed from public feed.")
                            st.rerun()
                    else:
                        if st.button("Publish report", key=f"pub_{rid}"):
                            verify_report(rid, user["id"], True)
                            st.success("Report published.")
                            st.rerun()

# ------------------------------------------------------------
# REPORTS EXPORT
# ------------------------------------------------------------
elif page == "Reports Export":
    if not user or user["role"] != "admin":
        st.error("Administrator access required.")
    else:
        page_header("Reports export", "Download a structured Excel register for administrative review and follow-up.", "ADMINISTRATION")
        conn = get_connection()
        try:
            total_reports = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
            unresolved = conn.execute("SELECT COUNT(*) FROM reports WHERE status <> 'Resolved' OR status IS NULL").fetchone()[0]
            resolved = conn.execute("SELECT COUNT(*) FROM reports WHERE status='Resolved'").fetchone()[0]
        finally:
            conn.close()
        a, b, c = st.columns(3)
        with a: metric_card("All reports", total_reports)
        with b: metric_card("Outstanding", unresolved)
        with c: metric_card("Resolved", resolved)
        st.info("The workbook contains an All Reports sheet and an Outstanding Reports sheet. Treat the file as confidential because it may contain reporter IDs and precise location coordinates.")
        try:
            workbook = build_reports_excel()
            st.download_button(
                "📥 Download CivicFix Reports (Excel)",
                data=workbook,
                file_name=f"CivicFix_Reports_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        except Exception as exc:
            st.error(f"Could not create the Excel workbook: {exc}")

# ------------------------------------------------------------
# RISK INTELLIGENCE (RULE-BASED EARLY WARNING)
# ------------------------------------------------------------
elif page == "Risk Intelligence":
    if not user or user["role"] != "admin":
        st.error("Administrator access required.")
    else:
        page_header("Community risk intelligence", "Identify recurring and unresolved civic issues that may need preventive attention.", "EARLY WARNING")
        st.info("This first version uses a transparent rule-based screening score from CivicFix reports. It is not a trained AI prediction and does not prove that an incident will occur.")
        risk_df, risk_error = build_risk_intelligence()
        if risk_error:
            st.info(risk_error)
        elif risk_df.empty:
            st.info("No risk signals are available yet.")
        else:
            top = risk_df.iloc[0]
            a, b, c = st.columns(3)
            with a: metric_card("Locations / issue groups", len(risk_df))
            with b: metric_card("High or critical signals", int(risk_df["Signal level"].isin(["High", "Critical"]).sum()))
            with c: metric_card("Reports analysed", int(risk_df["Reports"].sum()))
            st.markdown("#### Highest-priority early warning signals")
            st.dataframe(risk_df, use_container_width=True, hide_index=True)
            st.download_button(
                "Download risk assessment (CSV)",
                data=risk_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="CivicFix_Risk_Intelligence.csv",
                mime="text/csv",
            )
            st.caption("Scoring: repeated reports (up to 30 points), unresolved share (up to 25), High/Critical priority share (up to 25), and reports submitted in the last 30 days (up to 20). Review the underlying reports before taking action.")

# ------------------------------------------------------------
# BROADCAST CENTRE
# ------------------------------------------------------------
elif page == "Broadcast Centre":
    if not user or user["role"] != "admin":
        st.error("Administrator access required.")
    else:
        page_header("CivicFix Broadcast Centre", "Publish important, sourced civic alerts for everyone who opens CivicFix.", "PUBLIC COMMUNICATION")
        st.warning("Broadcasts appear inside CivicFix for visitors and users. Email, SMS and phone push notifications are not connected in this version.")
        with st.container(border=True):
            with st.form("civicfix_broadcast_form"):
                title = st.text_input("Announcement headline")
                message = st.text_area("Announcement message", height=150,
                    placeholder="Explain what is happening, who may be affected and what action people should take.")
                category = st.selectbox("Issue category", [
                    "Flooding", "Road Safety", "Environmental Health", "Waste Management",
                    "Public Health", "Water Supply", "Security Awareness", "General Announcement"
                ])
                impact = st.selectbox("Impact level", ["Critical", "High", "Moderate", "General"])
                location = st.text_input("Affected location", placeholder="e.g. Tanke, Ilorin")
                source_name = st.text_input("Information source / issuing authority")
                source_url = st.text_input("Source link (optional)")
                expiry_choice = st.selectbox("Announcement duration", ["No automatic expiry", "24 hours", "3 days", "7 days"])
                confirmed = st.checkbox("I have checked this information and it is appropriate to share as a public alert.")
                submitted = st.form_submit_button("Publish broadcast", use_container_width=True)
            if submitted:
                if not title.strip() or not message.strip() or not source_name.strip():
                    st.error("Headline, message and information source are required.")
                elif source_url.strip() and not source_url.strip().startswith(("https://", "http://")):
                    st.error("The source link must begin with http:// or https://.")
                elif not confirmed:
                    st.error("Please confirm that the information has been checked.")
                else:
                    expiry_map = {
                        "No automatic expiry": None,
                        "24 hours": "+24 hours",
                        "3 days": "+3 days",
                        "7 days": "+7 days",
                    }
                    expiry = expiry_map[expiry_choice]
                    if expiry:
                        # Store a SQLite-comparable timestamp.
                        hours = {"24 hours": 24, "3 days": 72, "7 days": 168}[expiry_choice]
                        from datetime import timedelta
                        expiry = (datetime.now() + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
                    save_broadcast(title.strip(), message.strip(), category, impact,
                                   location.strip(), source_name.strip(), source_url.strip(),
                                   expiry, user["id"])
                    st.success("Broadcast published. It is now visible on CivicFix public pages.")
                    st.rerun()

        st.divider()
        st.subheader("Active broadcasts")
        active_alerts = get_active_broadcasts()
        if not active_alerts:
            st.info("There are no active broadcasts.")
        for alert in active_alerts:
            with st.expander(f"{alert['impact_level']} · {alert['title']} · #{alert['id']}"):
                st.write(alert["message"])
                st.caption(f"{alert.get('location') or 'Location not specified'} · Published {alert['created_at']}")
                if alert.get("source_name"):
                    st.caption(f"Source: {alert['source_name']}")
                if st.button("Withdraw this broadcast", key=f"withdraw_broadcast_{alert['id']}"):
                    deactivate_broadcast(alert["id"])
                    st.success("Broadcast withdrawn from public pages.")
                    st.rerun()

# ------------------------------------------------------------
# PUBLISH NEWS
# ------------------------------------------------------------
elif page == "Publish News":
    if not user or user["role"] != "admin":
        st.error("Administrator access required.")
    else:
        page_header("Publish community news", "Publish sourced development updates and public infrastructure alerts.", "COMMUNITY PUBLISHING")
        with st.container(border=True):
            with st.form("news_form"):
                title = st.text_input("Headline")
                body = st.text_area("News content", height=160)
                post_type = st.selectbox("Update type", ["Development News", "Infrastructure Update", "Road Alert"])
                category = st.text_input("Category", placeholder="e.g. Transportation")
                location = st.text_input("Location", placeholder="e.g. Ilorin, Kwara State")
                source_name = st.text_input("Information source")
                source_url = st.text_input("Source link")
                submit = st.form_submit_button("Publish verified update", use_container_width=True)
            if submit:
                if not title.strip() or not body.strip() or not source_name.strip():
                    st.error("Headline, content and information source are required.")
                elif source_url.strip() and not source_url.strip().startswith(("https://", "http://")):
                    st.error("Enter a valid source URL beginning with http:// or https://.")
                else:
                    post_id = create_news_post(title.strip(), body.strip(), post_type, category.strip(),
                                               location.strip(), source_name.strip(), source_url.strip(), user["id"])
                    verify_news_post(post_id, True)
                    st.success("News update published. Ensure the source and claims have been checked.")

# ------------------------------------------------------------
# HOTSPOT MONITOR
# ------------------------------------------------------------
elif page == "Hotspot Monitor":
    if not user or user["role"] != "admin":
        st.error("Administrator access required.")
    else:
        page_header("Community hotspot monitor", "Approximate clusters of reports submitted with GPS coordinates.", "LOCATION INTELLIGENCE")
        hotspots = get_location_hotspots()
        if not hotspots:
            st.info("No hotspots detected yet. More reports with GPS coordinates are needed.")
        else:
            cols = st.columns(3)
            for i, hotspot in enumerate(hotspots):
                with cols[i % 3]:
                    with st.container(border=True):
                        st.markdown(f"### {hotspot['report_count']} reports")
                        st.caption("Reports in an approximate coordinate cluster")
                        st.write(f"Latitude: {hotspot['area_latitude']}")
                        st.write(f"Longitude: {hotspot['area_longitude']}")
        st.caption("A hotspot is an approximate geographic grouping, not proof that reports describe the same incident. Coordinate rounding is not precise incident verification.")

# ------------------------------------------------------------
# CONTRACTOR WORKSPACE
# ------------------------------------------------------------
elif page == "Contractor Workspace":
    if not user or user["role"] != "contractor":
        st.error("Verified vendor access required.")
    else:
        vendor_profile = get_vendor_for_user(user["id"])
        if not vendor_profile or vendor_profile["application_status"] != "Verified":
            st.error("Your vendor profile is not currently verified. Contact CivicFix administration.")
        else:
            page_header("Vendor workspace", "View official CivicFix job offers and submit progress updates.", "VERIFIED SERVICE PROVIDER")
            st.success(f"Verified vendor: {vendor_profile['business_name']}")
            assignments = get_vendor_assignments(vendor_profile["id"])
            if not assignments:
                st.info("You do not have any official CivicFix job assignments yet.")
            for assignment in assignments:
                with st.expander(f"Report #{assignment['report_id']} · {assignment['category']} · {assignment['location']} · {assignment['status']}"):
                    st.write(assignment['description'])
                    if assignment.get("instructions"):
                        st.write(f"**Administrator instructions:** {assignment['instructions']}")
                    if assignment.get("agreed_fee"):
                        st.write(f"**Fee / reference:** {assignment['agreed_fee']}")
                    response = st.text_area("Response to administrator", value=assignment.get("vendor_response") or "", key=f"vendor_response_{assignment['id']}")
                    progress = st.text_area("Work progress / update", value=assignment.get("progress_note") or "", key=f"vendor_progress_{assignment['id']}")
                    evidence = st.file_uploader("Completion evidence (optional until work is complete)", type=["jpg", "jpeg", "png", "pdf"], key=f"vendor_completion_{assignment['id']}")
                    new_assignment_status = st.selectbox("Assignment status", ["Offered", "Accepted", "Declined", "In Progress", "Completed"], index=["Offered", "Accepted", "Declined", "In Progress", "Completed"].index(assignment['status']) if assignment['status'] in ["Offered", "Accepted", "Declined", "In Progress", "Completed"] else 0, key=f"vendor_status_{assignment['id']}")
                    if st.button("Save job update", key=f"vendor_save_{assignment['id']}"):
                        evidence_name = save_uploaded_file(evidence) if evidence else None
                        update_vendor_assignment(assignment['id'], new_assignment_status, response.strip(), progress.strip(), evidence_name)
                        st.success("Your update has been sent to CivicFix administration.")
                        st.rerun()

# ------------------------------------------------------------
# FOOTER
# ------------------------------------------------------------
st.divider()
st.markdown(
    '<div style="text-align:center;color:#819088;font-size:.78rem;">'
    'CivicFix · Building better communities through technology<br>'
    'Report responsibly. Verify information. Create impact.'
    '</div>',
    unsafe_allow_html=True
)

import streamlit as st
import hashlib
import secrets
import os
import uuid
from pathlib import Path
from datetime import datetime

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
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ------------------------------------------------------------
# VISUAL SYSTEM
# ------------------------------------------------------------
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
    background: linear-gradient(115deg, #075C3D 0%, #0A8B5A 70%, #21A675 100%);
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
div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea,
div[data-testid="stSelectbox"] div[data-baseweb="select"] {
    border-radius: 9px;
}
hr { border-color: var(--line); }
footer { visibility: hidden; }
.small-muted { color: var(--muted); font-size: .78rem; }
</style>
""", unsafe_allow_html=True)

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
        nav_items = ["Community", "Community News", "Login", "Register", "Admin Setup"]
    elif role == "admin":
        nav_items = [
            "Admin Overview", "Manage Reports", "Publish News",
            "Community", "Community News", "Hotspot Monitor"
        ]
    elif role == "contractor":
        nav_items = ["Contractor Workspace", "Community", "Community News"]
    else:
        nav_items = ["Community", "Report an Issue", "My Reports", "Community News"]

    if st.session_state.page not in nav_items:
        st.session_state.page = nav_items[0]

    selected = st.radio(
        "WORKSPACE", nav_items,
        index=nav_items.index(st.session_state.page),
        label_visibility="collapsed"
    )
    st.session_state.page = selected

    st.divider()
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
    reports = get_public_reports()
    news = get_public_news()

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
                        st.markdown(status_badge("Verified"), unsafe_allow_html=True)
                    st.write(report["description"])
                    display_evidence(report.get("image_name"), report.get("video_name"))
    with right:
        st.markdown('<div class="section-heading">Latest community updates</div>', unsafe_allow_html=True)
        if not news:
            st.info("Verified community news and alerts will appear here.")
        for post in news[:5]:
            with st.container(border=True):
                st.markdown(f"**{post['title']}**")
                st.caption(f"{post.get('post_type', 'Update')} · {post.get('location') or 'Community update'}")
                st.write(post["body"][:240] + ("…" if len(post["body"]) > 240 else ""))
        st.markdown('<div class="info-panel"><b>Travel and safety reminder</b><br><span class="small-muted">Conditions can change quickly. Use CivicFix reports as public-awareness information and confirm local conditions before travelling.</span></div>', unsafe_allow_html=True)

    if not user:
        st.info("Create an account or log in to submit a report and track your submissions.")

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
    page_header("Administrator setup", "Create the first administrator account.")
    if admin_exists():
        st.success("An administrator account already exists.")
    else:
        setup_key = os.getenv("CIVICFIX_ADMIN_SETUP_KEY")
        if not setup_key:
            st.error("Set CIVICFIX_ADMIN_SETUP_KEY in your .env file before continuing.")
        else:
            with st.form("admin_setup_form"):
                email = st.text_input("Administrator email")
                name = st.text_input("Administrator name")
                password = st.text_input("Administrator password", type="password")
                supplied_key = st.text_input("Setup key", type="password")
                submit = st.form_submit_button("Create administrator")
            if submit:
                if not secrets.compare_digest(supplied_key, setup_key):
                    st.error("Incorrect setup key.")
                elif not email.strip() or not name.strip() or len(password) < 8:
                    st.error("Complete all fields. Password must be at least 8 characters.")
                else:
                    existing = get_user_by_email(email)
                    if existing:
                        promote_to_admin(email)
                    else:
                        pw_hash, salt = hash_password(password)
                        if create_user(email, pw_hash, salt, name):
                            promote_to_admin(email)
                        else:
                            st.error("Could not create administrator.")
                            st.stop()
                    st.success("Administrator account is ready.")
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
                    st.caption(f"📍 {report['location']} · Submitted {report['date_submitted']}")
                with badge:
                    st.markdown(status_badge(report["status"]), unsafe_allow_html=True)
                st.write(report["description"])
                st.caption(f"Verification: {verification}")
                if report.get("image_name") or report.get("video_name"):
                    with st.expander("View submitted evidence"):
                        display_evidence(report.get("image_name"), report.get("video_name"))
                st.progress(1.0 if report["status"] == "Resolved" else 0.65 if report["status"] == "In Progress" else 0.15)
                st.caption(f"Resolution progress: {report['status']}")

# ------------------------------------------------------------
# COMMUNITY NEWS
# ------------------------------------------------------------
elif page == "Community News":
    page_header("Community news & verified alerts", "Public updates about infrastructure, local incidents and development.", "STAY INFORMED")
    reports = get_public_reports()
    news = get_public_news()
    tab1, tab2 = st.tabs(["Verified community reports", "Development & infrastructure news"])
    with tab1:
        if not reports:
            st.info("No verified public reports available yet.")
        for report in reports:
            with st.container(border=True):
                c1, c2 = st.columns([4, 1])
                with c1:
                    st.markdown(f"**{report['category']}**")
                    st.caption(f"📍 {report['location']} · {report['date_submitted']}")
                with c2:
                    st.markdown(status_badge("Verified"), unsafe_allow_html=True)
                st.write(report["description"])
                display_evidence(report.get("image_name"), report.get("video_name"))
    with tab2:
        if not news:
            st.info("No published news articles available yet.")
        for post in news:
            with st.container(border=True):
                st.markdown(f"### {post['title']}")
                st.caption(f"{post.get('post_type', 'Update')} · {post.get('location') or 'Location not specified'} · {post['created_at']}")
                st.write(post["body"])
                if post.get("source_name"):
                    st.caption(f"Source: {post['source_name']}")
                if post.get("source_url"):
                    st.link_button("Read original source", post["source_url"])
                st.markdown(status_badge("Verified & Published"), unsafe_allow_html=True)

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
        a, b, c, d = st.columns(4)
        with a: metric_card("Total reports", len(reports), "All submissions")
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
                    update_report(rid, new_status, new_priority)
                    st.success("Report updated.")
                    st.rerun()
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
# CONTRACTOR WORKSPACE (role-ready, task assignment is a later database addition)
# ------------------------------------------------------------
elif page == "Contractor Workspace":
    if not user or user["role"] != "contractor":
        st.error("Contractor access required.")
    else:
        page_header("Contractor workspace", "A dedicated space for service providers working on community issues.", "CONTRACTOR PORTAL")
        st.info("Your contractor account is recognised. The current database does not yet contain job-assignment records, so assigned jobs, acceptance and completion evidence will be added in the next development stage.")
        st.markdown("""
        <div class="info-panel">
        <b>Planned workspace modules</b><br>
        <span class="small-muted">Assigned jobs · Job details · Accept or decline · Progress updates · Completion evidence · Work history</span>
        </div>
        """, unsafe_allow_html=True)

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

import sqlite3
from pathlib import Path


# ==================================================
# DATABASE CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "civicfix.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ==================================================
# CREATE AND UPGRADE DATABASE TABLES
# ==================================================

def create_table():

    conn = get_connection()
    cursor = conn.cursor()

    # USERS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT,
            password_salt TEXT,
            google_id TEXT UNIQUE,
            full_name TEXT,
            role TEXT DEFAULT 'user',
            date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # REPORTS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            location TEXT NOT NULL,
            description TEXT NOT NULL,
            image_name TEXT,
            video_name TEXT,
            date_submitted TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'Pending',
            priority TEXT DEFAULT 'Medium',
            reporter_id INTEGER,
            latitude REAL,
            longitude REAL,
            location_consent INTEGER DEFAULT 0,
            verification_status TEXT DEFAULT 'Unverified',
            is_published INTEGER DEFAULT 0,
            verified_by INTEGER,
            verified_at TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # NEWS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS news_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            post_type TEXT DEFAULT 'Development News',
            category TEXT,
            location TEXT,
            source_name TEXT,
            source_url TEXT,
            verification_status TEXT DEFAULT 'Pending',
            is_published INTEGER DEFAULT 0,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP
        )
    """)

    # CHECK EXISTING REPORT COLUMNS
    cursor.execute("PRAGMA table_info(reports)")

    existing_columns = {
        column["name"] for column in cursor.fetchall()
    }

    # ADD MISSING COLUMNS WITHOUT DELETING OLD REPORTS
    new_columns = {
        "status": "TEXT DEFAULT 'Pending'",
        "priority": "TEXT DEFAULT 'Medium'",
        "video_name": "TEXT",
        "reporter_id": "INTEGER",
        "latitude": "REAL",
        "longitude": "REAL",
        "location_consent": "INTEGER DEFAULT 0",
        "verification_status": "TEXT DEFAULT 'Unverified'",
        "is_published": "INTEGER DEFAULT 0",
        "verified_by": "INTEGER",
        "verified_at": "TIMESTAMP",
        "updated_at": "TIMESTAMP"
    }

    for column_name, column_type in new_columns.items():

        if column_name not in existing_columns:

            cursor.execute(
                f"ALTER TABLE reports ADD COLUMN "
                f"{column_name} {column_type}"
            )

    # GIVE EXISTING REPORTS DEFAULT VALUES
    cursor.execute("""
        UPDATE reports
        SET status = 'Pending'
        WHERE status IS NULL
    """)

    cursor.execute("""
        UPDATE reports
        SET priority = 'Medium'
        WHERE priority IS NULL
    """)

    cursor.execute("""
        UPDATE reports
        SET verification_status = 'Unverified'
        WHERE verification_status IS NULL
    """)

    cursor.execute("""
        UPDATE reports
        SET is_published = 0
        WHERE is_published IS NULL
    """)

    # DATABASE INDEXES
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_reports_location
        ON reports(location)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_reports_verification
        ON reports(verification_status, is_published)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_news_publication
        ON news_posts(verification_status, is_published)
    """)

    conn.commit()
    conn.close()


# ==================================================
# USER FUNCTIONS
# ==================================================

def create_user(email, password_hash, password_salt, full_name=""):

    conn = get_connection()

    try:

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO users (
                email,
                password_hash,
                password_salt,
                full_name
            )
            VALUES (?, ?, ?, ?)
        """, (
            email.lower().strip(),
            password_hash,
            password_salt,
            full_name.strip()
        ))

        conn.commit()

        return True

    except sqlite3.IntegrityError:

        return False

    finally:

        conn.close()


def get_user_by_email(email):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM users
        WHERE email = ?
    """, (email.lower().strip(),))

    user = cursor.fetchone()

    conn.close()

    return dict(user) if user else None


def get_user_by_id(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, email, full_name, role, date_created
        FROM users
        WHERE id = ?
    """, (user_id,))

    user = cursor.fetchone()

    conn.close()

    return dict(user) if user else None


# ==================================================
# REPORT FUNCTIONS
# ==================================================

def save_report(
    category,
    location,
    description,
    image_name=None,
    video_name=None,
    reporter_id=None,
    latitude=None,
    longitude=None,
    location_consent=False
):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO reports (
            category,
            location,
            description,
            image_name,
            video_name,
            reporter_id,
            latitude,
            longitude,
            location_consent
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        category,
        location,
        description,
        image_name,
        video_name,
        reporter_id,
        latitude,
        longitude,
        1 if location_consent else 0
    ))

    report_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return report_id


def get_reports():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            category,
            location,
            description,
            image_name,
            date_submitted,
            status,
            priority,
            video_name
        FROM reports
        ORDER BY id DESC
    """)

    reports = cursor.fetchall()

    conn.close()

    return [tuple(report) for report in reports]


def get_public_reports():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM reports
        WHERE verification_status = 'Verified'
        AND is_published = 1
        ORDER BY date_submitted DESC
    """)

    reports = [
        dict(report) for report in cursor.fetchall()
    ]

    conn.close()

    return reports


def update_report(report_id, status, priority):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE reports
        SET status = ?,
            priority = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (status, priority, report_id))

    conn.commit()
    conn.close()


def verify_report(report_id, admin_id, publish=True):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE reports
        SET verification_status = 'Verified',
            is_published = ?,
            verified_by = ?,
            verified_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (
        1 if publish else 0,
        admin_id,
        report_id
    ))

    conn.commit()
    conn.close()


def reject_report(report_id, admin_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE reports
        SET verification_status = 'Rejected',
            is_published = 0,
            verified_by = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (admin_id, report_id))

    conn.commit()
    conn.close()


# ==================================================
# NEWS FUNCTIONS
# ==================================================

def create_news_post(
    title,
    body,
    post_type,
    category,
    location,
    source_name,
    source_url,
    admin_id,
    expires_at=None
):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO news_posts (
            title,
            body,
            post_type,
            category,
            location,
            source_name,
            source_url,
            created_by,
            expires_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        title,
        body,
        post_type,
        category,
        location,
        source_name,
        source_url,
        admin_id,
        expires_at
    ))

    post_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return post_id


def verify_news_post(post_id, publish=True):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE news_posts
        SET verification_status = 'Verified',
            is_published = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (
        1 if publish else 0,
        post_id
    ))

    conn.commit()
    conn.close()


def get_public_news():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM news_posts
        WHERE verification_status = 'Verified'
        AND is_published = 1
        AND (
            expires_at IS NULL
            OR expires_at > CURRENT_TIMESTAMP
        )
        ORDER BY created_at DESC
    """)

    posts = [
        dict(post) for post in cursor.fetchall()
    ]

    conn.close()

    return posts


# ==================================================
# HOTSPOT DETECTION
# ==================================================

def get_location_hotspots():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            ROUND(latitude, 2) AS area_latitude,
            ROUND(longitude, 2) AS area_longitude,
            COUNT(*) AS report_count
        FROM reports
        WHERE latitude IS NOT NULL
        AND longitude IS NOT NULL
        GROUP BY area_latitude, area_longitude
        HAVING COUNT(*) >= 2
        ORDER BY report_count DESC
    """)

    hotspots = [
        dict(hotspot) for hotspot in cursor.fetchall()
    ]

    conn.close()

    return hotspots


# ==================================================
# INITIALIZE DATABASE
# ==================================================

create_table()

print("CivicFix database is ready.")
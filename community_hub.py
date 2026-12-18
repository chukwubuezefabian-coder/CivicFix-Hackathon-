import streamlit as st
import sqlite3
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "civicfix.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_community_tables():

    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS community_news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT,
            location TEXT,
            content TEXT NOT NULL,
            image TEXT,
            author TEXT,
            published INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS civic_announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            location TEXT,
            priority TEXT DEFAULT 'Normal',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            active INTEGER DEFAULT 1
        )
    """)

    conn.commit()
    conn.close()


def add_news(title, category, location, content, author, image=None):

    conn = get_connection()

    conn.execute("""
        INSERT INTO community_news
        (title, category, location, content, author, image)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (title, category, location, content, author, image))

    conn.commit()
    conn.close()


def add_announcement(title, message, location, priority):

    conn = get_connection()

    conn.execute("""
        INSERT INTO civic_announcements
        (title, message, location, priority)
        VALUES (?, ?, ?, ?)
    """, (title, message, location, priority))

    conn.commit()
    conn.close()


def get_news():

    conn = get_connection()

    records = conn.execute("""
        SELECT * FROM community_news
        WHERE published = 1
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return records


def get_announcements():

    conn = get_connection()

    records = conn.execute("""
        SELECT * FROM civic_announcements
        WHERE active = 1
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return records


def community_news_page():

    initialize_community_tables()

    st.title("📰 CivicFix Community News")

    st.caption(
        "Community information, environmental awareness "
        "and infrastructure updates across Ilorin and Kwara State."
    )

    announcements = get_announcements()

    st.subheader("📢 Community Announcements")

    if announcements:

        for item in announcements:

            priority = item["priority"]

            if priority == "Critical":
                st.error(
                    f"🚨 {item['title']}\n\n{item['message']}"
                )

            elif priority == "High":
                st.warning(
                    f"⚠️ {item['title']}\n\n{item['message']}"
                )

            else:
                st.info(
                    f"📣 {item['title']}\n\n{item['message']}"
                )

            st.caption(
                f"Location: {item['location']} | "
                f"Published: {item['created_at']}"
            )

    else:
        st.info("There are currently no active announcements.")

    st.divider()

    st.subheader("Latest Community News")

    news = get_news()

    search = st.text_input(
        "Search community news",
        placeholder="Search by title, category or location..."
    )

    if search:
        news = [
            item for item in news
            if search.lower() in (
                item["title"] + " " +
                str(item["category"]) + " " +
                str(item["location"])
            ).lower()
        ]

    if not news:

        st.info("No community news available yet.")

    for item in news:

        with st.container(border=True):

            st.subheader(item["title"])

            st.caption(
                f"{item['category']} | {item['location']}"
            )

            if item["image"] and Path(item["image"]).is_file():
                st.image(item["image"], use_container_width=True)

            st.write(item["content"])

            st.caption(
                f"Published by {item['author']} | "
                f"{item['created_at']}"
            )


def administration_news_page():

    initialize_community_tables()

    st.title("📰 Manage Community Information")

    tab1, tab2 = st.tabs([
        "Publish News",
        "Create Announcement"
    ])

    with tab1:

        st.subheader("Publish Community News")

        with st.form("publish_community_news"):

            title = st.text_input("News title")

            category = st.selectbox(
                "Category",
                [
                    "Infrastructure",
                    "Environment",
                    "Road Maintenance",
                    "Flood Prevention",
                    "Public Health",
                    "Community Development",
                    "General Information"
                ]
            )

            location = st.selectbox(
                "Location",
                [
                    "Ilorin General",
                    "Tanke",
                    "Fate",
                    "Sango",
                    "GRA",
                    "Oja-Oba",
                    "Taiwo Road",
                    "Basin",
                    "Oke-Odo",
                    "Other Kwara Communities"
                ]
            )

            content = st.text_area("News content")

            image = st.text_input(
                "Image file path (optional)"
            )

            submitted = st.form_submit_button(
                "Publish News"
            )

            if submitted:

                if not title.strip() or not content.strip():
                    st.error("Please provide a title and news content.")

                else:

                    add_news(
                        title,
                        category,
                        location,
                        content,
                        "CivicFix Administration",
                        image or None
                    )

                    st.success("News published successfully!")
                    st.rerun()

    with tab2:

        st.subheader("Create Public Announcement")

        with st.form("create_civic_announcement"):

            title = st.text_input("Announcement title")

            message = st.text_area("Announcement message")

            location = st.selectbox(
                "Affected location",
                [
                    "All Ilorin",
                    "Tanke",
                    "Fate",
                    "Sango",
                    "GRA",
                    "Oja-Oba",
                    "Taiwo Road",
                    "Basin",
                    "Oke-Odo",
                    "All Kwara State"
                ]
            )

            priority = st.selectbox(
                "Priority",
                ["Normal", "High", "Critical"]
            )

            submitted = st.form_submit_button(
                "Publish Announcement"
            )

            if submitted:

                if not title.strip() or not message.strip():

                    st.error("Complete all required fields.")

                else:

                    add_announcement(
                        title,
                        message,
                        location,
                        priority
                    )

                    st.success("Announcement published!")
                    st.rerun()
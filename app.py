"""CIVORA — respectful civic learning and community participation."""

import html
import json
import os
import sqlite3
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from config import ISSUE_CATEGORIES, LOCATION_TYPES, REPORT_STATUSES, SCENARIO_CATEGORIES
from modules import analytics, authentication, database, reporting, scenarios, scanner
from modules.ai_engine import (
    analytics_insight,
    ask_civic_question,
    explain_notice,
    gemini_configured,
    generate_scenario,
)
from modules.database import add_activity, update_language

st.set_page_config(page_title="CIVORA · Civic intelligence", page_icon="🌿", layout="wide")
database.init_db()

with open(os.path.join(os.path.dirname(__file__), "assets", "styles.css"), encoding="utf-8") as css_file:
    st.markdown(f"<style>{css_file.read()}</style>", unsafe_allow_html=True)

T = {
    "English": {
        "Dashboard": "Dashboard", "AI Civic Assistant": "AI Civic Assistant",
        "Report an Issue": "Report an Issue", "AI Rule Scanner": "AI Rule Scanner",
        "Civic Scenarios": "Civic Scenarios", "Civic Analytics": "Civic Analytics",
        "My Activity": "My Activity", "Profile & Settings": "Profile & Settings",
        "Welcome": "A little more care changes shared spaces.",
        "tagline": "Civic life, made more thoughtful.",
        "logout": "Log out", "language": "Language",
        "hello": "Welcome back", "ask": "Ask CIVORA", "submit": "Submit report",
    },
    "Hindi": {
        "Dashboard": "डैशबोर्ड", "AI Civic Assistant": "नागरिक AI सहायक",
        "Report an Issue": "समस्या की रिपोर्ट", "AI Rule Scanner": "AI नियम स्कैनर",
        "Civic Scenarios": "नागरिक परिदृश्य", "Civic Analytics": "नागरिक विश्लेषण",
        "My Activity": "मेरी गतिविधि", "Profile & Settings": "प्रोफ़ाइल और सेटिंग",
        "Welcome": "साझा स्थानों में थोड़ी सी परवाह बड़ा बदलाव लाती है।",
        "tagline": "नागरिक जीवन, और अधिक संवेदनशील।",
        "logout": "लॉग आउट", "language": "भाषा",
        "hello": "वापस स्वागत है", "ask": "CIVORA से पूछें", "submit": "रिपोर्ट भेजें",
        "Your CIVORA overview": "आपका CIVORA डैशबोर्ड",
        "A little more care changes shared spaces.": "थोड़ी सी परवाह साझा स्थानों को बेहतर बनाती है।",
        "Your recent reports": "आपकी हाल की रिपोर्ट",
        "Updates to the issues you have shared": "आपकी साझा की गई समस्याओं के अपडेट",
        "Learning journey": "सीखने की यात्रा",
        "Small decisions make shared spaces better": "छोटे निर्णय साझा स्थानों को बेहतर बनाते हैं",
        "A helpful reminder": "एक उपयोगी सुझाव",
        "Practical, respectful guidance for shared public spaces.": "साझा सार्वजनिक स्थानों के लिए व्यावहारिक और सम्मानजनक मार्गदर्शन।",
        "Report an issue": "समस्या की रिपोर्ट करें",
        "Help us understand a civic concern. Share facts, not identities.": "नागरिक समस्या को समझने में मदद करें। तथ्य साझा करें, पहचान नहीं।",
        "AI Rule Scanner": "AI नियम स्कैनर",
        "Make public notices easier to understand.": "सार्वजनिक सूचनाओं को समझना आसान बनाएँ।",
        "Civic scenarios": "नागरिक परिदृश्य",
        "Practice thoughtful choices in everyday public moments.": "सार्वजनिक जीवन के रोज़मर्रा के क्षणों में समझदारी भरे विकल्प चुनें।",
        "Civic analytics": "नागरिक विश्लेषण",
        "Explore reports submitted to this CIVORA instance.": "इस CIVORA ऐप पर भेजी गई रिपोर्ट देखें।",
        "My activity": "मेरी गतिविधि",
        "A private view of your contributions and learning progress.": "आपके योगदान और सीखने की प्रगति का निजी विवरण।",
        "Profile & settings": "प्रोफ़ाइल और सेटिंग",
        "Manage your preferences and account details.": "अपनी प्राथमिकताएँ और खाते का विवरण प्रबंधित करें।",
        "Reports shared": "साझा की गई रिपोर्ट",
        "Community contributions": "समुदाय के लिए योगदान",
        "Learning points": "सीखने के अंक",
        "Earned through scenarios": "परिदृश्यों से अर्जित",
        "Scenarios completed": "पूरे किए गए परिदृश्य",
        "Keep learning at your pace": "अपनी गति से सीखते रहें",
        "Achievements": "उपलब्धियाँ",
        "Milestones reached": "हासिल किए गए पड़ाव",
        "Reports submitted": "भेजी गई रिपोर्ट",
        "Reports in view": "दिखाई गई रिपोर्ट",
        "Issue categories": "समस्या की श्रेणियाँ",
        "Location types": "स्थान के प्रकार",
        "Your activity": "आपकी गतिविधि",
        "Recent activity": "हाल की गतिविधि",
        "Your submitted reports": "आपकी भेजी गई रिपोर्ट",
        "Your achievements": "आपकी उपलब्धियाँ",
        "Sign in": "साइन इन",
        "Create account": "खाता बनाएँ",
        "Your name": "आपका नाम",
        "Email": "ईमेल",
        "Email address": "ईमेल पता",
        "Continue": "आगे बढ़ें",
        "Create my account": "मेरा खाता बनाएँ",
        "What kind of concern?": "किस तरह की समस्या है?",
        "Where did it happen?": "यह कहाँ हुआ?",
        "Continue →": "आगे बढ़ें →",
        "What would you like clarified?": "आप किस बात को स्पष्ट करना चाहते हैं?",
        "Ask about this notice": "इस सूचना के बारे में पूछें",
        "Choose a topic": "विषय चुनें",
        "Difficulty": "कठिनाई",
        "All topics": "सभी विषय",
        "All levels": "सभी स्तर",
        "Beginner": "शुरुआती",
        "Intermediate": "मध्यम",
        "Advanced": "उन्नत",
        "Date range": "तारीख की अवधि",
        "Category filter": "श्रेणी फ़िल्टर",
        "Search reports": "रिपोर्ट खोजें",
        "Filter status": "स्थिति फ़िल्टर",
        "Save preferences": "प्राथमिकताएँ सहेजें",
        "Preferred language": "पसंदीदा भाषा",
        "Language": "भाषा",
    },
}


def tr(key: str) -> str:
    return T.get(st.session_state.get("language", "English"), T["English"]).get(key, key)


def localize_option(value: str) -> str:
    translated = {
        "Disruptive filming": "बाधा डालते हुए वीडियो बनाना",
        "Eating where prohibited": "मनाही वाली जगह पर खाना",
        "Priority seating concern": "प्राथमिकता वाली सीट से जुड़ी चिंता",
        "Littering": "कचरा फैलाना",
        "Queue violation": "कतार का उल्लंघन",
        "Blocked entrance or doors": "प्रवेश या दरवाज़ा रोकना",
        "Public disturbance": "सार्वजनिक व्यवधान",
        "Other civic issue": "अन्य नागरिक समस्या",
        "Metro station": "मेट्रो स्टेशन", "Metro train": "मेट्रो ट्रेन",
        "Road or footpath": "सड़क या फुटपाथ", "Public park": "सार्वजनिक पार्क",
        "Queue or public facility": "कतार या सार्वजनिक सुविधा",
        "Community space": "सामुदायिक स्थान", "Other": "अन्य",
        "All categories": "सभी श्रेणियाँ",
        "Submitted": "जमा की गई", "Under Review": "समीक्षाधीन",
        "Reviewed": "समीक्षित", "Resolved": "हल की गई",
        "Metro etiquette": "मेट्रो शिष्टाचार", "Priority seating": "प्राथमिकता वाली सीट",
        "Road behaviour": "सड़क पर व्यवहार", "Queue discipline": "कतार अनुशासन",
        "Public cleanliness": "सार्वजनिक स्वच्छता", "Shared facilities": "साझा सुविधाएँ",
    }
    return translated.get(value, tr(value)) if st.session_state.get("language") == "Hindi" else value


def brand() -> None:
    st.markdown(
        '<div class="brand-mark"><div class="brand-symbol">✳</div><div>'
        '<div class="brand-word">CIVORA</div><div class="brand-sub">Civic intelligence</div>'
        '</div></div>',
        unsafe_allow_html=True,
    )


def metric(label: str, value, note: str, icon: str) -> None:
    label = tr(label)
    note = tr(note)
    st.markdown(
        f'<div class="metric-card"><div style="display:flex;justify-content:space-between">'
        f'<span class="metric-label">{html.escape(label)}</span><span>{icon}</span></div>'
        f'<div class="metric-value">{html.escape(str(value))}</div>'
        f'<div class="metric-note">{html.escape(note)}</div></div>',
        unsafe_allow_html=True,
    )


def section_title(title: str, caption: str = "") -> None:
    title = tr(title)
    caption = tr(caption)
    st.markdown(f'<h2 class="section-title">{title}</h2>', unsafe_allow_html=True)
    if caption:
        st.markdown(f'<p class="section-caption">{caption}</p>', unsafe_allow_html=True)


def navigate_to(page: str) -> None:
    st.session_state["main_navigation"] = page


def login_view() -> None:
    st.markdown('<div class="auth-wrap">', unsafe_allow_html=True)
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        st.markdown(
            '<div class="hero" style="min-height:410px;display:flex;align-items:center">'
            '<div class="hero-content"><div class="eyebrow">CIVORA · Civic intelligence</div>'
            '<h1>Better shared spaces start with us.</h1>'
            '<p>Build awareness, make considerate choices, and help public places feel welcoming for everyone.</p>'
            '<div class="pill">Thoughtful · Respectful · Community-led</div></div>'
            '<div class="hero-orbit"><span>🌿</span></div></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="notice">CIVORA is an educational and community participation platform. '
            'It does not identify people, issue penalties, or replace official guidance.</div>',
            unsafe_allow_html=True,
        )
    with right:
        st.markdown('<div class="auth-panel">', unsafe_allow_html=True)
        auth_language = st.selectbox(tr("Language"), ["English", "Hindi"], key="auth_language")
        st.session_state.language = auth_language
        brand()
        st.markdown("### " + ("आपका नागरिक मंच" if st.session_state.language == "Hindi" else "Your civic space"))
        st.caption("Sign in to track your learning and community contributions.")
        login_tab, signup_tab = st.tabs([tr("Sign in"), tr("Create account")])
        with login_tab:
            with st.form("login_form"):
                email = st.text_input(tr("Email"), placeholder="you@example.com")
                password = st.text_input("पासवर्ड" if st.session_state.language == "Hindi" else "Password", type="password")
                submitted = st.form_submit_button(tr("Continue"), type="primary", use_container_width=True)
            if submitted:
                user = authentication.authenticate(email, password)
                if user:
                    st.session_state.user = user
                    st.session_state.language = user.get("language", "English")
                    st.rerun()
                else:
                    st.error("We couldn't sign you in. Check your email and password.")
        with signup_tab:
            with st.form("signup_form"):
                name = st.text_input(tr("Your name"), max_chars=80)
                new_email = st.text_input(tr("Email address"), key="signup_email")
                password_label = "पासवर्ड (कम से कम 10 अक्षर)" if st.session_state.language == "Hindi" else "Password (10+ characters)"
                new_password = st.text_input(password_label, type="password", key="signup_password")
                signup = st.form_submit_button(tr("Create my account"), type="primary", use_container_width=True)
            if signup:
                user, error = authentication.register(name, new_email, new_password)
                if error:
                    st.error(error)
                else:
                    update_language(user["id"], st.session_state.language)
                    user["language"] = st.session_state.language
                    st.session_state.user = user
                    st.toast("Your CIVORA account is ready.")
                    st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown('<div class="footer">CIVORA · A more considerate public life, together.</div>', unsafe_allow_html=True)


def sidebar() -> str:
    user = st.session_state.user
    with st.sidebar:
        brand()
        language = st.selectbox(tr("language"), ["English", "Hindi"], index=0 if st.session_state.language == "English" else 1)
        if language != st.session_state.language:
            st.session_state.language = language
            update_language(user["id"], language)
            st.rerun()
        st.markdown('<div class="eyebrow" style="margin:22px 0 8px">Workspace</div>', unsafe_allow_html=True)
        pages = ["Dashboard", "AI Civic Assistant", "Report an Issue", "AI Rule Scanner",
                 "Civic Scenarios", "Civic Analytics", "My Activity", "Profile & Settings"]
        icons = ["⌂", "✳", "＋", "⌕", "◇", "▥", "◷", "⚙"]
        selected = st.radio(
            "Navigation", pages, format_func=lambda item: f"{icons[pages.index(item)]}   {tr(item)}",
            label_visibility="collapsed", key="main_navigation",
        )
        st.markdown(
            f'<div class="sidebar-user"><strong>{html.escape(user["name"])}</strong>'
            f'<span>{html.escape(user["role"].title())} account</span></div>',
            unsafe_allow_html=True,
        )
        if st.button("↗  " + tr("logout"), use_container_width=True):
            st.session_state.clear()
            st.rerun()
        st.caption("Your reports are community submissions, not verified incidents.")
    return selected


def dashboard(user: dict) -> None:
    stats = analytics.user_metrics(user["id"])
    progress, badges = scenarios.user_progress(user["id"])
    reports = reporting.list_reports(user_id=user["id"])
    st.markdown(
        f'<div class="hero"><div class="hero-content"><div class="eyebrow">Your CIVORA overview</div>'
        f'<h1>{tr("hello")}, {html.escape(user["name"].split()[0])}.</h1>'
        f'<p>{tr("Welcome")} Use your voice thoughtfully, learn one small action at a time.</p>'
        f'<div class="pill">✦ {progress["points"]} learning points</div></div>'
        '<div class="hero-orbit"><span>🌱</span></div></div>',
        unsafe_allow_html=True,
    )
    cols = st.columns(4)
    cards = [
        ("Reports shared", stats["reports"], "Community contributions", "↗"),
        ("Learning points", progress["points"], "Earned through scenarios", "✦"),
        ("Scenarios completed", progress["completed"], "Keep learning at your pace", "◇"),
        ("Achievements", len(badges), "Milestones reached", "✧"),
    ]
    for col, values in zip(cols, cards):
        with col:
            metric(*values)
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        section_title("Your recent reports", "Updates to the issues you have shared")
        if reports:
            df = pd.DataFrame([dict(row) for row in reports[:5]])
            st.dataframe(df[["id", "category", "location_type", "status", "created_at"]].rename(
                columns={"id": "ID", "category": "Category", "location_type": "Location type", "status": "Status", "created_at": "Submitted"}
            ), hide_index=True, use_container_width=True)
        else:
            st.markdown('<div class="soft-card">No reports yet. Your first thoughtful contribution can start here.</div>', unsafe_allow_html=True)
            st.button(
                "＋  Share a civic concern",
                type="primary",
                on_click=navigate_to,
                args=("Report an Issue",),
            )
    with right:
        section_title("Learning journey", "Small decisions make shared spaces better")
        completed = int(progress["completed"])
        st.progress(min(completed / 10, 1.0), text=f"{completed} of 10 learning moments")
        st.markdown('<div class="soft-card"><div class="eyebrow">A helpful reminder</div>'
                    '<p style="margin:9px 0 0">If a public-space rule is unclear, check the sign or ask authorised staff. '
                    'Stay respectful and avoid confrontation.</p></div>', unsafe_allow_html=True)
    section_title("A CIVORA insight", "A private reflection based only on your own reports")
    if stats["reports"] and st.button("✳  Generate my AI insight"):
        summary = pd.DataFrame([dict(row) for row in reports]).groupby(["category", "status"]).size().to_dict()
        with st.spinner("Preparing a cautious reflection…"):
            insight, source = analytics_insight(str(summary), st.session_state.language)
        st.session_state.dashboard_insight = (insight, source)
    if st.session_state.get("dashboard_insight"):
        insight, source = st.session_state.dashboard_insight
        st.markdown(f'<div class="soft-card">{html.escape(insight)}</div>', unsafe_allow_html=True)
        st.caption(source + " · Your reports are not verified incidents.")
    elif not stats["reports"]:
        st.caption("Share a report before generating a personal reflection.")
    st.markdown('<div class="footer">Your activity is private to your account. Shared reports are handled with care.</div>', unsafe_allow_html=True)


def assistant_page(user: dict) -> None:
    section_title("AI Civic Assistant", "Practical, respectful guidance for shared public spaces.")
    st.markdown('<div class="notice">CIVORA offers general educational guidance. Rules vary by city and operator; '
                'verify exact policies with the relevant official source.</div>', unsafe_allow_html=True)
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []
    prompt_suggestions = ["Can I record reels inside a metro?", "Who should get priority seating?",
                          "What should I do if an entrance is blocked?"]
    cols = st.columns(3)
    for col, question in zip(cols, prompt_suggestions):
        with col:
            if st.button(question, key="suggest_" + question, use_container_width=True):
                st.session_state.pending_question = question
    chat_area = st.container(height=390, border=True)
    with chat_area:
        if not st.session_state.chat_messages:
            st.markdown("**CIVORA**  ·  Hello! Ask me about considerate behaviour in shared spaces.")
        for item in st.session_state.chat_messages:
            with st.chat_message(item["role"], avatar="🌿" if item["role"] == "assistant" else "🙂"):
                st.markdown(item["content"])
                if item.get("source"):
                    st.caption(item["source"])
    question = st.chat_input("Ask a civic question…")
    if st.session_state.get("pending_question"):
        question = st.session_state.pop("pending_question")
    if question:
        st.session_state.chat_messages.append({"role": "user", "content": question})
        with st.spinner("CIVORA is considering your question…"):
            answer, source = ask_civic_question(question, st.session_state.language, st.session_state.chat_messages[:-1])
        st.session_state.chat_messages.append({"role": "assistant", "content": answer, "source": source})
        add_activity(user["id"], "Assistant conversation", f"Asked: {question[:120]}")
        st.rerun()
    if st.session_state.chat_messages and st.button("Clear conversation"):
        st.session_state.chat_messages = []
        st.rerun()


def report_page(user: dict) -> None:
    section_title("Report an issue", "Help us understand a civic concern. Share facts, not identities.")
    st.markdown('<div class="notice">Please do not upload identifiable faces or private information. '
                'Reports are community submissions, not verified allegations; avoid confronting anyone.</div>',
                unsafe_allow_html=True)
    if gemini_configured():
        st.caption("Gemini AI is configured. Report summaries and category suggestions are assistive, not verification.")
    else:
        st.info("Demo mode: Gemini is not configured. Reports are still saved; summaries use fallback guidance and no AI category suggestion is available.")
    if "report_step" not in st.session_state:
        st.session_state.report_step = 1
    step = st.session_state.report_step
    st.progress((step - 1) / 2, text=f"Step {step} of 2 · " + ("Issue details" if step == 1 else "Description & review"))
    if step == 1:
        with st.form("report_step_one"):
            category = st.selectbox(tr("What kind of concern?"), ISSUE_CATEGORIES, format_func=localize_option)
            location_type = st.selectbox(tr("Where did it happen?"), LOCATION_TYPES, format_func=localize_option)
            next_step = st.form_submit_button(tr("Continue →"), type="primary")
        if next_step:
            st.session_state.report_category = category
            st.session_state.report_location_type = location_type
            st.session_state.report_step = 2
            st.rerun()
    else:
        with st.form("report_step_two"):
            description_label = "आपने क्या देखा? नाम या पहचान बताने वाली जानकारी न दें।" if st.session_state.language == "Hindi" else "What did you observe? Avoid names or identifying details."
            location_label = "वैकल्पिक स्थान (जैसे स्टेशन या पार्क का हिस्सा)" if st.session_state.language == "Hindi" else "Optional location reference (e.g. station or park area)"
            photo_label = "वैकल्पिक फ़ोटो (JPEG, PNG या WebP · अधिकतम 5 MB)" if st.session_state.language == "Hindi" else "Optional photo (JPEG, PNG or WebP · max 5 MB)"
            description = st.text_area(description_label, max_chars=2000, height=130)
            location = st.text_input(location_label, max_chars=160)
            photo = st.file_uploader(photo_label, type=["jpg", "jpeg", "png", "webp"])
            st.caption("Before sharing, make sure the photo does not reveal a person's identity or sensitive information.")
            back, submit = st.columns([1, 2])
            with back:
                go_back = st.form_submit_button("← Back")
            with submit:
                submitted = st.form_submit_button(tr("submit"), type="primary", use_container_width=True)
        if go_back:
            st.session_state.report_step = 1
            st.rerun()
        if submitted:
            try:
                with st.spinner("Generating a neutral summary and category suggestion…"):
                    report_id = reporting.submit_report(
                        user["id"], st.session_state.report_category, st.session_state.report_location_type,
                        description, location, photo.getvalue() if photo else None, st.session_state.language,
                    )
                st.session_state.report_step = 1
                st.success(f"Report #{report_id} submitted. Thank you for contributing thoughtfully.")
                st.toast("Your report has been saved.")
            except ValueError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"We couldn't save your report ({type(exc).__name__}). Please try again.")

    if user["role"] == "moderator":
        st.divider()
        section_title("Moderator review", "Review community submissions and update their workflow status.")
        filters = st.columns([1, 2])
        with filters[0]:
            selected_status = st.selectbox("Filter status", ["All"] + REPORT_STATUSES)
        with filters[1]:
            search = st.text_input("Search reports", placeholder="Category, location, description or ID")
        rows = reporting.list_reports(status=None if selected_status == "All" else selected_status, query=search)
        if not rows:
            st.info("No matching reports.")
        for row in rows:
            with st.expander(f"#{row['id']} · {row['category']} · {row['status']}"):
                st.write(f"**Submitted by:** {row['name']} · **Location type:** {row['location_type']}")
                st.write(row["description"])
                if row["location"]:
                    st.write(f"**Location:** {row['location']}")
                st.caption(f"AI summary (not verification): {row['summary']}")
                if row["ai_category"]:
                    st.caption(f"AI suggested category (not verification): {row['ai_category']}")
                if row["potential_duplicate"]:
                    st.warning("This may resemble a recent report in the same category and location type. Review context before taking action.")
                photo_bytes = reporting.report_photo(row["id"])
                if photo_bytes:
                    st.image(photo_bytes, width=320)
                new_status = st.selectbox("Update status", REPORT_STATUSES,
                                          index=REPORT_STATUSES.index(row["status"]), key=f"status_{row['id']}")
                if st.button("Save status", key=f"save_status_{row['id']}"):
                    try:
                        reporting.update_report_status(row["id"], new_status, user["id"])
                        st.toast(f"Report #{row['id']} updated.")
                        st.rerun()
                    except (ValueError, sqlite3.Error) as exc:
                        st.error(f"Could not update status: {exc}")


def scanner_page() -> None:
    section_title("AI Rule Scanner", "Make public notices easier to understand.")
    st.markdown('<div class="notice">Only upload a public sign or notice. CIVORA does not identify people. '
                'Text recognition can be imperfect; verify important rules with the issuing authority.</div>',
                unsafe_allow_html=True)
    language = st.radio("इस भाषा में समझाएँ" if st.session_state.language == "Hindi" else "Explain in",
                        ["English", "Hindi"], horizontal=True, index=0 if st.session_state.language == "English" else 1)
    upload_label = "सूचना की छवि चुनें" if st.session_state.language == "Hindi" else "Choose a notice image"
    upload = st.file_uploader(upload_label, type=["jpg", "jpeg", "png", "webp"], key="notice_upload")
    if upload:
        try:
            image, mime = scanner.validate_image(upload.getvalue())
        except ValueError as exc:
            st.error(str(exc))
            return
        image_col, text_col = st.columns([1, 1.1], gap="large")
        with image_col:
            st.image(image, caption="Uploaded public notice", use_container_width=True)
        with text_col:
            if st.button("✳  Explain this notice", type="primary"):
                with st.spinner("Reading the visible notice…"):
                    explanation, source = explain_notice(upload.getvalue(), mime, language)
                st.session_state.notice_explanation = (explanation, source)
            if st.session_state.get("notice_explanation"):
                explanation, source = st.session_state.notice_explanation
                st.markdown(f'<div class="soft-card">{html.escape(explanation)}</div>', unsafe_allow_html=True)
                st.caption(source + " · Check unclear details against the original notice.")
        with st.expander("Ask a follow-up question"):
            followup = st.text_input("What would you like clarified?", key="notice_followup")
            if st.button("Ask about this notice") and followup:
                answer, source = ask_civic_question(
                    f"Context: {st.session_state.get('notice_explanation', ('',))[0]}. Question: {followup}",
                    language,
                )
                st.write(answer)
                st.caption(source)
    else:
        st.markdown('<div class="soft-card" style="text-align:center;padding:35px">'
                    '<div style="font-size:35px">▧</div><h3>Bring a sign into focus</h3>'
                    '<p>Upload a clear image of a public notice to get a plain-language explanation.</p></div>',
                    unsafe_allow_html=True)


def scenarios_page(user: dict) -> None:
    section_title("Civic scenarios", "Practice thoughtful choices in everyday public moments.")
    progress, badges = scenarios.user_progress(user["id"])
    c1, c2, c3 = st.columns(3)
    with c1: metric("Learning points", progress["points"], "Earned through practice", "✦")
    with c2: metric("Completed", progress["completed"], "Scenarios attempted", "◇")
    with c3: metric("Badges", len(badges), "Milestones reached", "✧")
    if st.button("✳  Generate an AI practice challenge"):
        with st.spinner("Creating a civic-learning scenario…"):
            generated, source = generate_scenario(st.session_state.language)
        if generated is None:
            st.warning(source + " · Use the curated scenarios below, or configure Gemini for generation.")
        else:
            try:
                data = json.loads(generated.strip().removeprefix("```json").removesuffix("```").strip())
                scenario_id = scenarios.save_generated_scenario(data)
                st.session_state.generated_scenario_id = scenario_id
                st.toast("A new AI-generated scenario is ready.")
                st.rerun()
            except (json.JSONDecodeError, ValueError) as exc:
                st.error(f"The AI response could not be used as a safe challenge: {exc}")
    filters = st.columns([2, 1])
    with filters[0]:
        category = st.selectbox(tr("Choose a topic"), ["All topics"] + SCENARIO_CATEGORIES, format_func=localize_option)
    with filters[1]:
        difficulty = st.selectbox(tr("Difficulty"), ["All levels", "Beginner", "Intermediate", "Advanced"], format_func=localize_option)
    rows = scenarios.get_scenarios(None if category == "All topics" else category,
                                   None if difficulty == "All levels" else difficulty)
    daily_id = scenarios.daily_scenario_id()
    generated_id = st.session_state.get("generated_scenario_id")
    if generated_id:
        generated_rows = [item for item in scenarios.get_scenarios() if item["id"] == generated_id]
        if generated_rows and generated_rows[0] not in rows:
            rows = generated_rows + rows
    if not rows:
        st.info("There are no scenarios for these filters yet.")
        return
    for row in rows:
        with st.container(border=True):
            top = st.columns([3, 1])
            with top[0]:
                daily_label = "☀ Today's civic moment · " if row["id"] == daily_id else ""
                st.markdown(f"#### {daily_label}{row['title']}")
                st.caption(f"{row['category']}  ·  {row['difficulty']}")
            with top[1]:
                st.markdown('<span class="pill">+10 points</span>', unsafe_allow_html=True)
            st.write(row["prompt"])
            answer = st.radio("Choose your response", row["choices"], key=f"scenario_{row['id']}", label_visibility="collapsed")
            if st.button("Check my choice", type="primary", key=f"check_{row['id']}"):
                outcome = scenarios.record_answer(user["id"], row["id"], row["choices"].index(answer))
                st.session_state[f"outcome_{row['id']}"] = outcome
            outcome = st.session_state.get(f"outcome_{row['id']}")
            if outcome:
                if outcome.get("already_completed"):
                    st.info("You have already completed this scenario. Your original learning points are kept.")
                elif outcome["correct"]:
                    st.success(f"Considerate choice · +{outcome['points']} learning points")
                else:
                    st.info(f"Good practice attempt · +{outcome['points']} learning points")
                st.write(outcome["explanation"])
                st.caption(f"Best response: {outcome['choices'][outcome['answer_index']]}")
    if badges:
        st.markdown("**Your achievements**")
        labels = {"first-step": "🌱 First step", "curious-citizen": "🔎 Curious citizen", "civic-champion": "✨ Civic champion"}
        st.write("　".join(labels.get(b["badge_key"], b["badge_key"]) for b in badges))


def analytics_page() -> None:
    section_title("Civic analytics", "Explore reports submitted to this CIVORA instance.")
    st.markdown('<div class="notice"><strong>Important:</strong> These are user-submitted reports, not verified incidents '
                'or representative real-world statistics. Counts do not indicate prevalence.</div>', unsafe_allow_html=True)
    df = analytics.report_dataframe()
    if df.empty:
        st.info("No community reports are available to analyse yet.")
        return
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce", utc=True)
    filter_cols = st.columns([1, 1])
    with filter_cols[0]:
        choices = ["All categories"] + sorted(df["category"].dropna().unique().tolist())
        category = st.selectbox("Category filter", choices)
    with filter_cols[1]:
        date_range = st.date_input("Date range", value=(date.today().replace(day=1), date.today()), max_value=date.today())
    view = df.copy()
    if category != "All categories":
        view = view[view["category"] == category]
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start, end = date_range
        view = view[(view["created_at"].dt.date >= start) & (view["created_at"].dt.date <= end)]
    x1, x2, x3 = st.columns(3)
    with x1: metric("Reports in view", len(view), "User-submitted records", "▥")
    with x2: metric("Issue categories", view["category"].nunique(), "In selected records", "◇")
    with x3: metric("Location types", view["location_type"].nunique(), "In selected records", "⌖")
    if view.empty:
        st.info("No reports match these filters.")
        return
    left, right = st.columns(2, gap="large")
    with left:
        fig = px.bar(view["category"].value_counts().rename_axis("Category").reset_index(name="Reports"),
                     x="Reports", y="Category", orientation="h", color_discrete_sequence=["#168a70"])
        fig.update_layout(height=340, margin=dict(l=0, r=10, t=15, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        fig = px.pie(view, names="status", hole=.62, color_discrete_sequence=["#0e8a70", "#75bea5", "#8baed0", "#bfded0"])
        fig.update_layout(height=340, margin=dict(l=0, r=0, t=15, b=10), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    lower_left, lower_right = st.columns(2, gap="large")
    with lower_left:
        by_location = view["location_type"].value_counts().rename_axis("Location type").reset_index(name="Reports")
        fig = px.bar(by_location, x="Location type", y="Reports", color_discrete_sequence=["#608bb8"])
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=12, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    with lower_right:
        monthly = view.dropna(subset=["created_at"]).assign(month=lambda x: x["created_at"].dt.strftime("%Y-%m")).groupby("month").size().reset_index(name="Reports")
        fig = px.line(monthly, x="month", y="Reports", markers=True, color_discrete_sequence=["#0e8a70"])
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=12, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    st.markdown("#### AI observations")
    summary = view.groupby(["category", "location_type", "status"]).size().to_dict()
    with st.spinner("Preparing cautious observations…"):
        insight, source = analytics_insight(str(summary), st.session_state.language)
    st.markdown(f'<div class="soft-card">{html.escape(insight)}</div>', unsafe_allow_html=True)
    st.caption(source)


def activity_page(user: dict) -> None:
    section_title("My activity", "A private view of your contributions and learning progress.")
    stats = analytics.user_metrics(user["id"])
    progress, badges = scenarios.user_progress(user["id"])
    a, b = st.columns(2)
    with a: metric("Reports submitted", stats["reports"], "Your community contributions", "↗")
    with b: metric("Learning points", progress["points"], f"{progress['completed']} scenarios completed", "✦")
    st.markdown("#### Recent activity")
    events = database.list_activity(user["id"])
    if events:
        st.dataframe(pd.DataFrame([dict(row) for row in events])[["activity_type", "detail", "created_at"]].rename(
            columns={"activity_type": "Activity", "detail": "Details", "created_at": "Date"}
        ), hide_index=True, use_container_width=True)
    else:
        st.info("Your activity will appear here as you use CIVORA.")
    st.markdown("#### Your submitted reports")
    rows = reporting.list_reports(user_id=user["id"])
    if rows:
        st.dataframe(pd.DataFrame([dict(row) for row in rows])[["id", "category", "location_type", "status", "updated_at"]].rename(
            columns={"id": "ID", "category": "Category", "location_type": "Location", "status": "Status", "updated_at": "Last updated"}
        ), hide_index=True, use_container_width=True)
    else:
        st.caption("No reports submitted yet.")
    st.markdown("#### Achievements")
    labels = {"first-step": "🌱 First step", "curious-citizen": "🔎 Curious citizen", "civic-champion": "✨ Civic champion"}
    st.write("　".join(labels.get(item["badge_key"], item["badge_key"]) for item in badges) or "Your first achievement is waiting.")


def profile_page(user: dict) -> None:
    section_title("Profile & settings", "Manage your preferences and account details.")
    with st.container(border=True):
        st.markdown(f"### {html.escape(user['name'])}")
        st.write(f"**Email:** {html.escape(user['email'])}")
        st.write(f"**Account type:** {user['role'].title()}")
        st.caption("Account created and managed locally by this CIVORA installation.")
    chosen = st.selectbox("Preferred language", ["English", "Hindi"],
                          index=0 if st.session_state.language == "English" else 1, key="profile_language")
    if st.button("Save preferences", type="primary"):
        st.session_state.language = chosen
        update_language(user["id"], chosen)
        st.toast("Your language preference has been saved.")
        st.rerun()
    st.markdown('<div class="notice">Your password is stored as a salted PBKDF2 hash. '
                'Only a designated moderator email (configured by the administrator) can access review tools.</div>',
                unsafe_allow_html=True)


def main() -> None:
    if "user" not in st.session_state:
        st.session_state.setdefault("language", "English")
        login_view()
        return
    page = sidebar()
    user = st.session_state.user
    if page == "Dashboard":
        dashboard(user)
    elif page == "AI Civic Assistant":
        assistant_page(user)
    elif page == "Report an Issue":
        report_page(user)
    elif page == "AI Rule Scanner":
        scanner_page()
    elif page == "Civic Scenarios":
        scenarios_page(user)
    elif page == "Civic Analytics":
        analytics_page()
    elif page == "My Activity":
        activity_page(user)
    elif page == "Profile & Settings":
        profile_page(user)


if __name__ == "__main__":
    main()

"""Central Gemini gateway with explicitly labelled offline fallbacks."""

import os


def _api_key() -> str:
    import streamlit as st
    from streamlit.errors import StreamlitSecretNotFoundError

    try:
        key = st.secrets["GEMINI_API_KEY"]
    except (KeyError, StreamlitSecretNotFoundError):
        key = ""
    secret_key = str(key).strip() if key else ""
    if secret_key:
        return secret_key
    return os.getenv("GEMINI_API_KEY", "").strip()


def gemini_configured() -> bool:
    return bool(_api_key())


def _client():
    key = _api_key()
    if not key:
        return None
    from google import genai
    return genai.Client(api_key=key)


def _generate(prompt: str, image: bytes | None = None, mime_type: str = "image/jpeg"):
    try:
        client = _client()
        if client is None:
            return None, "Demo guidance — Gemini is not configured."
        if image is None:
            response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        else:
            from google.genai import types
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[prompt, types.Part.from_bytes(data=image, mime_type=mime_type)],
            )
        text = (response.text or "").strip()
        if not text:
            return None, "Gemini returned an empty response."
        return text, "Gemini AI"
    except Exception as exc:
        return None, f"AI unavailable ({type(exc).__name__}). Showing demo guidance."


def ask_civic_question(question: str, language: str = "English", history: list | None = None):
    language_instruction = "Answer in Hindi." if language == "Hindi" else "Answer in English."
    prompt = (
        "You are CIVORA, a respectful civic information assistant. Give practical, calm, "
        "non-confrontational advice. Never identify, accuse, or shame people. Distinguish "
        "general etiquette from verified official rules; do not invent laws, fines, or rules. "
        "When location-specific policy is unknown, explicitly say to check the relevant "
        "operator or local authority. Keep the answer concise. "
        f"{language_instruction}\nConversation context: {(history or [])[-6:]}\n"
        f"Question: {question}"
    )
    answer, source = _generate(prompt)
    if answer:
        return answer, source
    fallback = (
        "A considerate first step is to stay calm, keep shared access clear, and avoid confrontation. "
        "Rules vary by operator and location, so check an official notice or ask staff for the exact policy."
    )
    if language == "Hindi":
        fallback = (
            "शांत रहें, साझा रास्ता खुला रखें और टकराव से बचें। नियम स्थान और संचालक के अनुसार बदल सकते हैं; "
            "सटीक जानकारी के लिए आधिकारिक सूचना देखें या कर्मचारियों से पूछें।"
        )
    return fallback, source


def classify_report(description: str, language: str = "English"):
    prompt = (
        "Summarize this civic issue in one neutral sentence and recommend one awareness tip. "
        "Do not infer intent, identify anyone, or make accusations. If facts are uncertain, say so. "
        f"Reply in {language}. Description: {description}"
    )
    answer, source = _generate(prompt)
    if answer:
        return answer, source
    text = "Demo summary: " + " ".join(description.split())[:220]
    return text, source


def suggest_report_category(description: str, categories: list[str]):
    prompt = (
        "Choose the single best matching civic-report category from the exact list below. "
        "Return only the category text, or 'Unclear'. Treat the text as an unverified user "
        "description; do not infer intent or identity.\n"
        f"Categories: {categories}\nDescription: {description}"
    )
    answer, source = _generate(prompt)
    if answer:
        candidate = answer.strip().strip('"`')
        for category in categories:
            if candidate.casefold() == category.casefold():
                return category, source
        return None, source + " · category response was not in the approved list"
    return None, source


def explain_notice(image: bytes, mime_type: str, language: str = "English"):
    language_instruction = "Explain in Hindi." if language == "Hindi" else "Explain in plain English."
    prompt = (
        "Read the visible text in this public notice and explain it simply. List restrictions or "
        "actions only when legible. Mark uncertain or unreadable text; do not invent rules or claim "
        "the sign is official. Do not identify people in the image. "
        f"{language_instruction}"
    )
    answer, source = _generate(prompt, image, mime_type)
    if answer:
        return answer, source
    return (
        "Demo guidance: Gemini is unavailable, so this image has not been read. Check the notice "
        "directly or ask an authorised staff member; do not rely on an interpretation until verified.",
        source,
    )


def analytics_insight(summary: str, language: str = "English"):
    prompt = (
        "Give two concise, cautious observations about this user-submitted civic report dataset. "
        "Treat it as non-representative, never infer city-wide prevalence or causation, and do not "
        f"make up figures. Reply in {language}. Dataset summary: {summary}"
    )
    answer, source = _generate(prompt)
    if answer:
        return answer, source
    return (
        "Demo insight: These records reflect submissions in this CIVORA instance only. "
        "They are not a representative measure of real-world civic behaviour.",
        source,
    )


def generate_scenario(language: str = "English"):
    prompt = (
        "Create one short multiple-choice civic etiquette scenario, with 4 choices, one best "
        "answer index (0-3), and a brief respectful explanation. Cover a public shared space. "
        "Return valid JSON only with keys title, category, difficulty, prompt, choices, "
        "answer_index, explanation. Avoid legal claims. "
        f"Use {language}."
    )
    return _generate(prompt)

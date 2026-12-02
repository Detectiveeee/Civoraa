# CIVORA

CIVORA is a Streamlit civic-learning and community participation app. It offers
respectful guidance, optional community reports, public-notice explanations,
scenario-based learning, and transparent summaries of locally submitted data.

It is an educational prototype, not an enforcement or incident-verification
system. It does not identify people, use facial recognition, or encourage
confrontation. Reports are user submissions and must not be presented as
verified facts or representative measures of real-world behaviour.

## Run locally

Python 3.10 or later is recommended.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:GEMINI_API_KEY = "your-key" # optional
$env:CIVORA_MODERATOR_EMAIL = "moderator@example.com" # optional
python -m streamlit run app.py
```

The app reads `GEMINI_API_KEY` from Streamlit secrets first and falls back to
the environment variable for local development. Without a configured key, AI
features automatically use clearly labelled demo guidance. Image reading, AI
responses, report summaries/classification, generated scenarios, and data
insights require a valid Gemini API key. Configure Streamlit secrets with:

Gemini requests use Google's official `google-genai` Python SDK, listed in
`requirements.txt`. API keys are passed directly to the SDK client and are not
written to the database or application logs.

```toml
# .streamlit/secrets.toml (keep private; do not commit)
GEMINI_API_KEY = "your-key"
CIVORA_MODERATOR_EMAIL = "moderator@example.com"
```

The configured moderator email receives the moderator role when registering.
Set that value securely before deployment; do not expose moderator credentials
or API keys in the repository.

## Features

- Personal dashboard and account-specific activity.
- Civic assistant with English/Hindi response selection and transparent AI/demo labels.
- Two-step civic report form, optional image, AI summary/category suggestion,
  SQLite persistence, and configured moderator review tools.
- Public-notice image scanner with file validation and Gemini vision.
- Curated scenario learning with persistent points and one-time challenge scoring;
  Gemini-generated challenges are available when configured.
- Interactive Plotly analytics with date/category filters and explicit
  non-representative-data notices.
- English/Hindi navigation and language preferences.

## Data and privacy

SQLite data is stored in `data/civora.db` by default. Set `CIVORA_DB_PATH` to
choose another local path. Keep the database and uploaded report photos on a
trusted host, publish an appropriate retention/privacy policy before public
deployment, and restrict moderator access. Users are asked not to upload
identifiable faces or private information. Uploaded report photos are stored
in SQLite; this prototype does not automatically redact them.

The app uses salted PBKDF2-HMAC-SHA256 password hashes and parameterized SQL.
Use HTTPS, managed secrets, backups, rate limits, and a production-grade
authentication/review process before exposing this prototype to the public.

## Tests

```powershell
python -m unittest discover -s tests -v
```


"""
Configuration settings for the ticket management system
"""

import os
from dotenv import load_dotenv

# Load local environment variables.
load_dotenv()


def get_setting(name, default=""):
    """
    Read configuration from:
    1. Local environment / .env
    2. Streamlit Cloud secrets
    3. Default value
    """

    value = os.getenv(name)

    if value not in (None, ""):
        return value

    try:
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return default


# --------------------------------------------------
# OpenAI / CrewAI Configuration
# --------------------------------------------------

OPENAI_API_KEY = get_setting("OPENAI_API_KEY")

LLM_MODEL = get_setting(
    "LLM_MODEL",
    "gpt-4.1-nano"
)

BASE_URL = get_setting(
    "BASE_URL",
    "https://api.customer.one/api/v1/euri"
)


# --------------------------------------------------
# Email Configuration
# --------------------------------------------------

SMTP_SERVER = get_setting(
    "SMTP_SERVER",
    "smtp.gmail.com"
)

SMTP_PORT = int(
    get_setting("SMTP_PORT", "587")
)

SMTP_USERNAME = get_setting("SMTP_USERNAME")
SMTP_PASSWORD = get_setting("SMTP_PASSWORD")
EMAIL_FROM = get_setting("EMAIL_FROM")


# --------------------------------------------------
# Database Configuration - PostgreSQL (Neon)
# --------------------------------------------------

DATABASE_URL = get_setting("DATABASE_URL").strip()


# --------------------------------------------------
# Organization Context for customerSupport
# --------------------------------------------------

ORG_CONTEXT = {
    "product": "customerSupport - AI-Powered Ticket Resolution System",
    "stack": {
        "backend": "FastAPI + PostgreSQL + Redis",
        "streaming": "HLS via CDN + DRM",
        "auth": "OTP provider + fallback provider",
        "payments": "Payment gateway + webhook processor",
        "observability": "Sentry + Datadog + CloudWatch",
    },
    "recent_changes": [
        {
            "date": "2026-01-15",
            "release": "v2.7.0",
            "notes": [
                "New dashboard query optimization attempt",
                "Payment unlock logic refactor to async worker",
                "Live test engine updated for new question formats",
                "OTP provider primary route updated for cost savings",
            ],
        }
    ],
    "known_incidents": [
        {
            "date": "2025-12-28",
            "summary": "OTP delays during 7–10pm IST due to provider throttling",
            "mitigation": "Added fallback provider but not fully rolled out to all regions",
        },
        {
            "date": "2026-01-10",
            "summary": "Payment deducted but unlock delay due to webhook retries backlog",
            "mitigation": "Scaled worker, but queue alerts were not tuned",
        }
    ],
    "sla_targets": {
        "dashboard_p95_ms": 1200,
        "video_rebuffer_rate": "<1%",
        "otp_delivery_s": "<15s",
        "payment_unlock_s": "<30s",
        "crash_free_sessions": ">=99.5%",
    }
}


# --------------------------------------------------
# Streamlit Configuration
# --------------------------------------------------

STREAMLIT_PORT = int(
    get_setting("STREAMLIT_PORT", "8501")
)

ADMIN_PASSWORD = get_setting(
    "ADMIN_PASSWORD",
    "admin123"
)

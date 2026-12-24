
# ============================================================
# ENTERPRISE GRAPHRAG
# PART 1/20 — CORE APPLICATION + DESIGN SYSTEM + API ENGINE
# ============================================================

import os
import json
import requests
import streamlit as st
from datetime import datetime, timezone
from urllib.parse import urlencode


st.set_page_config(
    page_title="Enterprise GraphRAG",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.set_option("client.toolbarMode", "minimal")

# ------------------------------------------------------------
# APPLICATION CONFIGURATION
# ------------------------------------------------------------

API_BASE = os.getenv(
    "GRAPHRAG_API_URL",
    "https://enterprise-ke-3.onrender.com"
).rstrip("/")

PRODUCT_NAME = "Enterprise GraphRAG"

if "token" not in st.session_state:
    st.session_state.token = None

if "user" not in st.session_state:
    st.session_state.user = None

if "page" not in st.session_state:
    st.session_state.page = "Home"

if "auth_mode" not in st.session_state:
    st.session_state.auth_mode = "login"

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

if "search_query" not in st.session_state:
    st.session_state.search_query = ""

if "api_status" not in st.session_state:
    st.session_state.api_status = None


# ------------------------------------------------------------
# DESIGN SYSTEM
# ------------------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #070b14;
    --surface: rgba(15, 23, 42, 0.72);
    --surface-solid: #0d1424;
    --border: rgba(148, 163, 184, 0.14);
    --border-glow: rgba(0, 210, 255, 0.45);
    --text: #f1f5f9;
    --muted: #94a3b8;
    --neo-blue: #2563eb;
    --neo-cyan: #00d2ff;
    --neo-emerald: #00e599;
    --neo-violet: #7c3aed;
    --ease: cubic-bezier(0.16, 1, 0.3, 1);
}

/* ---------- Living Motion Keyframes ---------- */
@keyframes auroraDrift {
    0%   { transform: translate(0%, 0%) scale(1); filter: hue-rotate(0deg); }
    33%  { transform: translate(6%, -5%) scale(1.08); filter: hue-rotate(18deg); }
    66%  { transform: translate(-5%, 6%) scale(0.96); filter: hue-rotate(-14deg); }
    100% { transform: translate(0%, 0%) scale(1); filter: hue-rotate(0deg); }
}

@keyframes gridDrift {
    0%   { background-position: 0 0; }
    100% { background-position: 48px 48px; }
}

@keyframes gradientFlow {
    0%   { background-position: 0% 50%; }
    50%  { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

@keyframes fadeUp {
    from { opacity: 0; transform: translateY(14px); }
    to   { opacity: 1; transform: translateY(0); }
}

@keyframes pulseGlow {
    0%   { box-shadow: 0 0 0 0 rgba(0, 229, 153, 0.55); }
    70%  { box-shadow: 0 0 0 9px rgba(0, 229, 153, 0); }
    100% { box-shadow: 0 0 0 0 rgba(0, 229, 153, 0); }
}

/* ---------- Base + Moving Aurora Background ---------- */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, sans-serif !important;
    color: var(--text) !important;
}

.stApp {
    background: var(--bg) !important;
    position: relative;
    overflow-x: hidden;
}

/* Drifting Neo4j color aurora layer */
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stHeader"] {
    background-color: #070b14 !important;
    background-image:
        radial-gradient(circle at 20% 25%, rgba(0, 210, 255, 0.22) 0%, transparent 40%),
        radial-gradient(circle at 80% 20%, rgba(124, 58, 237, 0.24) 0%, transparent 42%),
        radial-gradient(circle at 55% 80%, rgba(0, 229, 153, 0.16) 0%, transparent 45%) !important;
    background-size: 160% 160% !important;
    animation: gradientFlow 14s ease infinite !important;
}

.stApp::before,
.stApp::after {
    content: none !important;
    display: none !important;
}

.block-container,
[data-testid="stMainBlockContainer"] {
    position: relative !important;
    z-index: 2 !important;
    background: transparent !important;
    max-width: 1420px;
    padding-top: 1.5rem;
    padding-bottom: 3.5rem;
    animation: fadeUp 0.45s var(--ease) both;
}


[data-testid="stToolbarActions"],
[data-testid="stMainMenu"],
[data-testid="stAppDeployButton"] { display: none !important; }

/* ---------- Animated Gradient Headings ---------- */
h1 {
    font-weight: 800 !important;
    letter-spacing: -0.035em !important;
    background: linear-gradient(90deg, #ffffff 0%, #7dd3fc 40%, #00e599 75%, #ffffff 100%);
    background-size: 240% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: gradientFlow 7s ease infinite;
}

h2, h3 {
    color: var(--text) !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em !important;
}

.eg-muted, p, caption, [data-testid="stCaptionContainer"] {
    color: var(--muted) !important;
}

/* ---------- Glass Sidebar ---------- */
[data-testid="stSidebar"] {
    background: rgba(7, 11, 20, 0.86) !important;
    backdrop-filter: blur(18px);
    border-right: 1px solid var(--border) !important;
}

[data-testid="stSidebar"] .stButton > button {
    border-radius: 10px !important;
    border: 1px solid transparent !important;
    justify-content: flex-start !important;
    transition: transform 0.22s var(--ease), background 0.2s ease, border-color 0.2s ease, box-shadow 0.22s ease !important;
}

[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
    background: transparent !important;
    color: #cbd5e1 !important;
}

[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
    background: rgba(0, 210, 255, 0.1) !important;
    border-color: rgba(0, 210, 255, 0.25) !important;
    color: #ffffff !important;
    transform: translateX(4px);
}

/* ---------- Animated Brand Logo ---------- */
.eg-logo {
    width: 42px;
    height: 42px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #ffffff;
    font-size: 22px;
    font-weight: 800;
    border-radius: 13px;
    background: linear-gradient(135deg, #2563eb, #00d2ff, #00e599, #7c3aed, #2563eb);
    background-size: 320% 320%;
    animation: gradientFlow 5s ease infinite;
    box-shadow: 0 0 22px rgba(0, 210, 255, 0.35);
}

.eg-name { color: #f8fafc; font-weight: 800; font-size: 16px; }
.eg-tagline { color: var(--muted); font-size: 11px; }
.eg-section { color: #64748b; font-size: 10px; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; padding: 16px 0 6px 6px; }

/* ---------- Glass Cards & Moving Glow Metrics ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface) !important;
    backdrop-filter: blur(14px);
    border: 1px solid var(--border) !important;
    border-radius: 16px !important;
    padding: 1.15rem 1.25rem !important;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.32) !important;
    transition: transform 0.28s var(--ease), border-color 0.25s ease, box-shadow 0.28s var(--ease) !important;
    animation: fadeUp 0.5s var(--ease) both;
}

[data-testid="stVerticalBlockBorderWrapper"]:hover {
    transform: translateY(-3px);
    border-color: var(--border-glow) !important;
    box-shadow: 0 14px 40px rgba(0, 210, 255, 0.14) !important;
}

[data-testid="stMetric"] {
    background: var(--surface) !important;
    backdrop-filter: blur(14px);
    border: 1px solid var(--border) !important;
    border-radius: 16px !important;
    padding: 18px 20px !important;
    position: relative;
    overflow: hidden;
    transition: transform 0.28s var(--ease), border-color 0.25s ease, box-shadow 0.28s var(--ease) !important;
}

[data-testid="stMetric"]::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, #2563eb, #00d2ff, #00e599, #7c3aed, #2563eb);
    background-size: 260% 100%;
    animation: gradientFlow 4.5s linear infinite;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-4px);
    border-color: var(--border-glow) !important;
    box-shadow: 0 12px 34px rgba(0, 210, 255, 0.16) !important;
}

[data-testid="stMetricValue"] { color: #f8fafc !important; font-weight: 800 !important; }
[data-testid="stMetricLabel"] p { color: var(--muted) !important; font-weight: 600 !important; }

/* ---------- Primary Buttons (including Sign In form submit!) ---------- */
button[kind="primary"],
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-primaryFormSubmit"],
[data-testid="stFormSubmitButton"] button {
    background: linear-gradient(135deg, #2563eb, #0ea5e9, #7c3aed, #2563eb) !important;
    background-size: 260% 260% !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    animation: gradientFlow 6s ease infinite;
    box-shadow: 0 6px 20px rgba(37, 99, 235, 0.35) !important;
    transition: transform 0.2s var(--ease), box-shadow 0.25s ease !important;
}

button[kind="primary"]:hover,
button[data-testid="stBaseButton-primaryFormSubmit"]:hover,
[data-testid="stFormSubmitButton"] button:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 28px rgba(0, 210, 255, 0.42) !important;
}

button[kind="secondary"],
button[data-testid="stBaseButton-secondary"],
.stLinkButton > a {
    background: rgba(15, 23, 42, 0.72) !important;
    color: #e2e8f0 !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    transition: transform 0.2s var(--ease), border-color 0.2s ease, box-shadow 0.2s ease !important;
}

button[kind="secondary"]:hover,
.stLinkButton > a:hover {
    border-color: var(--border-glow) !important;
    box-shadow: 0 0 18px rgba(0, 210, 255, 0.18) !important;
    transform: translateY(-1.5px);
}

/* ---------- Inputs ---------- */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background: rgba(7, 11, 20, 0.72) !important;
    color: #f1f5f9 !important;
    border: 1px solid var(--border) !important;
    border-radius: 11px !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}

[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: var(--neo-cyan) !important;
    box-shadow: 0 0 0 3px rgba(0, 210, 255, 0.18) !important;
}

/* ---------- Live Pulsing Badge & Graph Frame ---------- */
.eg-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(0, 229, 153, 0.1);
    color: #6ee7b7;
    border: 1px solid rgba(0, 229, 153, 0.28);
    border-radius: 999px;
    padding: 4px 11px;
    font-size: 11px;
    font-weight: 600;
}

iframe {
    border-radius: 16px !important;
    border: 1px solid rgba(0, 210, 255, 0.22) !important;
    box-shadow: 0 12px 40px rgba(0, 0, 0, 0.45) !important;
}

/* ---------- Mobile Responsiveness ---------- */
@media (max-width: 768px) {
    .block-container { padding-left: 0.9rem !important; padding-right: 0.9rem !important; }
    h1 { font-size: 1.65rem !important; }
    [data-testid="stMetricValue"] { font-size: 1.45rem !important; }
}

    

</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------
# API CLIENT ENGINE
# ------------------------------------------------------------

def api_request(
    method,
    endpoint,
    payload=None,
    authenticated=True,
    timeout=45,
):
    headers = {
        "Accept": "application/json",
    }

    if authenticated and st.session_state.token:
        headers["Authorization"] = (
            f"Bearer {st.session_state.token}"
        )

    try:
        response = requests.request(
            method=method,
            url=f"{API_BASE}{endpoint}",
            headers=headers,
            json=payload,
            timeout=timeout,
        )

        try:
            result = response.json()
        except ValueError:
            result = {"detail": response.text}

        return response.status_code, result

    except requests.exceptions.Timeout:
        return 0, {"detail": "Backend request timed out."}

    except requests.exceptions.ConnectionError:
        return 0, {"detail": "Backend connection failed."}

    except requests.exceptions.RequestException as exc:
        return 0, {"detail": str(exc)}


def api_get(endpoint, authenticated=True):
    return api_request(
        "GET",
        endpoint,
        authenticated=authenticated,
    )


def api_post(endpoint, payload=None, authenticated=True):
    return api_request(
        "POST",
        endpoint,
        payload=payload,
        authenticated=authenticated,
    )


def api_delete(endpoint, authenticated=True):
    return api_request(
        "DELETE",
        endpoint,
        authenticated=authenticated,
    )


def api_health():
    status, result = api_get(
        "/health",
        authenticated=False,
    )

    st.session_state.api_status = (
        status == 200,
        result,
    )

    return status == 200, result


# ------------------------------------------------------------
# AUTHENTICATION HELPERS
# ------------------------------------------------------------


def set_authenticated(data, user=None):
    if user is not None:
        data = {
            "access_token": data,
            "user": user
        }

    if not isinstance(data, dict):
        data = {}

    st.session_state.token = (
        data.get("access_token") or data.get("token")
    )
    st.session_state.user = data.get("user")
    st.session_state.page = "Home"
    


def clear_authenticated():
    st.session_state.token = None
    st.session_state.user = None
    st.session_state.chat_messages = []
    st.session_state.page = "Home"
    st.session_state.auth_mode = "login"


def authenticated():
    return bool(
        st.session_state.token
        and st.session_state.user
    )


def current_user():
    return st.session_state.user or {}


def user_display_name():
    user = current_user()
    return user.get("full_name", "User")


def user_email():
    user = current_user()
    return user.get("email", "")


def organization_id():
    user = current_user()
    return user.get("tenant_id", "")


# ------------------------------------------------------------
# SHARED UI COMPONENTS
# ------------------------------------------------------------

def brand():
    st.markdown("""
    <div class="eg-brand">
        <div class="eg-logo">◈</div>
        <div>
            <div class="eg-name">Enterprise GraphRAG</div>
            <div class="eg-tagline">Knowledge Intelligence Platform</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def page_header(title, subtitle=None):
    st.markdown(f"# {title}")

    if subtitle:
        st.markdown(
            f'<p class="eg-muted">{subtitle}</p>',
            unsafe_allow_html=True,
        )


def card_start():
    return None


def card_end():
    return None
    


def section_label(text):
    st.markdown(
        f'<div class="eg-section">{text}</div>',
        unsafe_allow_html=True,
    )


def timestamp_now():
    return datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )


# ------------------------------------------------------------
# PART 1 PLACEHOLDER ROUTER
# Later parts expand this router with real product modules.
# ------------------------------------------------------------

def run_application():

    if not authenticated():
        return

    st.title("Enterprise GraphRAG")
    st.caption(
        "Your organization's knowledge intelligence environment."
    )

    st.info(
        "The core application engine is initialized. "
        "The product workspace will be built through "
        "Parts 2–20."
    )

    st.write("Signed in:", user_display_name())

    st.write("Organization:", organization_id())


# ------------------------------------------------------------
# ENTRY POINT
# ------------------------------------------------------------

    
# ============================================================
# PART 2/20 — AUTHENTICATION UI
# ============================================================

def login_screen():

    left, center, right = st.columns([1, 1.15, 1])

    with center:

        st.markdown("""
        <div style="text-align:center;padding:30px 0 20px">
            <div style="font-size:44px;color:#2563eb">◈</div>
            <h1 style="font-size:30px">Welcome back</h1>
            <p style="color:#718096">
                Search and discover your organization's knowledge.
            </p>
        </div>
        """, unsafe_allow_html=True)

        card_start()
        st.divider()
        CLIENT_ID = (
    os.getenv("CLIENT_ID")
    or os.getenv("GOOGLE_CLIENT_ID")
    or st.secrets.get("CLIENT_ID", "")
    or st.secrets.get("GOOGLE_CLIENT_ID", "")
    or (
        "29092714487-v7vgifn5hqpfjo7h0q63ut10jquofela.apps.googleusercontent.com"
    )
).strip()
        
     
        google_params = {
            "client_id": CLIENT_ID,
            "redirect_uri": "https://enterprise-ke-hqrlscaknjikcwz5kpndrt.streamlit.app",
            "response_type": "code",
            "scope": "openid email profile",
            "state": "streamlit_direct",
            "access_type": "online",
            "prompt": "select_account",
        }
        google_auth_url = (
            "https://accounts.google.com/o/oauth2/v2/auth?"
            + urlencode(google_params)
        )
        st.link_button(
            "Continue with Google",
            google_auth_url,
            use_container_width=True,
        )
        
        
        if "_eg_login_shown" not in st.session_state: st.session_state["_eg_login_shown"] = True
            

        with st.form("eg_login"):

            email = st.text_input(
                "Work email",
                placeholder="name@company.com",
            )

            password = st.text_input(
                "Password",
                type="password",
            )

            submitted = st.form_submit_button(
                "Sign in",
                type="primary",
                use_container_width=True,
            )

            if submitted:

                if not email.strip() or not password:
                    st.error("Enter your email and password.")

                else:

                    with st.spinner("Authenticating..."):

                        status, data = api_post(
                            "/api/v1/auth/login",
                            {
                                "email": email.strip(),
                                "password": password,
                            },
                            authenticated=False,
                        )

                    if status == 200 and data.get("access_token"):

                        set_authenticated(data)
                        st.rerun()

                    else:

                        st.error(
                            data.get(
                                "detail",
                                "Authentication failed."
                            )
                        )

        card_end()

        st.write("")

        if st.button(
            "Create a new organization",
            use_container_width=True,
        ):
            st.session_state.auth_mode = "register"
            st.rerun()


def registration_screen():

    left, center, right = st.columns([1, 1.15, 1])

    with center:

        st.markdown("""
        <div style="text-align:center;padding:25px 0 20px">
            <div style="font-size:44px;color:#2563eb">◈</div>
            <h1 style="font-size:29px">Create your workspace</h1>
            <p style="color:#718096">
                Bring your organization's knowledge together.
            </p>
        </div>
        """, unsafe_allow_html=True)

        card_start()

        with st.form("eg_register"):

            org = st.text_input(
                "Organization name",
                placeholder="Organization",
            )

            name = st.text_input(
                "Full name",
                placeholder="Your name",
            )

            email = st.text_input(
                "Work email",
                placeholder="name@company.com",
            )

            password = st.text_input(
                "Password",
                type="password",
                help="Use at least 12 characters.",
            )

            confirmation = st.text_input(
                "Confirm password",
                type="password",
            )

            submitted = st.form_submit_button(
                "Create workspace",
                type="primary",
                use_container_width=True,
            )

            if submitted:

                if not all([
                    org.strip(),
                    name.strip(),
                    email.strip(),
                    password,
                    confirmation,
                ]):
                    st.warning("Complete all fields.")

                elif len(password) < 12:
                    st.warning(
                        "Use a password of at least 12 characters."
                    )

                elif password != confirmation:
                    st.warning("Passwords do not match.")

                else:

                    payload = {
                        "organization_name": org.strip(),
                        "full_name": name.strip(),
                        "email": email.strip(),
                        "password": password,
                    }

                    with st.spinner(
                        "Creating organization..."
                    ):

                        status, data = api_post(
                            "/api/v1/auth/register",
                            payload,
                            authenticated=False,
                        )

                    if status == 200 and data.get("access_token"):

                        set_authenticated(data)
                        st.rerun()

                    else:

                        st.error(
                            data.get(
                                "detail",
                                "Workspace creation failed."
                            )
                        )

        card_end()

        st.write("")

        if st.button(
            "Return to sign in",
            use_container_width=True,
        ):
            st.session_state.auth_mode = "login"
            st.rerun()


def authentication_router():
    if authenticated():
        return True

    qp = st.query_params
    oauth_code = qp.get("code")

    if oauth_code:
        st.query_params.clear()
        with st.spinner("Signing in with Google..."):
            status, data = api_post(
                "/api/v1/auth/google/exchange",
                {
                    "code": oauth_code,
                    "redirect_uri": "https://enterprise-ke-hqrlscaknjikcwz5kpndrt.streamlit.app",
                },
                authenticated=False,
            )

        if status == 200 and isinstance(data, dict) and data.get("access_token"):
            set_authenticated(data)
            st.session_state.page = "Home"
            st.rerun()
        else:
            st.error(f"Google sign-in failed ({status}): {data}")

    if st.session_state.get("auth_mode") == "register":
        registration_screen()
    else:
        login_screen()

    return False
    
    
    


# ------------------------------------------------------------
# REPLACE PART 1 ENTRY POINT WITH THIS AT THE VERY END
# ------------------------------------------------------------
_token = st.query_params.get("session_token")
if _token and not authenticated():
    st.session_state.token = _token
    _me_res = api_get("/api/v1/auth/me")
    _me = _me_res[1] if isinstance(_me_res, tuple) and len(_me_res) == 2 else _me_res
    if isinstance(_me, dict) and (_me.get("email") or _me.get("id")):
        set_authenticated(_token, _me)
    else:
        st.session_state.token = None
        if "session_token" in st.query_params:
            del st.query_params["session_token"]
            
_gdrive_code = st.query_params.get("code")
_oauth_state = st.query_params.get("state")
if _gdrive_code and _oauth_state == "gdrive_connect" and authenticated():
    _gs, _gd = api_post(
        "/api/v1/connectors/google-drive/sync",
        {
            "code": _gdrive_code,
            "redirect_uri": "https://enterprise-ke-hqrlscaknjikcwz5kpndrt.streamlit.app",
        },
    )
    st.query_params.clear()
    if _gs == 200 and isinstance(_gd, dict):
        st.session_state["gdrive_sync_msg"] = f"Synced {_gd.get('imported_count', 0)} file(s) from Google Drive."
    else:
        st.session_state["gdrive_sync_err"] = (_gd or {}).get("detail", "Google Drive sync failed.") if isinstance(_gd, dict) else "Google Drive sync failed."
    st.session_state.page = "Sources"
    st.rerun()
    

_code = st.query_params.get("code")
if _code and not authenticated():
    _post_res = api_post(
        "/api/v1/auth/google/exchange",
        {
            "code": _code,
            "redirect_uri": "https://enterprise-ke-hqrlscaknjikcwz5kpndrt.streamlit.app",
        },
    )
    _res = _post_res[1] if isinstance(_post_res, tuple) and len(_post_res) == 2 else _post_res
    _tok = (_res or {}).get("access_token") or (_res or {}).get("token")
    if _tok:
        st.session_state.token = _tok
        set_authenticated(_tok, (_res or {}).get("user") or _res)
        st.query_params.clear()
        st.rerun()
        
    
# ============================================================
# PART 3/20 — ENTERPRISE PRODUCT SHELL
# ============================================================

PRODUCT_NAVIGATION = {
    "KNOWLEDGE": [
        ("Home", "⌂"),
        ("Search", "⌕"),
        ("Assistant", "✧"),
        ("Discover", "◉"),
    ],
    "CONTENT": [
        ("Documents", "▤"),
        ("Knowledge Graph", "◈"),
        ("Spaces", "▧"),
    ],
    "ORGANIZATION": [
        ("People", "♙"),
        ("Teams", "♧"),
    ],
    "MANAGEMENT": [
        ("Sources", "⇄"),
        ("Activity", "◷"),
        ("Settings", "⚙"),
    ],
}


def navigation_item(label, symbol):

    selected = st.session_state.page == label

    if selected:
        button_label = f"{symbol}  {label}"
    else:
        button_label = f"{symbol}  {label}"

    if st.button(
        button_label,
        key=f"nav_{label}",
        use_container_width=True,
        type="primary" if selected else "secondary",
    ):
        st.session_state.page = label
        st.rerun()


def render_sidebar():

    with st.sidebar:

        brand()

        st.markdown(
            '<div class="eg-section">Workspace</div>',
            unsafe_allow_html=True,
        )

        user = current_user()

        st.markdown(
            f"""
            <div style="
                border:1px solid #e8ebf0;
                border-radius:12px;
                padding:11px;
                margin-bottom:15px;
            ">
                <div style="font-weight:650;font-size:13px">
                    {user.get('organization_name', 'Workspace')}
                </div>
                <div style="font-size:11px;color:#7b8492">
                    Enterprise knowledge
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for section, items in PRODUCT_NAVIGATION.items():

            section_label(section)

            for label, symbol in items:
                navigation_item(label, symbol)

        st.markdown(
            '<div class="eg-divider"></div>',
            unsafe_allow_html=True,
        )

        user = current_user()

        st.markdown(
            f"""
            <div style="padding:8px 3px">
                <div style="font-weight:600;font-size:13px">
                    {user.get('full_name', 'User')}
                </div>
                <div style="font-size:11px;color:#718096">
                    {user.get('email', '')}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            "Sign out",
            use_container_width=True,
            key="eg_signout",
        ):
            clear_authenticated()
            st.rerun()


def render_topbar():

    c1, c2 = st.columns([5, 1])

    with c1:
        st.markdown(
            f"""
            <div style="
                font-size:12px;
                color:#8a94a3;
                padding-top:5px;
            ">
                Enterprise GraphRAG
                <span style="padding:0 8px">/</span>
                <strong style="color:#283447">
                    {st.session_state.page}
                </strong>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            f"""
            <div style="
                text-align:right;
                font-size:12px;
                color:#718096;
                padding-top:5px;
            ">
                Knowledge workspace
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_workspace_shell():

    render_sidebar()

    render_topbar()


# ------------------------------------------------------------
# REPLACE run_application() FROM PART 1 WITH THIS VERSION
# ------------------------------------------------------------

def run_application():

    render_workspace_shell()

    page = st.session_state.page

    if page == "Home":
        st.title("Home")

    elif page == "Search":
        st.title("Search")

    elif page == "Assistant":
        st.title("Assistant")

    elif page == "Discover":
        st.title("Discover")

    elif page == "Documents":
        st.title("Documents")

    elif page == "Knowledge Graph":
        st.title("Knowledge Graph")

    elif page == "Spaces":
        st.title("Spaces")

    elif page == "People":
        st.title("People")

    elif page == "Teams":
        st.title("Teams")

    elif page == "Sources":
        st.title("Sources")

    elif page == "Activity":
        st.title("Activity")

    elif page == "Settings":
        st.title("Settings")

    else:
        st.session_state.page = "Home"
        st.rerun()
        
# ============================================================
# PART 4/20 — KNOWLEDGE INTELLIGENCE HOME
# ============================================================

def render_home():

    page_header(
        "Good to see you, " + user_display_name(),
        "Discover, search and connect knowledge across your organization.",
    )

    st.markdown("")

    # Main enterprise search entry point
    st.markdown("""
    <div style="
        background:white;
        border:1px solid #e4e9f0;
        border-radius:18px;
        padding:22px;
        box-shadow:0 5px 25px rgba(15,23,42,.035);
    ">
        <div style="
            font-size:17px;
            font-weight:700;
            margin-bottom:5px;
        ">
            What are you looking for?
        </div>
            <div style="font-size:12px;color:#7b8492;margin-bottom:15px;">Search your organization's knowledge or ask a question.</div>
            
   </div>
    """, unsafe_allow_html=True)

    query = st.text_input(
        "Search organizational knowledge",
        placeholder="Search documents, projects, policies, people...",
        label_visibility="collapsed",
        key="home_search",
    )

    c1, c2, c3 = st.columns([1, 1, 3])

    with c1:
        if st.button(
            "Search knowledge",
            type="primary",
            use_container_width=True,
        ):
            if query.strip():
                st.session_state.search_query = query.strip()
                st.session_state.page = "Search"
                st.rerun()

    with c2:
        if st.button(
            "Ask AI",
            use_container_width=True,
        ):
            if query.strip():
                st.session_state.chat_messages.append({
                    "role": "user",
                    "content": query.strip(),
                })
            st.session_state.page = "Assistant"
            st.rerun()

    st.markdown("")

    # Knowledge overview
    st.subheader("Your knowledge workspace")

    s_docs, d_docs = api_get("/api/v1/documents")
    docs_list = d_docs if isinstance(d_docs, list) else (d_docs or {}).get("documents", []) if isinstance(d_docs, dict) else []
    s_graph, d_graph = api_get("/api/v1/graph/documents")
    graph_nodes = (d_graph or {}).get("nodes", []) if isinstance(d_graph, dict) else []
    s_team, d_team = api_get("/api/v1/team")
    people_count = len(d_team) if s_team == 200 and isinstance(d_team, list) else 1
    conn_count = sum(n.get("chunk_count", 0) for n in graph_nodes) + len(graph_nodes)
    sources_count = len({d.get("source", "upload") for d in docs_list}) if docs_list else 0

    m1, m2, m3, m4 = st.columns(4)

    m1.metric("Documents", len(docs_list), help="Connected document collection")
    m2.metric("Knowledge sources", sources_count, help="Connected source systems")
    m3.metric("Knowledge connections", conn_count, help="Graph relationships")
    m4.metric("People", people_count, help="Workspace members")


    st.markdown("")

    # AI Assistant entry card
    left, right = st.columns([1.5, 1])

    with left:

        card_start()

        st.markdown(
            '<div class="eg-card-title">✧ Knowledge Assistant</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="eg-card-subtitle">
                Ask questions about your organization's knowledge
                and find answers across information sources.
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("")

        if st.button(
            "Start a conversation",
            type="primary",
            key="home_start_assistant",
        ):
            st.session_state.page = "Assistant"
            st.rerun()

        card_end()

    with right:

        card_start()

        st.markdown(
            '<div class="eg-card-title">◈ Knowledge Graph</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="eg-card-subtitle">
                Explore the connections between documents,
                concepts and organizational information.
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("")

        if st.button(
            "Explore graph",
            key="home_graph",
        ):
            st.session_state.page = "Knowledge Graph"
            st.rerun()

        card_end()

    st.markdown("")

    # Discovery entry points
    st.subheader("Explore your knowledge")

    d1, d2, d3 = st.columns(3)

    with d1:
        card_start()
        st.markdown("### ▤ Documents")
        st.caption(
            "Find and review the documents in your workspace."
        )
        if st.button("Browse documents", key="home_docs"):
            st.session_state.page = "Documents"
            st.rerun()
        card_end()

    with d2:
        card_start()
        st.markdown("### ⇄ Sources")
        st.caption(
            "Explore the systems supplying organizational knowledge."
        )
        if st.button("View sources", key="home_sources"):
            st.session_state.page = "Sources"
            st.rerun()
        card_end()

    with d3:
        card_start()
        st.markdown("### ◉ Discover")
        st.caption(
            "Explore knowledge and find information related to your work."
        )
        if st.button("Discover knowledge", key="home_discover"):
            st.session_state.page = "Discover"
            st.rerun()
        card_end()


# ------------------------------------------------------------
# UPDATE THE run_application ROUTER
# Add Home to the router's page conditions.
# ------------------------------------------------------------

# Inside run_application(), replace:
# if page == "Home":
#     st.title("Home")
#
# With:
# if page == "Home":
#     render_home()

# ============================================================
# PART 5/20 — ENTERPRISE SEARCH
# ============================================================

def render_search():

    page_header(
        "Search",
        "Find information across your organization's knowledge.",
    )

    query = st.text_input(
        "Search",
        value=st.session_state.search_query,
        placeholder="Search policies, projects, documents...",
        key="enterprise_search_input",
    )

    c1, c2 = st.columns([1, 5])

    with c1:
        search_clicked = st.button(
            "Search",
            type="primary",
            use_container_width=True,
        )

    with c2:
        st.caption(
            "Search results are restricted to your organization's "
            "documents by the backend."
        )

    if search_clicked and query.strip():

        st.session_state.search_query = query.strip()

        with st.spinner("Searching your knowledge..."):

            status, data = api_post(
                "/api/v1/search",
                {
                    "query": query.strip(),
                    "limit": 20,
                },
            )

        if status == 200:

            st.session_state.search_results = data

        else:

            st.session_state.search_results = None

            st.error(
                data.get(
                    "detail",
                    "Search request failed."
                )
            )

    results = st.session_state.get(
        "search_results"
    )

    if not results:
        st.markdown("")
        st.info(
            "Enter a query to search your organizational documents."
        )
        return

    st.markdown("")

    st.markdown(
        f"**{results.get('count', 0)} results** "
        f"for `{results.get('query', '')}`"
    )

    st.caption(
        f"Search mode: {results.get('search_type', 'unknown')}"
    )

    documents = results.get("results", [])

    if not documents:

        st.warning("No matching documents were found.")

        return

    for index, document in enumerate(documents):

        card_start()

        st.markdown(
            f"### ▤ {document.get('filename', 'Untitled document')}"
        )

        st.caption(
            f"Source: {document.get('source', 'Unknown')}"
        )

        snippet = document.get("snippet", "")

        if snippet:

            st.markdown(
                snippet[:500]
            )

        st.markdown("")

        if st.button(
            "Open document",
            key=f"search_open_{index}",
        ):

            st.session_state.selected_document = (
                document.get("document_id")
            )

            st.session_state.page = "Documents"

            st.rerun()

        card_end()

        st.markdown("")


# In run_application(), replace the Search branch with:
#
# elif page == "Search":
#     render_search()

# ============================================================
# PART 6/20 — DOCUMENT LIBRARY
# ============================================================

def upload_file_to_backend(uploaded_file):

    headers = {}

    if st.session_state.token:
        headers["Authorization"] = (
            f"Bearer {st.session_state.token}"
        )

    try:

        response = requests.post(
            f"{API_BASE}/api/v1/documents/upload",
            headers=headers,
            files={
                "file": (
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                    uploaded_file.type or "application/octet-stream",
                )
            },
            timeout=120,
        )

        try:
            data = response.json()
        except ValueError:
            data = {"detail": response.text}

        return response.status_code, data

    except requests.RequestException as exc:

        return 0, {"detail": str(exc)}


def load_documents():

    status, data = api_get(
        "/api/v1/documents?limit=100"
    )

    if status == 200 and isinstance(data, list):
        return data

    return None


def render_documents():

    page_header(
        "Documents",
        "Manage and explore your organization's knowledge documents.",
    )

    tab_library, tab_upload = st.tabs([
        "Library",
        "Upload documents",
    ])

    with tab_upload:

        st.subheader("Add knowledge to your workspace")
        st.caption("Supported formats: PDF, DOCX, TXT, CSV (up to 25 MB per file).")

        files = st.file_uploader(
            "Select documents",
            type=["pdf", "docx", "txt", "csv"],
            accept_multiple_files=True,
            key="eg_doc_upload",
        )

        if files:
            st.markdown(f"**{len(files)} file(s) ready to index:**")
            for f in files:
                size_kb = max(1, len(f.getvalue()) // 1024)
                st.caption(f"• {f.name} ({size_kb:,} KB)")

            if st.button(
                f"Upload and index {len(files)} file(s)",
                type="primary",
                use_container_width=True,
            ):
                progress = st.progress(0)
                for idx, file in enumerate(files):
                    with st.spinner(f"Processing {file.name}..."):
                        status, data = upload_file_to_backend(file)

                    if status == 200:
                        st.success(
                            f"{file.name} indexed ({data.get('chunks_indexed', 0)} chunks)."
                        )
                    else:
                        detail = data.get("detail", "Upload failed") if isinstance(data, dict) else str(data)
                        st.error(f"{file.name}: {detail}")

                    progress.progress((idx + 1) / len(files))

    with tab_library:

        if st.button("Refresh library", key="eg_refresh_documents"):
            st.rerun()

        documents = load_documents()

        if documents is None:
            st.error("Could not load documents from your backend.")
            return

        st.markdown(f"**{len(documents)} documents**")

        if not documents:
            st.info("Your document library is empty. Upload documents to begin.")
            return

        for document in documents:
            document_id = document.get("id")
            fname = document.get("filename", "Document")
            with st.container(border=True):
                st.markdown(f"### ▤ {fname}")
                st.caption(f"Source: {document.get('source', 'Unknown')}")
                created_at = document.get("created_at")
                if created_at:
                    st.caption(f"Created: {created_at}")
                b1, b2, b3 = st.columns(3)
                with b1:
                    if st.button("View", key=f"doc_view_{document_id}", use_container_width=True):
                        st.session_state.selected_document = document_id
                        st.session_state.page = "Document Viewer"
                        st.rerun()
                with b2:
                    if st.button("Re-index Graph", key=f"doc_reindex_{document_id}", use_container_width=True):
                        with st.spinner("Extracting entities..."):
                            r_status, r_data = api_post(f"/api/v1/documents/{document_id}/reindex", {})
                        if r_status == 200:
                            st.success("Graph updated!")
                        else:
                            st.error(r_data.get("detail", "Re-index failed") if isinstance(r_data, dict) else "Re-index failed")
                with b3:
                    if st.button("Delete", key=f"doc_del_{document_id}", use_container_width=True):
                        d_status, d_data = api_delete(f"/api/v1/documents/{document_id}")
                        if d_status == 200:
                            st.rerun()
                        else:
                            st.error(d_data.get("detail", "Delete failed") if isinstance(d_data, dict) else "Delete failed")
                with st.expander("Rename"):
                    new_name = st.text_input("New filename", value=fname, key=f"doc_ren_in_{document_id}")
                    if st.button("Save name", key=f"doc_ren_btn_{document_id}"):
                        if new_name.strip():
                            n_status, n_data = api_post(f"/api/v1/documents/{document_id}/rename", {"filename": new_name.strip()})
                            if n_status == 200:
                                st.rerun()
                            else:
                                st.error(n_data.get("detail", "Rename failed") if isinstance(n_data, dict) else "Rename failed")
                                
            


# Add "Document Viewer" to navigation in Part 3
# under CONTENT:
# ("Document Viewer", "▣")
#
# In run_application(), add:
#
# elif page == "Documents":
#     render_documents()

# ============================================================
# PART 7/20 — DOCUMENT VIEWER
# ============================================================

def render_document_viewer():

    document_id = st.session_state.get(
        "selected_document"
    )

    if not document_id:

        st.warning("Select a document from the library first.")

        if st.button("Return to documents"):
            st.session_state.page = "Documents"
            st.rerun()

        return

    status, data = api_get(
        f"/api/v1/documents/{document_id}"
    )

    if status != 200:

        st.error(
            data.get(
                "detail",
                "Unable to retrieve document."
            )
        )

        return

    if st.button("← Back to documents"):
        st.session_state.page = "Documents"
        st.rerun()

    st.markdown("")

    st.title(data.get("filename", "Document"))

    st.caption(
        f"Source: {data.get('source', 'Unknown')}"
    )

    st.caption(
        f"Document ID: {data.get('id', '')}"
    )

    st.divider()

    text_content = data.get("text", "")

    if not text_content:

        st.info("This document has no extracted text.")

        return

    st.markdown("### Document content")

    st.text_area(
        "Extracted text",
        value=text_content,
        height=600,
        label_visibility="collapsed",
        disabled=True,
    )


# Add this branch to the application router:
#
# elif page == "Document Viewer":
#     render_document_viewer()

# ============================================================
# PART 8/20 — AI KNOWLEDGE ASSISTANT INTERFACE
# ============================================================

def render_assistant():

    page_header(
        "Knowledge Assistant",
        "Ask questions across your organization's documents.",
    )

    p_status, p_data = api_get("/api/v1/chat/providers")
    providers = (
        p_data.get("providers", [])
        if p_status == 200 and isinstance(p_data, dict)
        else []
    )

    c1, c2 = st.columns([3, 1])
    with c1:
        if providers:
            st.caption(f"Connected AI: {providers[0]['name']} ({providers[0]['model']})")
        else:
            st.warning("AI provider is not configured on the backend yet.")
    with c2:
        if st.button("Clear chat", use_container_width=True, key="assistant_clear_chat"):
            st.session_state.chat_messages = []
            st.rerun()

    if not st.session_state.chat_messages:
        st.markdown("### Try asking")
        suggestions = [
            "What policies are available?",
            "Find documents about our projects.",
            "What information is in our document library?",
        ]
        for i, suggestion in enumerate(suggestions):
            if st.button(
                suggestion,
                key=f"assistant_suggestion_{i}",
                use_container_width=True,
            ):
                st.session_state.pending_chat_prompt = suggestion
                st.rerun()

    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
            sources = message.get("sources") or []
            if sources:
                with st.expander(f"Sources ({len(sources)})"):
                    for src in sources:
                        st.markdown(f"**{src.get('filename', 'Document')}** (chunk {src.get('chunk_index', 0)})")
                        st.caption(src.get("snippet", "")[:350])

    prompt = st.chat_input("Ask a question about your organization...")
    if not prompt and st.session_state.get("pending_chat_prompt"):
        prompt = st.session_state.pop("pending_chat_prompt")

    if prompt:
        history_payload = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.chat_messages[-10:]
            if m.get("role") in ("user", "assistant") and m.get("content")
        ]
        st.session_state.chat_messages.append({"role": "user", "content": prompt})

        with st.chat_message("user"):
            st.write(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking with your organization's knowledge..."):
                status, data = api_post(
                    "/api/v1/chat",
                    {
                        "message": prompt,
                        "history": history_payload,
                    },
                )

            if status == 200 and isinstance(data, dict) and data.get("answer"):
                answer = data["answer"]
                st.write(answer)
                sources = data.get("sources") or []
                if sources:
                    with st.expander(f"Sources ({len(sources)})"):
                        for src in sources:
                            st.markdown(f"**{src.get('filename', 'Document')}** (chunk {src.get('chunk_index', 0)})")
                            st.caption(src.get("snippet", "")[:350])

                st.session_state.chat_messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources,
                })
            else:
                err = data.get("detail", "AI request failed.") if isinstance(data, dict) else str(data)
                st.error(err)
                st.session_state.chat_messages.append({
                    "role": "assistant",
                    "content": f"Error: {err}",
                })
                


# Router addition:
#
# elif page == "Assistant":
#     render_assistant()

# ============================================================
# PART 9/20 — KNOWLEDGE GRAPH LIBRARY
# ============================================================

def _render_interactive_pyvis(net_builder):
    try:
        import streamlit.components.v1 as components
        from pyvis.network import Network

        net = Network(
            height="500px",
            width="100%",
            bgcolor="#0b1220",
            font_color="#e2e8f0",
            directed=True,
        )
        net.barnes_hut(
            gravity=-4500,
            central_gravity=0.25,
            spring_length=190,
            spring_strength=0.04,
            damping=0.15,
        )
        net.set_options("""
        {
          "nodes": {
            "borderWidth": 2,
            "shadow": { "enabled": true, "size": 18, "x": 0, "y": 0, "color": "rgba(0,210,255,0.45)" },
            "font": { "face": "Inter, sans-serif", "size": 13, "color": "#f1f5f9", "vadjust": 6 }
          },
          "edges": {
            "color": { "color": "rgba(148,163,184,0.4)", "highlight": "#00d2ff" },
            "smooth": { "type": "dynamic" },
            "arrows": { "to": { "enabled": true, "scaleFactor": 0.65 } },
            "font": {
              "face": "Inter, sans-serif",
              "size": 10,
              "color": "#cbd5e1",
              "background": "rgba(11,18,32,0.92)",
              "strokeWidth": 0,
              "align": "horizontal"
            }
          },
          "interaction": { "hover": true, "tooltipDelay": 100, "zoomView": true }
        }
        """)
        net_builder(net)
        html = net.generate_html().replace(
            "</head>",
            "<style>body{margin:0;background:#0b1220;}#mynetwork{border:none !important;background:#0b1220;}</style></head>",
        )
        components.html(html, height=512, scrolling=False)
        return True
    except Exception:
        return False
        


def render_knowledge_graph():

    page_header(
        "Knowledge Graph",
        "Explore documents and relationships indexed in your knowledge graph.",
    )

    status, data = api_get("/api/v1/graph/documents")

    if status != 200:
        st.error(data.get("detail", "Graph service could not be reached."))
        return

    nodes = data.get("nodes", [])

    st.markdown("")

    a, b = st.columns(2)
    a.metric("Graph documents", len(nodes))
    b.metric(
        "Indexed chunks",
        sum(int(node.get("chunk_count", 0) or 0) for node in nodes),
    )

    st.markdown("")

    if not nodes:
        st.info("No documents are currently available in the graph.")
        return

    st.subheader("Interactive knowledge map")
    st.caption("Drag nodes or scroll to zoom. Hover over a node for details.")

    def _build_workspace_graph(net):
        org_label = current_user().get("organization_name") or "Workspace"
        net.add_node(
            "workspace_root",
            label=org_label,
            title=f"{org_label} ({len(nodes)} documents)",
            color="#0f172a",
            font={"color": "#ffffff", "size": 16},
            size=34,
        )
        for node in nodes:
            doc_id = node.get("id", "")
            fname = node.get("filename", "Document")
            chunks = int(node.get("chunk_count", 0) or 0)
            net.add_node(
                f"doc_{doc_id}",
                label=fname,
                title=f"{fname} | {chunks} chunk(s)",
                color="#2563eb",
                font={"color": "#1e293b", "size": 13},
                size=18 + min(chunks * 2, 18),
            )
            net.add_edge("workspace_root", f"doc_{doc_id}", label="CONTAINS", color="#cbd5e1")
        entities = node.get("entities") or []
        color_map = {"Organization": "#0d9488", "Person": "#7c3aed", "Policy": "#4f46e5", "Regulation": "#d97706", "Topic": "#10b981"}
        if entities:
            for ent in entities[:6]:
                ename = str(ent.get("name", "")).strip()
                etype = str(ent.get("type", "Topic")).strip()
                if not ename:
                    continue
                ent_id = f"ent_{ename.lower()}"
                net.add_node(
                    ent_id,
                    label=ename,
                    title=f"{etype}: {ename}",
                    color=color_map.get(etype, "#10b981"),
                    font={"color": "#1e293b", "size": 12},
                    size=16,
                )
                net.add_edge(f"doc_{doc_id}", ent_id, label="MENTIONS", color="#94a3b8")
        else:
            for c_idx in range(min(chunks, 5)):
                c_id = f"chunk_{doc_id}_{c_idx}"
                net.add_node(
                    c_id,
                    label=f"Chunk {c_idx}",
                    title=f"{fname} - Chunk {c_idx}",
                    color="#6366f1",
                    font={"color": "#475569", "size": 11},
                    size=11,
                )
                net.add_edge(f"doc_{doc_id}", c_id, label="HAS_CHUNK", color="#cbd5e1")
                

    if not _render_interactive_pyvis(_build_workspace_graph):
        dot_lines = ['digraph G {', '  rankdir=LR;', '  "Workspace" [shape=box, style=filled, fillcolor="#2563eb", fontcolor=white];']
        for node in nodes:
            fname = str(node.get("filename", "Document")).replace('"', "'")
            dot_lines.append(f'  "Workspace" -> "{fname}";')
        dot_lines.append('}')
        st.graphviz_chart("\n".join(dot_lines))

    st.markdown("")
    st.subheader("Indexed knowledge")

    for node in nodes:
        card_start()
        st.markdown(f"### ◈ {node.get('filename', 'Document')}")
        st.caption(f"Document ID: {node.get('id', '')}")
        st.caption(f"Knowledge chunks: {node.get('chunk_count', 0)}")
        if st.button("Explore document", key=f"graph_explore_{node.get('id')}"):
            st.session_state.selected_document = node.get("id")
            st.session_state.page = "Graph Explorer"
            st.rerun()
        card_end()
        st.markdown("")


def render_graph_explorer():

    document_id = st.session_state.get("selected_document")

    if not document_id:
        st.info("Choose a graph document to explore.")
        if st.button("Return to graph"):
            st.session_state.page = "Knowledge Graph"
            st.rerun()
        return

    if st.button("← Back to knowledge graph"):
        st.session_state.page = "Knowledge Graph"
        st.rerun()

    status, data = api_get(f"/api/v1/graph/explore/{document_id}")

    if status != 200 or not isinstance(data, dict):
        detail = data.get("detail", "Graph exploration is currently unavailable.") if isinstance(data, dict) else str(data)
        st.error(detail)
        return

    filename = data.get("filename", "Graph Explorer")
    page_header(filename, "Explore the document's interactive graph and indexed chunks.")

    chunks = data.get("chunks", [])
    st.metric("Chunks", len(chunks))

    if not chunks:
        st.info("No chunks are available.")
        return

    st.subheader("Document chunk graph")

    def _build_doc_graph(net):
        net.add_node(
            "doc_root",
            label=filename,
            title=f"{filename} ({len(chunks)} chunks)",
            color="#2563eb",
            font={"color": "#ffffff", "size": 15},
            size=32,
        )
        for chunk in chunks:
            idx = chunk.get("chunk_index", 0)
            preview = (chunk.get("text") or "")[:240].replace("\n", " ")
            c_node = f"chunk_{idx}"
            net.add_node(
                c_node,
                label=f"Chunk {idx}",
                title=preview,
                color="#6366f1",
                font={"color": "#1e293b", "size": 12},
                size=18,
            )
            net.add_edge("doc_root", c_node, label="HAS_CHUNK", color="#94a3b8")

    _render_interactive_pyvis(_build_doc_graph)

    st.markdown("")
    for chunk in chunks:
        card_start()
        st.markdown(f"**Chunk {chunk.get('chunk_index', 0)}**")
        st.write(chunk.get("text", ""))
        card_end()
        st.markdown("")
        


# Router addition:
#
# elif page == "Graph Explorer":
#     render_graph_explorer()

# ============================================================
# PART 11/20 — KNOWLEDGE DISCOVERY
# ============================================================

def render_discover():

    page_header(
        "Discover",
        "Explore information connected to your organization's knowledge.",
    )

    st.markdown("### Explore by knowledge")

    query = st.text_input(
        "Discovery search",
        placeholder="Explore a topic, project, concept or document...",
        key="discover_query",
    )

    if st.button("Explore knowledge", type="primary"):

        if query.strip():

            st.session_state.search_query = query.strip()
            st.session_state.page = "Search"
            st.rerun()

    st.divider()

    st.subheader("Knowledge exploration")

    col1, col2 = st.columns(2)

    with col1:
        card_start()
        st.markdown("### ◈ Connected knowledge")
        st.caption(
            "Explore indexed documents and relationships "
            "within the organization's knowledge graph."
        )
        if st.button("Open graph", key="discover_graph"):
            st.session_state.page = "Knowledge Graph"
            st.rerun()
        card_end()

    with col2:
        card_start()
        st.markdown("### ▤ Document collections")
        st.caption(
            "Browse the documents available to your workspace."
        )
        if st.button("Browse documents", key="discover_docs"):
            st.session_state.page = "Documents"
            st.rerun()
        card_end()

    st.subheader("Recently indexed knowledge")

    status, data = api_get("/api/v1/graph/documents")

    if status != 200:
        st.warning("Knowledge discovery data is unavailable.")
        return

    nodes = data.get("nodes", [])

    if not nodes:
        st.info("No indexed knowledge is available yet.")
        return

    for node in nodes[:10]:

        card_start()

        st.markdown(
            f"**{node.get('filename', 'Document')}**"
        )

        st.caption(
            f"{node.get('chunk_count', 0)} knowledge chunks"
        )

        if st.button(
            "Explore",
            key=f"discover_node_{node.get('id')}",
        ):
            st.session_state.selected_document = node.get("id")
            st.session_state.page = "Graph Explorer"
            st.rerun()

        card_end()
    
# ============================================================
# PART 12/20 — KNOWLEDGE SOURCES
# ============================================================

SUPPORTED_SOURCE_TYPES = [
    "Manual Upload",
    "Google Drive",
    "Microsoft SharePoint",
    "OneDrive",
    "Notion",
    "Slack",
    "Confluence",
    "Website",
    "Other",
]


def render_sources():
    page_header(
        "Knowledge Sources",
        "Connect external repositories, websites, and document uploads into your Knowledge Graph.",
    )

    if st.session_state.get("gdrive_sync_msg"):
        st.success(st.session_state.pop("gdrive_sync_msg"))
    if st.session_state.get("gdrive_sync_err"):
        st.error(st.session_state.pop("gdrive_sync_err"))

    s_conn, d_conn = api_get("/api/v1/connectors")
    connectors = (d_conn or {}).get("connectors", []) if s_conn == 200 and isinstance(d_conn, dict) else []
    active_count = sum(1 for c in connectors if c.get("status") == "data_received")

    c1, c2, c3 = st.columns(3)
    c1.metric("Live pipelines", 3)
    c2.metric("Active sources", active_count)
    c3.metric("Tenant isolation", "Enforced")

    st.divider()
    st.subheader("Active knowledge pipelines")

    with st.container(border=True):
        st.markdown("**Manual File Upload**")
        st.caption("Upload PDF, DOCX, TXT, or CSV files directly into Supabase and Neo4j.")
        if st.button("Upload documents", key="source_upload"):
            st.session_state.page = "Documents"
            st.rerun()

    with st.container(border=True):
        st.markdown("**Google Drive**")
        st.caption("Connect your Google account to import Google Docs, PDFs, Word, and TXT files automatically.")
        if st.button("Connect Google Drive", type="primary", key="source_gdrive_btn"):
            g_status, g_data = api_get("/api/v1/connectors/google-drive/auth-url?redirect_uri=https://enterprise-ke-hqrlscaknjikcwz5kpndrt.streamlit.app")
            if g_status == 200 and isinstance(g_data, dict) and g_data.get("auth_url"):
                st.link_button("Continue to Google Drive", g_data["auth_url"])
            else:
                st.error((g_data or {}).get("detail", "Could not start Google Drive connection.") if isinstance(g_data, dict) else "Could not start Google Drive connection.")

    with st.container(border=True):
        st.markdown("**Website URL**")
        st.caption("Fetch and index any public webpage or policy URL straight into your Knowledge Graph.")
        site_url = st.text_input("Public webpage URL", placeholder="https://example.com/policy", key="source_website_url")
        if st.button("Index Website", key="source_website_btn"):
            if site_url.strip():
                with st.spinner("Fetching and indexing webpage..."):
                    w_status, w_data = api_post("/api/v1/connectors/website/ingest", {"url": site_url.strip()})
                if w_status == 200 and isinstance(w_data, dict):
                    st.success(f"Indexed webpage ({w_data.get('chunks_indexed', 0)} chunks).")
                else:
                    st.error((w_data or {}).get("detail", "Website indexing failed.") if isinstance(w_data, dict) else "Website indexing failed.")

    with st.container(border=True):
        st.markdown("**Direct Text & API Ingestion**")
        st.caption("Ingest structured text or notes from Notion, Slack, Confluence, or internal systems.")
        if st.button("Open Ingestion", key="source_open_ingest"):
            st.session_state.page = "Ingestion"
            st.rerun()
            
        
# ============================================================
# PART 13/20 — CONTENT INGESTION
# ============================================================

def render_connector_ingestion():

    page_header(
        "Content Ingestion",
        "Bring external knowledge into your GraphRAG workspace.",
    )

    st.info(
        "This interface uses the backend's generic connector "
        "ingestion endpoint. It submits content supplied here; "
        "it does not automatically connect to external accounts."
    )

    with st.form("connector_ingest_form"):

        source_name = st.selectbox(
            "Source",
            SUPPORTED_SOURCE_TYPES,
        )

        content_title = st.text_input(
            "Content title",
            placeholder="Document or content title",
        )

        source_reference = st.text_input(
            "Source reference",
            placeholder="Optional URL or external reference",
        )

        content = st.text_area(
            "Content",
            height=300,
            placeholder="Paste the knowledge content to ingest...",
        )

        submitted = st.form_submit_button(
            "Submit knowledge",
            type="primary",
        )

        if submitted:

            if not content_title.strip() or not content.strip():

                st.warning(
                    "A title and content are required."
                )

            else:

                payload = {
                    "source": source_name,
                    "title": content_title.strip(),
                    "content": content.strip(),
                    "reference": source_reference.strip(),
                }

                with st.spinner("Submitting content..."):

                    status, result = api_post(
                        "/api/v1/connectors/ingest",
                        payload,
                    )

                if status in (200, 201, 202):

                    st.success("Content submitted.")

                    st.json(result)

                else:

                    st.error(
                        result.get(
                            "detail",
                            "Content ingestion failed."
                        )
                    )
                    
# ============================================================
# PART 14/20 — SPACES
# ============================================================

def render_spaces():

    page_header(
        "Spaces",
        "Organize knowledge around projects, teams and topics.",
    )

    st.info(
        "Spaces interface established. Persistent spaces, "
        "membership, and document assignment require a Spaces "
        "backend model and API."
    )

    st.subheader("Create a knowledge space")

    with st.form("create_space_form"):

        space_name = st.text_input(
            "Space name",
            placeholder="Research, Product, Operations...",
        )

        description = st.text_area(
            "Description",
            placeholder="What knowledge belongs in this space?",
        )

        visibility = st.selectbox(
            "Visibility",
            ["Organization", "Private"],
        )

        submit = st.form_submit_button(
            "Prepare space",
            type="primary",
        )

        if submit:

            if not space_name.strip():

                st.warning("Enter a space name.")

            else:

                st.warning(
                    "Space information was entered, but it is "
                    "not saved yet because the backend Spaces "
                    "API is not implemented."
                )

                st.write({
                    "name": space_name.strip(),
                    "description": description.strip(),
                    "visibility": visibility,
                })

    st.divider()

    st.subheader("Organize knowledge")

    c1, c2 = st.columns(2)

    with c1:

        card_start()

        st.markdown("### Projects")

        st.caption(
            "Group documents and knowledge by project."
        )

        if st.button("Open documents", key="spaces_project_docs"):
            st.session_state.page = "Documents"
            st.rerun()

        card_end()

    with c2:

        card_start()

        st.markdown("### Departments")

        st.caption(
            "Organize knowledge around organizational departments."
        )

        if st.button("Explore teams", key="spaces_teams"):
            st.session_state.page = "Teams"
            st.rerun()

        card_end()
        
# ============================================================
# PART 15/20 — PEOPLE
# ============================================================

def render_people():

    page_header(
        "People",
        "Explore the people in your knowledge workspace.",
    )

    status, data = api_get("/api/v1/team")

    if status != 200:

        st.error(
            data.get(
                "detail",
                "Unable to retrieve organization members."
            )
        )

        return

    members = data if isinstance(data, list) else data.get(
        "members",
        data.get("users", []),
    )

    st.markdown(
        f"**{len(members)} members**"
    )

    search = st.text_input(
        "Find people",
        placeholder="Search by name or email...",
        key="people_search",
    )

    filtered = []

    for member in members:

        name = member.get("full_name", "")
        email = member.get("email", "")

        searchable = f"{name} {email}".lower()

        if search.lower() in searchable:
            filtered.append(member)

    if not filtered:

        st.info("No matching members found.")

        return

    for member in filtered:

        card_start()

        name = member.get("full_name", "Member")
        email = member.get("email", "")
        role = member.get("role", "Member")

        st.markdown(f"### {name}")

        st.caption(email)

        st.markdown(
            f'<span class="eg-pill">{role}</span>',
            unsafe_allow_html=True,
        )

        card_end()

        st.markdown("")
        
# ============================================================
# PART 16/20 — TEAMS
# ============================================================

def render_teams():

    page_header(
        "Teams",
        "Understand the people working across your organization.",
    )

    status, data = api_get("/api/v1/team")

    if status != 200:

        st.error(
            data.get(
                "detail",
                "Team information is unavailable."
            )
        )

        return

    members = data if isinstance(data, list) else data.get(
        "members",
        data.get("users", []),
    )
        # --------------------------------------------------------
    # Invite new team members
    # --------------------------------------------------------
    st.subheader("Invite team members")

    with st.form("team_invitation_form"):
        invite_email = st.text_input(
            "Work email address",
            placeholder="colleague@company.com",
        )

        invite_role = st.selectbox(
            "Role",
            ["member", "viewer"],
            format_func=lambda role: (
                "Member" if role == "member" else "Viewer"
            ),
        )

        invite_submitted = st.form_submit_button(
            "Create invitation",
            type="primary",
            use_container_width=True,
        )

    if invite_submitted:
        if not invite_email.strip():
            st.warning("Enter an email address.")
        else:
            invite_status, invite_data = api_post(
                "/api/v1/team/invitations",
                {
                    "email": invite_email.strip().lower(),
                    "role": invite_role,
                },
            )

            if invite_status in (200, 201):
                st.success("Invitation created successfully.")

                invitation_token = invite_data.get(
                    "invitation_token"
                )

                if invitation_token:
                    st.code(
                        invitation_token,
                        language="text",
                    )
                    st.caption(
                        "Copy and securely share this invitation "
                        "token with the invited person."
                    )

                st.caption(
                    f"Expires: {invite_data.get('expires_at', 'Not provided')}"
                )

                if invite_data.get("email_delivery") == "not_configured":
                    st.info(
                        "Automatic email delivery is not configured. "
                        "The invitation token must be shared manually."
                    )

            else:
                st.error(
                    invite_data.get(
                        "detail",
                        "Invitation could not be created.",
                    )
                )

    st.divider()

    if not members:

        st.info("No team members have been returned.")

        return

    roles = {}

    for member in members:

        role = member.get("role", "Member")

        roles[role] = roles.get(role, 0) + 1

    st.subheader("Organization overview")

    c1, c2 = st.columns(2)

    c1.metric("Members", len(members))

    c2.metric("Roles", len(roles))

    st.divider()

    st.subheader("Organization roles")

    for role, count in roles.items():

        card_start()

        st.markdown(f"**{role}**")

        st.caption(f"{count} member(s)")

        card_end()

    st.divider()

    st.subheader("Team members")

    for member in members:

        card_start()

        st.markdown(
            f"**{member.get('full_name', 'Member')}**"
        )

        st.caption(
            member.get("email", "")
        )

        card_end()
        
# ============================================================
# PART 17/20 — ACTIVITY
# ============================================================

def render_activity():

    page_header(
        "Activity",
        "Review activity and recorded events in your workspace.",
    )

    status, data = api_get(
        "/api/v1/audit"
    )

    if status != 200:

        st.warning(
            "Audit information could not be loaded. "
            "Check the audit endpoint available in your backend."
        )

        return

    events = data if isinstance(data, list) else data.get(
        "events",
        data.get("items", []),
    )

    st.markdown(
        f"**{len(events)} returned events**"
    )

    if not events:

        st.info("No activity records were returned.")

        return

    for event in events:

        card_start()

        action = event.get(
            "action",
            event.get("event_type", "Activity"),
        )

        st.markdown(f"### {action}")

        actor = event.get(
            "user_id",
            event.get("actor", "Unknown user"),
        )

        st.caption(f"Actor: {actor}")

        created = event.get(
            "created_at",
            event.get("timestamp", ""),
        )

        if created:
            st.caption(f"Time: {created}")

        details = event.get("details")

        if details:
            st.write(details)

        card_end()

        st.markdown("")
        
# ============================================================
# PART 18/20 — ADMINISTRATION
# ============================================================

def render_settings():

    page_header(
        "Workspace Settings",
        "Organization identity and workspace configuration.",
    )

    user = current_user()

    tab_general, tab_security, tab_admin = st.tabs([
        "General",
        "Security",
        "Administration",
    ])

    with tab_general:

        st.subheader("Workspace information")

        st.text_input(
            "Organization",
            value=user.get("organization_name", ""),
            disabled=True,
        )

        st.text_input(
            "Organization ID",
            value=organization_id(),
            disabled=True,
        )

        st.text_input(
            "Account name",
            value=user.get("full_name", ""),
            disabled=True,
        )

        st.text_input(
            "Account email",
            value=user.get("email", ""),
            disabled=True,
        )

        st.info(
            "Organization profile editing will require "
            "a dedicated backend settings API."
        )

    with tab_security:

        st.subheader("Security")

        st.markdown("""
        - Authentication is handled by the backend.
        - Requests use the bearer access token.
        - Organization-level access must be enforced server-side.
        - Permission changes must be validated by the backend.
        """)

        st.warning(
            "This frontend is not a replacement for server-side "
            "authorization, access control or security validation."
        )

    with tab_admin:

        st.subheader("Administration")

        st.write(
            "Administrative capabilities depend on the permissions "
            "and APIs provided by the backend."
        )

        if st.button(
            "Manage team",
            type="primary",
        ):
            st.session_state.page = "Teams"
            st.rerun()

        if st.button("Review activity"):
            st.session_state.page = "Activity"
            st.rerun()

        if st.button("Review knowledge sources"):
            st.session_state.page = "Sources"
            st.rerun()


# ============================================================
# PART 19/20 — SUBSCRIPTION & USAGE
# ============================================================

def render_billing():

    page_header(
        "Subscription & Usage",
        "Review your organization's plan and subscription information.",
    )

    status, data = api_get(
        "/api/v1/subscription"
    )

    if status != 200:

        st.warning(
            "Subscription information is not available "
            "through this endpoint."
        )

        st.caption(
            "Verify the subscription route in the running backend."
        )

        return

    subscription = data.get(
        "subscription",
        data,
    )

    plan = subscription.get(
        "plan",
        "Unknown",
    )

    state = subscription.get(
        "status",
        "Unknown",
    )

    st.subheader("Current plan")

    c1, c2, c3 = st.columns(3)

    c1.metric("Plan", str(plan).title())

    c2.metric("Status", str(state).title())

    c3.metric(
        "Organization",
        organization_id() or "—",
    )

    st.divider()

    st.subheader("Subscription details")

    for key, value in subscription.items():

        if isinstance(value, (str, int, float, bool)):

            st.write(
                f"**{key.replace('_', ' ').title()}**: {value}"
            )

    st.divider()

    st.subheader("Billing capabilities")

    st.info("""
    Subscription records can be displayed by this application.

    Real payment processing, provider verification, invoicing,
    plan upgrades, usage metering and payment security require
    correctly implemented and tested billing services.
    """)


# Billing will be added as a page in Part 20.

# ============================================================
# PART 20/20 — FINAL APPLICATION ASSEMBLY
# ============================================================

# Update navigation to include all frontend modules.

PRODUCT_NAVIGATION = {
    "KNOWLEDGE": [
        ("Home", "⌂"),
        ("Search", "⌕"),
        ("Assistant", "✧"),
        ("Discover", "◉"),
    ],
    "CONTENT": [
        ("Documents", "▤"),
        ("Document Viewer", "▣"),
        ("Knowledge Graph", "◈"),
        ("Graph Explorer", "⌘"),
        ("Spaces", "▧"),
    ],
    "ORGANIZATION": [
        ("People", "♙"),
        ("Teams", "♧"),
    ],
    "SOURCES": [
        ("Sources", "⇄"),
        ("Ingestion", "↥"),
    ],
    "MANAGEMENT": [
        ("Activity", "◷"),
        ("Settings", "⚙"),
        ("Billing", "$"),
    ],
}


# ------------------------------------------------------------
# FINAL APPLICATION ROUTER
# ------------------------------------------------------------

def run_application():

    render_workspace_shell()

    page = st.session_state.page

    if page == "Home":

        render_home()

    elif page == "Search":

        render_search()

    elif page == "Assistant":

        render_assistant()

    elif page == "Discover":

        render_discover()

    elif page == "Documents":

        render_documents()

    elif page == "Document Viewer":

        render_document_viewer()

    elif page == "Knowledge Graph":

        render_knowledge_graph()

    elif page == "Graph Explorer":

        render_graph_explorer()

    elif page == "Spaces":

        render_spaces()

    elif page == "People":

        render_people()

    elif page == "Teams":

        render_teams()

    elif page == "Sources":

        render_sources()

    elif page == "Ingestion":

        render_connector_ingestion()

    elif page == "Activity":

        render_activity()

    elif page == "Settings":

        render_settings()

    elif page == "Billing":

        render_billing()

    else:

        st.session_state.page = "Home"

        st.rerun()


# ------------------------------------------------------------
# FINAL ENTRY POINT
# THIS MUST BE THE LAST EXECUTABLE SECTION IN app.py
# ------------------------------------------------------------


    # ============================================================
# PART 21 — COLLABORATION WORKSPACE
# ============================================================

def render_collaboration():
    page_header(
        "Collaboration",
        "Work together around organizational knowledge."
    )

    st.subheader("Shared workspace")

    tab1, tab2, tab3 = st.tabs([
        "Shared knowledge",
        "Team collaboration",
        "Recent activity"
    ])

    with tab1:
        st.info(
            "Shared knowledge will display content shared "
            "across your organization once connected."
        )

    with tab2:
        st.info(
            "Team collaboration requires workspace and "
            "collaboration APIs from the backend."
        )

    with tab3:
        st.info(
            "Recent collaboration events will appear here "
            "when activity data is available."
        )
        # ============================================================
# PART 22 — WORKSPACE PERMISSIONS
# ============================================================

def render_permissions():
    page_header(
        "Permissions",
        "Manage access to organizational knowledge."
    )

    st.subheader("Access management")

    tab1, tab2, tab3 = st.tabs([
        "Members",
        "Roles",
        "Access policies"
    ])

    with tab1:
        st.write("Workspace membership")
        st.info(
            "Membership management requires verified "
            "organization membership APIs."
        )

    with tab2:
        st.write("Role configuration")
        st.info(
            "Role editing will be connected to the backend "
            "role and permission system."
        )

    with tab3:
        st.write("Knowledge access policies")
        st.info(
            "Access policies will be displayed and managed "
            "when policy APIs are implemented."
        )
        # ============================================================
# PART 23 — KNOWLEDGE SPACES EXPERIENCE
# ============================================================

def render_spaces_workspace():
    page_header(
        "Knowledge Spaces",
        "Organize knowledge into focused workspaces."
    )

    search = st.text_input(
        "Find a space",
        placeholder="Search knowledge spaces..."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("My spaces")

    with col2:
        st.subheader("Shared spaces")

    st.info(
        "Space creation, membership, document organization, "
        "and sharing require a persistent Spaces API. "
        "The current backend connection has not been verified "
        "for these operations."
    )

    with st.expander("Create a knowledge space"):
        space_name = st.text_input(
            "Space name",
            key="new_space_name_23"
        )

        description = st.text_area(
            "Description",
            key="new_space_description_23"
        )

        visibility = st.selectbox(
            "Visibility",
            ["Private", "Organization", "Selected members"]
        )

        st.button(
            "Create space",
            disabled=True,
            help="Requires Spaces backend implementation."
        )
        # ============================================================
# PART 24 — PEOPLE AND KNOWLEDGE PROFILES
# ============================================================

def render_people_workspace():
    page_header(
        "People",
        "Find people and understand organizational expertise."
    )

    search = st.text_input(
        "Search people",
        placeholder="Name, team, or expertise..."
    )

    try:
        response = api_get("/api/v1/team")

        if response and response.get("success"):
            data = response.get("data", [])

            if isinstance(data, dict):
                data = data.get(
                    "members",
                    data.get("users", [])
                )

            if data:
                for person in data:
                    name = person.get(
                        "full_name",
                        "Unnamed member"
                    )
                    email = person.get("email", "")
                    role = person.get("role", "Member")

                    if search and search.lower() not in (
                        name + " " + email + " " + role
                    ).lower():
                        continue

                    with st.container(border=True):
                        st.markdown(f"### {name}")
                        st.write(email)
                        st.caption(role)
            else:
                st.info("No people records returned.")

        else:
            st.warning(
                "People data is not currently available."
            )

    except Exception:
        st.warning(
            "Unable to retrieve people data from the backend."
        )

    st.caption(
        "Expertise profiles and knowledge contribution "
        "mapping require additional backend capabilities."
    )
    # ============================================================
# PART 25 — TEAM WORKSPACES
# ============================================================

def render_team_workspaces():
    page_header(
        "Team Workspaces",
        "Explore organizational teams and their knowledge."
    )

    try:
        response = api_get("/api/v1/team")

        if response and response.get("success"):
            data = response.get("data", [])

            if isinstance(data, dict):
                data = data.get(
                    "members",
                    data.get("users", [])
                )

            if data:
                st.subheader("Organization members")

                for member in data:
                    name = member.get(
                        "full_name",
                        "Member"
                    )
                    role = member.get("role", "Member")
                    email = member.get("email", "")

                    with st.container(border=True):
                        st.markdown(f"**{name}**")
                        st.caption(
                            f"{role} · {email}"
                        )
            else:
                st.info("No team data available.")

        else:
            st.warning(
                "Team endpoint did not return usable data."
            )

    except Exception:
        st.warning(
            "Team information is currently unavailable."
        )

    st.info(
        "Team creation, team membership, team-owned spaces, "
        "and team knowledge permissions require dedicated "
        "backend support."
    )
    # ============================================================
# PART 26 — ACTIVITY INTELLIGENCE
# ============================================================

def render_activity_workspace():
    page_header(
        "Activity",
        "Review activity across your knowledge workspace."
    )

    col1, col2 = st.columns(2)

    with col1:
        event_filter = st.selectbox(
            "Activity type",
            [
                "All events",
                "Search",
                "Document activity",
                "Authentication",
                "Organization events"
            ]
        )

    with col2:
        search = st.text_input(
            "Filter activity",
            placeholder="Search event details..."
        )

    try:
        response = api_get("/api/v1/audit")

        if response and response.get("success"):
            events = response.get("data", [])

            if isinstance(events, dict):
                events = events.get(
                    "events",
                    events.get("items", [])
                )

            if events:
                for event in events:
                    action = event.get(
                        "action",
                        event.get(
                            "event_type",
                            "Activity"
                        )
                    )

                    details = event.get("details", "")
                    actor = event.get(
                        "user_id",
                        event.get("actor", "Unknown")
                    )
                    timestamp = event.get(
                        "created_at",
                        event.get("timestamp", "")
                    )

                    text = (
                        f"{action} {details} {actor}"
                    )

                    if search and search.lower() not in (
                        text.lower()
                    ):
                        continue

                    with st.container(border=True):
                        st.markdown(f"**{action}**")
                        st.write(details)
                        st.caption(
                            f"{actor} · {timestamp}"
                        )
            else:
                st.info("No activity records available.")

        else:
            st.info(
                "The audit endpoint did not return activity."
            )

    except Exception:
        st.info(
            "Activity information is currently unavailable."
        )
        # ============================================================
# PART 27 — WORKFLOW CENTER
# ============================================================

def render_workflows():
    page_header(
        "Workflows",
        "Manage knowledge-driven processes."
    )

    tab1, tab2, tab3 = st.tabs([
        "My workflows",
        "Templates",
        "Execution history"
    ])

    with tab1:
        st.subheader("My workflows")

        st.info(
            "Your organization's configured workflows will "
            "appear here once workflow APIs are available."
        )

    with tab2:
        st.subheader("Workflow templates")

        templates = [
            "Document review",
            "Knowledge approval",
            "Research request",
            "Information onboarding",
            "Content verification"
        ]

        for template in templates:
            with st.container(border=True):
                st.write(template)
                st.caption(
                    "Template interface concept — "
                    "not an active workflow."
                )

    with tab3:
        st.subheader("Execution history")

        st.info(
            "Workflow execution history requires a workflow "
            "engine and backend event persistence."
        )

    st.button(
        "Create workflow",
        disabled=True,
        help="Workflow creation is not connected yet."
    )
    # ============================================================
# PART 28 — ENTERPRISE ANALYTICS
# ============================================================

def render_analytics():
    page_header(
        "Analytics",
        "Understand knowledge usage and organizational discovery."
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "Overview",
        "Search analytics",
        "Knowledge analytics",
        "Engagement"
    ])

    with tab1:
        st.subheader("Workspace overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Search volume", "—")
        col2.metric("Knowledge coverage", "—")
        col3.metric("Engagement", "—")
        col4.metric("Content growth", "—")

        st.caption(
            "Metrics will populate only when supported "
            "analytics data is available."
        )

    with tab2:
        st.subheader("Search analytics")

        st.info(
            "Search frequency, unanswered queries, popular "
            "queries, and search quality require analytics "
            "events from the backend."
        )

    with tab3:
        st.subheader("Knowledge analytics")

        st.info(
            "Knowledge coverage, source distribution, "
            "document freshness, and graph connectivity "
            "require additional aggregation APIs."
        )

    with tab4:
        st.subheader("Engagement analytics")

        st.info(
            "Engagement analytics require reliable usage "
            "events and organization-level aggregation."
        )
        # ============================================================
# PART 29 — NOTIFICATIONS CENTER
# ============================================================

def render_notifications():
    page_header(
        "Notifications",
        "Stay informed about important knowledge activity."
    )

    tab1, tab2 = st.tabs([
        "All notifications",
        "Preferences"
    ])

    with tab1:
        st.subheader("Your notifications")

        st.info(
            "Notifications will appear here after the "
            "notification backend is connected."
        )

        st.button(
            "Mark all as read",
            disabled=True,
            help="Requires notification persistence."
        )

    with tab2:
        st.subheader("Notification preferences")

        st.checkbox(
            "Knowledge updates",
            disabled=True
        )

        st.checkbox(
            "Shared documents",
            disabled=True
        )

        st.checkbox(
            "Team activity",
            disabled=True
        )

        st.checkbox(
            "Workflow updates",
            disabled=True
        )

        st.checkbox(
            "System announcements",
            disabled=True
        )

        st.button(
            "Save preferences",
            disabled=True,
            help="Notification preferences API is not connected."
        )
        # ============================================================
# PART 30 — ENTERPRISE COMMAND CENTER
# ============================================================

def render_command_center():
    page_header(
        "Command Center",
        "Navigate and manage your enterprise knowledge workspace."
    )

    st.subheader("Workspace navigation")

    shortcuts = [
        ("Search", "Search"),
        ("Assistant", "Assistant"),
        ("Documents", "Documents"),
        ("Knowledge Graph", "Knowledge Graph"),
        ("Discover", "Discover"),
        ("Sources", "Sources"),
        ("Spaces", "Spaces"),
        ("People", "People"),
        ("Teams", "Teams"),
        ("Activity", "Activity"),
        ("Analytics", "Analytics"),
        ("Workflows", "Workflows"),
        ("Notifications", "Notifications"),
        ("Permissions", "Permissions"),
        ("Collaboration", "Collaboration"),
    ]

    cols = st.columns(3)

    for index, (label, destination) in enumerate(shortcuts):
        with cols[index % 3]:
            if st.button(
                label,
                key=f"command_{index}",
                use_container_width=True
            ):
                st.session_state["page"] = destination
                st.rerun()

    st.divider()

    st.subheader("Enterprise workspace status")

    st.info(
        "This command center provides navigation into the "
        "product. Actual workspace health, connector status, "
        "analytics, and workflow execution will be populated "
        "through verified backend integrations."
    )
        # ============================================================
# PART 31 — ENTERPRISE ADMINISTRATION
# ============================================================

def render_enterprise_admin():
    page_header(
        "Enterprise Administration",
        "Manage your enterprise knowledge environment."
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "Overview",
        "Workspace",
        "Members",
        "Governance"
    ])

    with tab1:
        st.subheader("Administration overview")

        c1, c2, c3 = st.columns(3)
        c1.metric("Organization", "Configured")
        c2.metric("Workspace", "Active")
        c3.metric("Administration", "Centralized")

        st.info(
            "Organization metrics will appear when verified "
            "administrative APIs are connected."
        )

    with tab2:
        st.subheader("Workspace management")

        st.text_input(
            "Workspace name",
            disabled=True,
            key="admin_workspace_name_31"
        )

        st.text_area(
            "Workspace description",
            disabled=True,
            key="admin_workspace_desc_31"
        )

        st.caption(
            "Workspace editing requires verified backend "
            "administration endpoints."
        )

    with tab3:
        st.subheader("Member administration")

        st.info(
            "Member invitations, role changes, deactivation, "
            "and access management must be connected to "
            "verified backend operations."
        )

    with tab4:
        st.subheader("Governance")

        governance_items = [
            "Knowledge access governance",
            "Content ownership",
            "Retention policies",
            "Workspace policies",
            "Organizational controls"
        ]

        for item in governance_items:
            st.write(f"• {item}")

        st.caption(
            "Policy controls are interface components only "
            "until the corresponding backend APIs exist."
    )
        # ============================================================
# PART 32 — SECURITY CENTER
# ============================================================

def render_security_center():
    page_header(
        "Security Center",
        "Security, access, and protection of enterprise knowledge."
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "Overview",
        "Authentication",
        "Access control",
        "Security events"
    ])

    with tab1:
        st.subheader("Security overview")

        c1, c2, c3 = st.columns(3)

        c1.metric("Authentication", "API dependent")
        c2.metric("Access control", "API dependent")
        c3.metric("Security monitoring", "API dependent")

        st.info(
            "Security status must be derived from actual "
            "backend configuration, not frontend assumptions."
        )

    with tab2:
        st.subheader("Authentication controls")

        st.write("Authentication configuration")
        st.write("Password policy")
        st.write("Session management")
        st.write("Identity provider integration")

        st.caption(
            "These settings require backend security "
            "configuration and appropriate administrator access."
        )

    with tab3:
        st.subheader("Access controls")

        st.write("Role-based access")
        st.write("Organization membership")
        st.write("Document-level permissions")
        st.write("Access enforcement")

        st.info(
            "The interface does not itself enforce "
            "authorization. Access must be enforced by "
            "the backend on every protected request."
        )

    with tab4:
        st.subheader("Security events")

        st.info(
            "Security event records require a backend "
            "security and audit event source."
        )
        # ============================================================
# PART 33 — ORGANIZATION PROFILE
# ============================================================

def render_organization_profile():
    page_header(
        "Organization",
        "Organization identity and workspace information."
    )

    user = current_user() or {}

    org_id = organization_id()

    tab1, tab2, tab3 = st.tabs([
        "Profile",
        "Structure",
        "Configuration"
    ])

    with tab1:
        st.subheader("Organization profile")

        st.text_input(
            "Organization identifier",
            value=str(org_id or ""),
            disabled=True,
            key="org_id_profile_33"
        )

        st.text_input(
            "Current account",
            value=str(
                user.get("email", "")
            ),
            disabled=True,
            key="org_account_profile_33"
        )

        st.info(
            "Organization name, logo, industry, and "
            "organization profile editing require verified "
            "organization APIs."
        )

    with tab2:
        st.subheader("Organization structure")

        structure = [
            "Organization",
            "Departments",
            "Teams",
            "Workspaces",
            "Members"
        ]

        for item in structure:
            st.write(f"• {item}")

        st.caption(
            "This describes the organizational structure "
            "available for future connected management."
        )

    with tab3:
        st.subheader("Organization configuration")

        st.write("Organization-wide preferences")
        st.write("Workspace defaults")
        st.write("Organizational settings")

        st.warning(
            "Configuration changes are not enabled in "
            "this interface until their APIs are verified."
    )
        # ============================================================
# PART 34 — ADVANCED SEARCH WORKSPACE
# ============================================================

def render_advanced_search():
    page_header(
        "Advanced Search",
        "Refine knowledge discovery using search criteria."
    )

    query = st.text_input(
        "Search knowledge",
        placeholder="Enter your search query...",
        key="advanced_search_query_34"
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        source_filter = st.selectbox(
            "Source",
            [
                "All sources",
                "Documents",
                "Manual uploads",
                "Connector content"
            ],
            key="advanced_source_34"
        )

    with col2:
        sort_order = st.selectbox(
            "Sort results",
            [
                "Relevance",
                "Newest",
                "Oldest"
            ],
            key="advanced_sort_34"
        )

    with col3:
        result_limit = st.selectbox(
            "Results",
            [10, 20, 50],
            index=1,
            key="advanced_limit_34"
        )

    if st.button(
        "Search",
        type="primary",
        use_container_width=True,
        key="advanced_search_submit_34"
    ):
        if not query.strip():
            st.warning("Enter a search query first.")
        else:
            payload = {
                "query": query.strip(),
                "limit": result_limit
            }

            try:
                response = api_post(
                    "/api/v1/search",
                    payload
                )

                st.session_state[
                    "advanced_search_results_34"
                ] = response

                st.session_state[
                    "advanced_search_last_query_34"
                ] = query

            except Exception as exc:
                st.error(
                    f"Search request failed: {exc}"
                )

    results = st.session_state.get(
        "advanced_search_results_34"
    )

    if results:
        st.divider()
        st.subheader("Results")

        if isinstance(results, dict):
            data = results.get("data", results)

            if isinstance(data, dict):
                result_items = data.get(
                    "results",
                    data.get("items", [])
                )
            elif isinstance(data, list):
                result_items = data
            else:
                result_items = []

            if result_items:
                for item in result_items:
                    title = item.get(
                        "filename",
                        item.get("title", "Untitled")
                    )

                    snippet = item.get(
                        "snippet",
                        item.get("content", "")
                    )

                    source = item.get(
                        "source",
                        "Unknown source"
                    )

                    with st.container(border=True):
                        st.markdown(f"**{title}**")
                        st.caption(source)
                        st.write(snippet)

            else:
                st.info(
                    "The API response contained no result items."
                )

        else:
            st.info(
                "The search response format was unexpected."
            )

    st.caption(
        "Advanced source filtering and sorting are visual "
        "controls here. They will only affect server-side "
        "search when supported by the API."
    )
      # ============================================================
# PART 35 — PERSONAL KNOWLEDGE SHORTCUTS
# ============================================================

def render_personal_shortcuts():
    page_header(
        "Personal Shortcuts",
        "Quick access to frequently used knowledge areas."
    )

    shortcut_options = [
        "Search",
        "Assistant",
        "Documents",
        "Knowledge Graph",
        "Discover",
        "Spaces",
        "People",
        "Sources",
        "Activity"
    ]

    selected = st.multiselect(
        "Choose your shortcuts",
        shortcut_options,
        default=[
            "Search",
            "Assistant",
            "Documents",
            "Knowledge Graph"
        ],
        key="personal_shortcuts_35"
    )

    st.subheader("Your shortcuts")

    if selected:
        cols = st.columns(2)

        for index, item in enumerate(selected):
            with cols[index % 2]:
                if st.button(
                    item,
                    use_container_width=True,
                    key=f"shortcut_35_{index}"
                ):
                    st.session_state["page"] = item
                    st.rerun()
    else:
        st.info("Select shortcuts above to display them.")

    st.caption(
        "Shortcuts are currently session-level selections. "
        "Persistent personal preferences require a backend "
        "or user-preference storage API."
    )
    # ============================================================
# PART 36 — USER EXPERIENCE PREFERENCES
# ============================================================

def render_experience_preferences():
    page_header(
        "Experience Preferences",
        "Configure your personal workspace experience."
    )

    tab1, tab2, tab3 = st.tabs([
        "Interface",
        "Search",
        "Workspace"
    ])

    with tab1:
        st.subheader("Interface preferences")

        compact_mode = st.checkbox(
            "Compact interface",
            key="pref_compact_36"
        )

        show_timestamps = st.checkbox(
            "Show timestamps",
            value=True,
            key="pref_timestamps_36"
        )

        show_descriptions = st.checkbox(
            "Show page descriptions",
            value=True,
            key="pref_descriptions_36"
        )

    with tab2:
        st.subheader("Search preferences")

        default_search_limit = st.selectbox(
            "Default search result count",
            [10, 20, 50],
            index=1,
            key="pref_search_limit_36"
        )

        search_in_content = st.checkbox(
            "Include content snippets",
            value=True,
            key="pref_search_snippets_36"
        )

    with tab3:
        st.subheader("Workspace preferences")

        preferred_start_page = st.selectbox(
            "Preferred starting page",
            [
                "Home",
                "Search",
                "Assistant",
                "Documents",
                "Discover"
            ],
            key="pref_start_page_36"
        )

    st.divider()

    st.write("Current session preferences")

    st.json({
        "compact_mode": compact_mode,
        "show_timestamps": show_timestamps,
        "show_descriptions": show_descriptions,
        "default_search_limit": default_search_limit,
        "search_snippets": search_in_content,
        "starting_page": preferred_start_page
    })

    st.caption(
        "These preferences are currently stored in the "
        "Streamlit session, not permanently in your account."
    )
    # ============================================================
# PART 37 — WORKSPACE HEALTH
# ============================================================

def render_workspace_health():
    page_header(
        "Workspace Health",
        "Review the availability of connected workspace services."
    )

    if st.button(
        "Refresh status",
        key="refresh_health_37"
    ):
        st.session_state["health_refresh_37"] = True

    try:
        health = api_health()

        if health:
            st.success("Health endpoint returned a response.")

            st.json(health)

        else:
            st.warning(
                "The backend health endpoint returned no "
                "usable status information."
            )

    except Exception as exc:
        st.error(
            "Unable to reach the backend health endpoint."
        )
        st.caption(str(exc))

    st.divider()

    st.subheader("Service components")

    components = [
        ("Application", "Backend health endpoint"),
        ("Authentication", "Authentication API"),
        ("Search", "Search API"),
        ("Document storage", "Document API"),
        ("Knowledge graph", "Graph API"),
        ("Connectors", "Connector API"),
    ]

    for name, description in components:
        with st.container(border=True):
            st.markdown(f"**{name}**")
            st.caption(description)

    st.info(
        "The component list is informational. Individual "
        "services are not independently verified unless "
        "their health checks are implemented."
    )
    # ============================================================
# PART 38 — INTEGRATION CATALOG
# ============================================================

def render_integration_catalog():
    page_header(
        "Integration Catalog",
        "Explore enterprise systems that can connect to knowledge."
    )

    integrations = [
        {
            "name": "Google Drive",
            "category": "File storage",
            "description": "Documents and shared drive knowledge."
        },
        {
            "name": "Microsoft SharePoint",
            "category": "Enterprise content",
            "description": "Sites, libraries, and organization content."
        },
        {
            "name": "Microsoft OneDrive",
            "category": "File storage",
            "description": "Personal and shared documents."
        },
        {
            "name": "Slack",
            "category": "Communication",
            "description": "Conversation and team knowledge."
        },
        {
            "name": "Notion",
            "category": "Knowledge management",
            "description": "Pages and organized knowledge."
        },
        {
            "name": "Confluence",
            "category": "Documentation",
            "description": "Documentation and knowledge pages."
        },
        {
            "name": "Websites",
            "category": "Web content",
            "description": "Public or authorized website content."
        },
    ]

    search = st.text_input(
        "Find an integration",
        placeholder="Search integrations...",
        key="integration_catalog_search_38"
    )

    category = st.selectbox(
        "Category",
        [
            "All categories",
            "File storage",
            "Enterprise content",
            "Communication",
            "Knowledge management",
            "Documentation",
            "Web content"
        ],
        key="integration_category_38"
    )

    filtered = integrations

    if search:
        filtered = [
            item for item in filtered
            if search.lower() in (
                item["name"] + " " +
                item["category"] + " " +
                item["description"]
            ).lower()
        ]

    if category != "All categories":
        filtered = [
            item for item in filtered
            if item["category"] == category
        ]

    for integration in filtered:
        with st.container(border=True):
            st.markdown(
                f"### {integration['name']}"
            )

            st.caption(integration["category"])

            st.write(
                integration["description"]
            )

            st.info(
                "Availability and connection status have "
                "not been verified for this integration."
            )

            st.button(
                "Configure integration",
                disabled=True,
                key=(
                    "integration_config_38_" +
                    integration["name"]
                ),
                help=(
                    "OAuth, permissions, and synchronization "
                    "must be implemented in the backend."
                )
            )
            # ============================================================
# PART 39 — HELP AND PRODUCT SUPPORT
# ============================================================

def render_help_center():
    page_header(
        "Help Center",
        "Guidance for using Enterprise GraphRAG."
    )

    topics = {
        "Getting started": [
            "Understanding your workspace",
            "Using enterprise search",
            "Exploring knowledge"
        ],
        "Search and discovery": [
            "Search for documents",
            "Use filters",
            "Explore related knowledge"
        ],
        "Documents and sources": [
            "Upload documents",
            "Understand source information",
            "Manage knowledge content"
        ],
        "Knowledge graph": [
            "Explore graph relationships",
            "Navigate connected documents",
            "Understand graph results"
        ],
        "Organization": [
            "Organization settings",
            "Members and roles",
            "Permissions"
        ],
        "Troubleshooting": [
            "Search availability",
            "Backend connection",
            "Connector availability"
        ]
    }

    for category, articles in topics.items():
        with st.expander(category):
            for article in articles:
                st.write(f"• {article}")

    st.divider()

    st.subheader("System information")

    st.write("Product: Enterprise GraphRAG")
    st.write("Frontend framework: Streamlit")
    st.write("Backend: API-connected service")

    st.caption(
        "This help center contains navigation guidance. "
        "A complete documentation system can be connected "
        "as the product documentation expands."
    )
    # ============================================================
# PART 40 — FRONTEND INTEGRATION & COMPLETION CENTER
# ============================================================

def render_frontend_completion():
    page_header(
        "Enterprise GraphRAG",
        "Product modules, frontend integration, and system readiness."
    )

    st.subheader("Frontend module overview")

    modules = [
        "Home",
        "Search",
        "Assistant",
        "Documents",
        "Document Viewer",
        "Knowledge Graph",
        "Graph Explorer",
        "Discover",
        "Sources",
        "Ingestion",
        "Spaces",
        "People",
        "Teams",
        "Activity",
        "Billing",
        "Collaboration",
        "Permissions",
        "Analytics",
        "Workflows",
        "Notifications",
        "Command Center",
        "Enterprise Administration",
        "Security Center",
        "Organization Profile",
        "Advanced Search",
        "Personal Shortcuts",
        "Experience Preferences",
        "Workspace Health",
        "Integration Catalog",
        "Help Center"
    ]

    st.metric(
        "Frontend modules designed",
        len(modules)
    )

    st.divider()

    st.subheader("Module inventory")

    for module in modules:
        st.write(f"• {module}")

    st.divider()

    st.subheader("Integration readiness")

    readiness = [
        (
            "Frontend architecture",
            "Modules created"
        ),
        (
            "Backend connection",
            "Uses existing API client"
        ),
        (
            "Authentication",
            "Uses existing authentication flow"
        ),
        (
            "Search",
            "Requires endpoint schema verification"
        ),
        (
            "Knowledge graph",
            "Requires endpoint verification"
        ),
        (
            "Collaboration",
            "Backend capabilities required"
        ),
        (
            "Analytics",
            "Analytics APIs required"
        ),
        (
            "Workflows",
            "Workflow engine required"
        ),
        (
            "Notifications",
            "Notification APIs required"
        ),
        (
            "Enterprise security",
            "Backend enforcement required"
        ),
        (
            "Connectors",
            "OAuth and synchronization required"
        ),
    ]

    for name, status in readiness:
        with st.container(border=True):
            st.markdown(f"**{name}**")
            st.caption(status)

    st.warning(
        "Frontend modules do not automatically mean that "
        "backend services are implemented. Final readiness "
        "requires API verification, integration testing, "
        "and deployment testing."
    
    )
    # ============================================================
# FINAL APPLICATION ENTRY POINT
# ============================================================

if authentication_router():
    run_application()
                    



        
    
    

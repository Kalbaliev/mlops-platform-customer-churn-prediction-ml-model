import os
import streamlit as st
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import pandas as pd
import time

st.set_page_config(
    page_title="Churn Predictor",
    page_icon="",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
    <style>
    [data-testid="stSidebar"] { display: none; }
    header { display: none; }
    .main .block-container {
        max-width: 920px;
        margin-left: auto;
        margin-right: auto;
        margin-top: 1.5rem;
        padding: 2.5rem 2rem 2rem 2rem;
        background: #fff;
        border-radius: 16px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        border: 1px solid #e5e7eb;
    }
    .main { padding: 2.5rem 0 2rem 0; background: linear-gradient(180deg, #f0f4ff 0%, #e8eef9 100%); }
    [data-testid="stHorizontalBlock"] > div { gap: 0.75rem; }
    [data-testid="column"] { padding: 0 0.25rem; }
    h1 { color: #4338ca !important; font-weight: 700 !important; }
    h2, h3 { color: #4f46e5 !important; }
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.35rem;
        margin-bottom: 1.5rem;
        padding: 0.25rem 0;
        border-bottom: none !important;
    }
    .stTabs [data-baseweb="tab-highlight"],
    .stTabs [data-baseweb="tab-list"] + div,
    .stTabs > div > div[style*="position: absolute"],
    .stTabs [role="tablist"] + div { display: none !important; }
    .stTabs [data-baseweb="tab"] {
        padding: 0.65rem 1.2rem;
        border-radius: 10px;
        background: #f3f4f6;
    }
    .stTabs [aria-selected="true"] { background: #4338ca !important; color: white !important; }
    .stTabs [data-baseweb="tab-list"] > div:nth-child(3) {
        background: linear-gradient(135deg, #7c3aed 0%, #a78bfa 100%) !important;
        color: white !important;
        font-weight: 600;
        box-shadow: 0 2px 8px rgba(124, 58, 237, 0.4);
    }
    .stTabs [data-baseweb="tab-list"] > div:nth-child(3):hover {
        background: linear-gradient(135deg, #6d28d9 0%, #8b5cf6 100%) !important;
        box-shadow: 0 3px 10px rgba(124, 58, 237, 0.5);
    }
    .stTabs [data-baseweb="tab-list"] > div:nth-child(3)[aria-selected="true"] {
        background: linear-gradient(135deg, #5b21b6 0%, #7c3aed 100%) !important;
        color: white !important;
    }
    .top-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.75rem 1rem;
        margin: -0.5rem -0.5rem 1.25rem -0.5rem;
        border-radius: 12px;
        background: linear-gradient(90deg, #4338ca 0%, #6366f1 100%);
        color: white;
    }
    .top-bar-api { font-size: 0.9rem; display: flex; align-items: center; gap: 0.4rem; }
    .top-bar-api .api-dot {
        width: 8px; height: 8px; border-radius: 50%;
        display: inline-block;
        flex-shrink: 0;
    }
    .top-bar-api .api-dot-online { background: #22c55e; box-shadow: 0 0 0 2px rgba(34, 197, 94, 0.4); }
    .top-bar-api .api-dot-offline { background: #ef4444; box-shadow: 0 0 0 2px rgba(239, 68, 68, 0.4); }
    .top-bar-api .api-status { padding: 0.2rem 0.5rem; border-radius: 6px; font-weight: 600; }
    .top-bar-api .api-online { background: #22c55e; color: #fff; }
    .top-bar-api .api-offline { background: #ef4444; color: #fff; }
    .top-bar-user {
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }
    .user-pill {
        background: rgba(255,255,255,0.25);
        padding: 0.35rem 0.9rem;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.9rem;
    }
    .auth-wrapper {
        max-width: 400px;
        margin: 0 auto 1.5rem;
    }
    .auth-card {
        background: #fff;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
        overflow: hidden;
    }
    .auth-card-header {
        padding: 1.5rem 1.75rem;
        border-bottom: 1px solid #f3f4f6;
    }
    .auth-card-title {
        font-size: 1.25rem;
        font-weight: 600;
        color: #111827;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .auth-card-sub {
        font-size: 0.875rem;
        color: #6b7280;
        margin: 0.25rem 0 0 0;
        line-height: 1.4;
    }
    .auth-card-accent {
        width: 4px;
        height: 1.5rem;
        background: #4338ca;
        border-radius: 2px;
        margin-bottom: 0.75rem;
    }
    .ai-explain-header {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 1rem 1.25rem;
        margin-bottom: 1.25rem;
        border-radius: 14px;
        background: linear-gradient(135deg, #7c3aed 0%, #a78bfa 50%, #c4b5fd 100%);
        color: #fff;
        box-shadow: 0 4px 16px rgba(124, 58, 237, 0.35);
    }
    .ai-explain-header-icon {
        width: 48px;
        height: 48px;
        background: rgba(255,255,255,0.3);
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.75rem;
    }
    .ai-explain-header-text { font-size: 1.15rem; font-weight: 700; }
    .ai-explain-header-sub { font-size: 0.85rem; opacity: 0.95; margin-top: 0.2rem; }
    .explain-hero {
        background: linear-gradient(135deg, #1e1b4b 0%, #312e81 50%, #3730a3 100%);
        color: #eee;
        padding: 1.5rem 2rem;
        border-radius: 14px;
        margin-bottom: 1.5rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 1rem;
        box-shadow: 0 4px 20px rgba(49, 46, 129, 0.4);
        border: 1px solid rgba(167, 139, 250, 0.3);
    }
    .explain-hero-left { font-size: 1.1rem; }
    .explain-hero-mid { font-size: 2rem; font-weight: 700; letter-spacing: -0.02em; }
    .explain-ai-badge {
        font-size: 0.75rem;
        padding: 0.25rem 0.6rem;
        border-radius: 6px;
        background: rgba(167, 139, 250, 0.5);
        color: #fff;
        font-weight: 600;
    }
    .explain-badge {
        padding: 0.4rem 1rem;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.9rem;
    }
    .explain-badge-high { background: #ff6b6b; color: #fff; }
    .explain-badge-low { background: #51cf66; color: #fff; }
    .explain-card-summary {
        background: linear-gradient(180deg, #eff6ff 0%, #fff 100%);
        border-radius: 14px;
        padding: 1.35rem 1.6rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 2px 14px rgba(59, 130, 246, 0.12);
        border-left: 5px solid #3b82f6;
    }
    .explain-card-summary h4 {
        margin: 0 0 0.6rem 0;
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #1d4ed8;
        font-weight: 700;
    }
    .explain-card-summary h4::before { content: "📋 "; }
    .explain-card-summary p { margin: 0; line-height: 1.65; color: #1e3a8a; }

    .explain-card-factors {
        background: linear-gradient(180deg, #fffbeb 0%, #fff 100%);
        border-radius: 14px;
        padding: 1.35rem 1.6rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 2px 14px rgba(245, 158, 11, 0.12);
        border-left: 5px solid #f59e0b;
    }
    .explain-card-factors h4 {
        margin: 0 0 0.6rem 0;
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #b45309;
        font-weight: 700;
    }
    .explain-card-factors h4::before { content: "🔑 "; }
    .explain-card-factors p { margin: 0; line-height: 1.65; color: #78350f; }

    .explain-card-recommendation {
        background: linear-gradient(180deg, #ecfdf5 0%, #fff 100%);
        border-radius: 14px;
        padding: 1.35rem 1.6rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 2px 14px rgba(16, 185, 129, 0.12);
        border-left: 5px solid #10b981;
    }
    .explain-card-recommendation h4 {
        margin: 0 0 0.6rem 0;
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #047857;
        font-weight: 700;
    }
    .explain-card-recommendation h4::before { content: "💡 "; }
    .explain-card-recommendation p { margin: 0; line-height: 1.65; color: #064e3b; }

    .drift-header {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 1rem 1.25rem;
        margin-bottom: 1.25rem;
        border-radius: 14px;
        background: linear-gradient(135deg, #0f766e 0%, #14b8a6 50%, #2dd4bf 100%);
        color: #fff;
        box-shadow: 0 4px 16px rgba(20, 184, 166, 0.35);
    }
    .drift-header-icon { width: 48px; height: 48px; background: rgba(255,255,255,0.25); border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 1.75rem; }
    .drift-hero {
        padding: 1.5rem 2rem;
        border-radius: 14px;
        margin-bottom: 1.5rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 1rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
    }
    .drift-hero-yes { background: linear-gradient(135deg, #7f1d1d 0%, #b91c1c 100%); color: #fff; border: 1px solid rgba(248,113,113,0.4); }
    .drift-hero-no { background: linear-gradient(135deg, #14532d 0%, #166534 100%); color: #fff; border: 1px solid rgba(74,222,128,0.4); }
    .drift-hero-label { font-size: 0.9rem; opacity: 0.95; }
    .drift-hero-value { font-size: 2rem; font-weight: 700; }
    .drift-hero-badge { padding: 0.4rem 1rem; border-radius: 999px; font-weight: 700; font-size: 1rem; }
    .drift-hero-badge-yes { background: #fef2f2; color: #b91c1c; }
    .drift-hero-badge-no { background: #dcfce7; color: #166534; }
    .drift-card {
        border-radius: 14px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 2px 12px rgba(0,0,0,0.06);
    }
    .drift-card-overview { background: linear-gradient(180deg, #f0fdfa 0%, #fff 100%); border-left: 5px solid #14b8a6; }
    .drift-card-features { background: linear-gradient(180deg, #fef2f2 0%, #fff 100%); border-left: 5px solid #dc2626; }
    .drift-card-details { background: linear-gradient(180deg, #fefce8 0%, #fff 100%); border-left: 5px solid #eab308; }
    .drift-card h4 { margin: 0 0 0.6rem 0; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.06em; font-weight: 700; }
    .drift-card-overview h4 { color: #0f766e; }
    .drift-card-features h4 { color: #b91c1c; }
    .drift-card-details h4 { color: #a16207; }
    .drift-card ul { margin: 0.5rem 0 0 1.2rem; padding: 0; line-height: 1.7; }
    .drift-card p { margin: 0; line-height: 1.6; }
    .drift-detail-row { padding: 0.35rem 0; border-bottom: 1px solid #fef3c7; font-size: 0.9rem; }

    .batch-header {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 1rem 1.25rem;
        margin-bottom: 1.25rem;
        border-radius: 14px;
        background: linear-gradient(135deg, #1e40af 0%, #3b82f6 50%, #60a5fa 100%);
        color: #fff;
        box-shadow: 0 4px 16px rgba(59, 130, 246, 0.35);
    }
    .batch-header-icon { width: 48px; height: 48px; background: rgba(255,255,255,0.25); border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 1.75rem; }
    .batch-hero {
        padding: 1.5rem 2rem;
        border-radius: 14px;
        margin-bottom: 1.5rem;
        display: flex;
        align-items: center;
        justify-content: space-around;
        flex-wrap: wrap;
        gap: 1.5rem;
        background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%);
        color: #fff;
        box-shadow: 0 4px 20px rgba(37, 99, 235, 0.4);
    }
    .batch-hero-item { text-align: center; }
    .batch-hero-label { font-size: 0.85rem; opacity: 0.9; margin-bottom: 0.25rem; }
    .batch-hero-value { font-size: 2rem; font-weight: 700; }
    .batch-card {
        border-radius: 14px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 2px 12px rgba(0,0,0,0.06);
    }
    .batch-card-summary { background: linear-gradient(180deg, #eff6ff 0%, #fff 100%); border-left: 5px solid #3b82f6; }
    .batch-card-model { background: linear-gradient(180deg, #f0fdf4 0%, #fff 100%); border-left: 5px solid #22c55e; }
    .batch-card h4 { margin: 0 0 0.5rem 0; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.06em; font-weight: 700; color: #1e40af; }
    .batch-card-model h4 { color: #15803d; }
    .batch-card p { margin: 0; line-height: 1.6; color: #333; }

    .single-hero {
        padding: 1.5rem 2rem;
        border-radius: 14px;
        margin: 1.25rem 0 1rem 0;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 1rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.12);
    }
    .single-hero-churn {
        background: linear-gradient(135deg, #7f1d1d 0%, #b91c1c 100%);
        color: #fff;
        border: 1px solid rgba(248,113,113,0.4);
    }
    .single-hero-stay {
        background: linear-gradient(135deg, #14532d 0%, #166534 100%);
        color: #fff;
        border: 1px solid rgba(74,222,128,0.4);
    }
    .single-hero-left { font-size: 1.05rem; }
    .single-hero-mid { font-size: 2.25rem; font-weight: 700; letter-spacing: -0.02em; }
    .single-hero-badge {
        padding: 0.45rem 1rem;
        border-radius: 999px;
        font-weight: 700;
        font-size: 0.95rem;
    }
    .single-hero-badge-churn { background: #fef2f2; color: #b91c1c; }
    .single-hero-badge-stay { background: #dcfce7; color: #166534; }
    .single-card-result {
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        margin-top: 0.75rem;
        background: linear-gradient(180deg, #f8fafc 0%, #fff 100%);
        border-left: 5px solid #64748b;
        box-shadow: 0 2px 10px rgba(0,0,0,0.06);
    }
    .single-card-result p { margin: 0; line-height: 1.6; color: #334155; font-size: 0.95rem; }
    </style>
""", unsafe_allow_html=True)

# When running in Docker, default to host so container can reach API on host
_default_api = "http://host.docker.internal:8012/api/v1" if os.path.exists("/.dockerenv") else "http://localhost:8012/api/v1"
_default_auth = "http://host.docker.internal:8012/auth" if os.path.exists("/.dockerenv") else "http://localhost:8012/auth"
API_BASE_URL = os.environ.get("API_BASE_URL", _default_api)
AUTH_URL = os.environ.get("AUTH_URL", _default_auth)

def _session():
    s = requests.Session()
    retries = Retry(total=2, backoff_factor=0.5, status_forcelist=[502, 503])
    s.mount("http://", HTTPAdapter(max_retries=retries))
    return s

def _err(e):
    if "Connection reset" in str(e) or "Connection aborted" in str(e) or "54" in str(e):
        return "API closed the connection. Start mlops-serving: cd mlops-serving && ./run.sh. Check API terminal for errors."
    return str(e)

def _request(method, url, max_attempts=2, **kwargs):
    for attempt in range(max_attempts):
        try:
            return _session().request(method, url, **kwargs)
        except (requests.exceptions.ConnectionError, OSError) as e:
            if attempt == max_attempts - 1:
                raise
            time.sleep(1)
    raise RuntimeError("Request failed")

if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'token' not in st.session_state:
    st.session_state.token = None
if 'username' not in st.session_state:
    st.session_state.username = None
if 'last_prediction_data' not in st.session_state:
    st.session_state.last_prediction_data = None

def check_api_health():
    try:
        r = _request("GET", f"{API_BASE_URL}/monitoring/health", timeout=5)
        return r.status_code == 200
    except Exception:
        return False

def login(u, p):
    try:
        r = _request("POST", f"{AUTH_URL}/login", json={"username": u, "password": p}, timeout=10)
        if r.status_code == 200:
            st.session_state.token = r.json()["access_token"]
            st.session_state.username = u
            st.session_state.authenticated = True
            return True, "OK"
        return False, r.json().get("detail", "Login failed")
    except Exception as e:
        return False, _err(e)

def register(u, e, p):
    try:
        r = _request("POST", f"{AUTH_URL}/register", json={"username": u, "email": e, "password": p}, timeout=10)
        if r.status_code == 200:
            return True, "OK"
        return False, r.json().get("detail", "Failed")
    except Exception as ex:
        return False, _err(ex)

def single_prediction(data):
    try:
        r = _request("POST", f"{API_BASE_URL}/inference/single", json=data, timeout=15)
        return (True, r.json()) if r.status_code == 200 else (False, r.json().get("detail", "Error"))
    except Exception as e:
        return False, _err(e)

def get_explanation(data):
    try:
        r = _request(
            "POST",
            f"{API_BASE_URL}/explainability/humanize",
            json=data,
            headers={"Authorization": f"Bearer {st.session_state.token}"},
            timeout=45
        )
        return (True, r.json()) if r.status_code == 200 else (False, r.json().get("detail", "Error"))
    except Exception as e:
        return False, _err(e)

def batch_prediction(file):
    try:
        r = _request("POST", f"{API_BASE_URL}/inference/batch", files={"file": file}, timeout=120)
        return (True, r.json()) if r.status_code == 200 else (False, r.json().get("detail", "Error"))
    except Exception as e:
        return False, _err(e)

def check_drift(file):
    try:
        r = _request("POST", f"{API_BASE_URL}/monitoring/drift/check", files={"file": file}, timeout=120)
        return (True, r.json()) if r.status_code == 200 else (False, r.json().get("detail", "Error"))
    except Exception as e:
        return False, _err(e)

# Top bar: API status + Auth
api_ok = check_api_health()
if st.session_state.authenticated:
    user_html = f'<span class="user-pill">Logged in as <strong>{st.session_state.username}</strong></span>'
else:
    user_html = '<span class="top-bar-api">Not logged in</span>'
st.markdown(f"""
    <div class="top-bar">
        <span class="top-bar-api">API: <span class="api-dot {'api-dot-online' if api_ok else 'api-dot-offline'}"></span><span class="api-status {'api-online' if api_ok else 'api-offline'}">{"Online" if api_ok else "Offline"}</span></span>
        <div class="top-bar-user">{user_html}</div>
    </div>
""", unsafe_allow_html=True)
if st.session_state.authenticated:
    col_a, col_b = st.columns([5, 1])
    with col_b:
        if st.button("Logout"):
            st.session_state.authenticated = False
            st.session_state.token = None
            st.session_state.username = None
            st.rerun()

st.title("Churn Predictor")

if st.session_state.authenticated:
    tab1, tab2, tab3, tab4 = st.tabs(["Single Prediction", "Batch", "✨ AI Explanation", "Drift"])
else:
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["Single Prediction", "Batch", "✨ AI Explanation", "Drift", "Login / Register"])
    with tab5:
        auth_tab_a, auth_tab_b = st.tabs(["Login", "Register"])
        with auth_tab_a:
            st.markdown("""
                <div class="auth-wrapper">
                    <div class="auth-card">
                        <div class="auth-card-header">
                            <div class="auth-card-accent"></div>
                            <h2 class="auth-card-title">Sign in</h2>
                            <p class="auth-card-sub">Enter your username and password.</p>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
            u = st.text_input("Username", key="lu")
            p = st.text_input("Password", type="password", key="lp")
            if st.button("Login", key="login_btn", type="primary"):
                if u and p:
                    ok, msg = login(u, p)
                    txt = str(msg) if isinstance(msg, str) else repr(msg)
                    if ok:
                        st.success(txt)
                    else:
                        st.error(txt)
                    if ok:
                        time.sleep(0.5)
                        st.rerun()
        with auth_tab_b:
            st.markdown("""
                <div class="auth-wrapper">
                    <div class="auth-card">
                        <div class="auth-card-header">
                            <div class="auth-card-accent"></div>
                            <h2 class="auth-card-title">Create account</h2>
                            <p class="auth-card-sub">Register with username, email and password.</p>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
            ru = st.text_input("Username", key="ru")
            re = st.text_input("Email", key="re")
            rp = st.text_input("Password", type="password", key="rp")
            rp2 = st.text_input("Confirm password", type="password", key="rp2")
            if st.button("Register", key="reg_btn", type="primary"):
                if ru and re and rp and rp2 and rp == rp2:
                    ok, msg = register(ru, re, rp)
                    txt = str(msg) if isinstance(msg, str) else repr(msg)
                    if ok:
                        st.success(txt)
                    else:
                        st.error(txt)
                else:
                    st.error("Fill all fields and match passwords")

# Single Prediction tab
with tab1:
    with st.form("pred_form"):
        st.subheader("Customer")
        col1, col2, col3 = st.columns(3)
        with col1:
            customer_id = st.text_input("Customer ID", value="1234-ABCD")
            gender = st.selectbox("Gender", ["Male", "Female"])
            senior = st.selectbox("Senior Citizen", [0, 1], format_func=lambda x: "No" if x == 0 else "Yes")
            partner = st.selectbox("Partner", ["Yes", "No"])
            dependents = st.selectbox("Dependents", ["Yes", "No"])
            tenure = st.number_input("Tenure (months)", min_value=0, max_value=120, value=12)
        with col2:
            phone = st.selectbox("Phone Service", ["Yes", "No"])
            multiple_lines = st.selectbox("Multiple Lines", ["Yes", "No", "No phone service"])
            internet = st.selectbox("Internet Service", ["DSL", "Fiber optic", "No"])
            online_sec = st.selectbox("Online Security", ["Yes", "No", "No internet service"])
            online_backup = st.selectbox("Online Backup", ["Yes", "No", "No internet service"])
            device_prot = st.selectbox("Device Protection", ["Yes", "No", "No internet service"])
        with col3:
            tech_support = st.selectbox("Tech Support", ["Yes", "No", "No internet service"])
            streaming_tv = st.selectbox("Streaming TV", ["Yes", "No", "No internet service"])
            streaming_movies = st.selectbox("Streaming Movies", ["Yes", "No", "No internet service"])
            contract = st.selectbox("Contract", ["Month-to-month", "One year", "Two year"])
            paperless = st.selectbox("Paperless Billing", ["Yes", "No"])
            payment = st.selectbox("Payment Method", [
                "Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"
            ])
        monthly = st.number_input("Monthly Charges ($)", min_value=0.0, value=70.35, step=0.01)
        total = st.number_input("Total Charges ($)", min_value=0.0, value=1397.48, step=0.01)
        submitted = st.form_submit_button("Predict")
        if submitted:
            data = {
                "customerID": customer_id, "gender": gender, "SeniorCitizen": senior,
                "Partner": partner, "Dependents": dependents, "tenure": tenure,
                "PhoneService": phone, "MultipleLines": multiple_lines, "InternetService": internet,
                "OnlineSecurity": online_sec, "OnlineBackup": online_backup, "DeviceProtection": device_prot,
                "TechSupport": tech_support, "StreamingTV": streaming_tv, "StreamingMovies": streaming_movies,
                "Contract": contract, "PaperlessBilling": paperless, "PaymentMethod": payment,
                "MonthlyCharges": monthly, "TotalCharges": total
            }
            with st.spinner("Running..."):
                ok, res = single_prediction(data)
            if ok:
                prob = res["probability"] * 100
                churn = res["prediction"] == 1
                st.session_state.last_prediction_data = data
                cid = (res.get("customer_id") or "").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
                hero_cls = "single-hero-churn" if churn else "single-hero-stay"
                badge_cls = "single-hero-badge-churn" if churn else "single-hero-badge-stay"
                badge_txt = "Will churn" if churn else "Will stay"
                st.markdown(f"""
                    <div class="single-hero {hero_cls}">
                        <div class="single-hero-left">
                            <strong>Customer</strong> {cid}<br>
                            <span style="opacity:0.95;">Model {res.get('model_version', '—')} ({res.get('model_stage', '—')})</span>
                        </div>
                        <div class="single-hero-mid">{prob:.1f}%</div>
                        <div><span class="single-hero-badge {badge_cls}">{badge_txt}</span></div>
                    </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                    <div class="single-card-result">
                        <p>Churn probability: <strong>{prob:.1f}%</strong>. This customer is predicted to <strong>{badge_txt.lower()}</strong>. Result saved to database.</p>
                    </div>
                """, unsafe_allow_html=True)
            else:
                st.error(str(res) if isinstance(res, str) else repr(res))

# Batch tab
with tab2:
    st.markdown("""
        <div class="batch-header">
            <div class="batch-header-icon">&#128202;</div>
            <div>
                <div style="font-size:1.15rem; font-weight:700;">Batch Scoring</div>
                <div style="font-size:0.85rem; opacity:0.95; margin-top:0.2rem;">Upload CSV to score multiple customers at once</div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    st.caption("CSV must include: customerID, gender, SeniorCitizen, Partner, Dependents, tenure, PhoneService, MultipleLines, InternetService, OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies, Contract, PaperlessBilling, PaymentMethod, MonthlyCharges, TotalCharges")
    f = st.file_uploader("Choose CSV file", type=["csv"])
    if f and st.button("Process batch", type="primary"):
        f.seek(0)
        with st.spinner("Scoring records..."):
            ok, res = batch_prediction(f)
        if ok and isinstance(res, dict):
            total = res.get("total_records") or 0
            scored = res.get("scored_records") or 0
            saved = res.get("saved_to_db") or 0
            version = res.get("model_version") or "—"
            stage = res.get("model_stage") or "—"
            msg = (res.get("message") or "").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
            st.markdown(f"""
                <div class="batch-hero">
                    <div class="batch-hero-item">
                        <div class="batch-hero-label">Total records</div>
                        <div class="batch-hero-value">{total}</div>
                    </div>
                    <div class="batch-hero-item">
                        <div class="batch-hero-label">Scored</div>
                        <div class="batch-hero-value">{scored}</div>
                    </div>
                    <div class="batch-hero-item">
                        <div class="batch-hero-label">Saved to DB</div>
                        <div class="batch-hero-value">{saved}</div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
            st.markdown(f"""
                <div class="batch-card batch-card-summary">
                    <h4>Summary</h4>
                    <p>All records processed successfully. Predictions saved to database.</p>
                </div>
            """, unsafe_allow_html=True)
            st.markdown(f"""
                <div class="batch-card batch-card-model">
                    <h4>Model</h4>
                    <p>Version <strong>{version}</strong> ({stage})</p>
                </div>
            """, unsafe_allow_html=True)
        elif ok:
            st.success("Batch scoring completed.")
        else:
            st.error(str(res) if isinstance(res, str) else repr(res))

# AI Explanation tab
with tab3:
    st.markdown("""
        <div class="ai-explain-header">
            <div class="ai-explain-header-icon">&#10024;</div>
            <div>
                <div class="ai-explain-header-text">AI Explanation</div>
                <div class="ai-explain-header-sub">Powered by Gemini — human-readable insights & recommendations</div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    if not st.session_state.authenticated:
        st.info("Login required for AI explanation.")
    elif st.session_state.last_prediction_data is None:
        st.info("Run a Single Prediction first, then come back here to generate the AI analysis.")
    else:
        st.caption("Uses your last single prediction. Click below to generate the analysis.")
        if st.button("Generate AI explanation", type="primary"):
            with st.spinner("AI is analyzing your customer (5–10 s)..."):
                ok, res = get_explanation(st.session_state.last_prediction_data)
            if ok:
                ex = res["explanation"]
                prob = res["probability"] * 100
                risk_high = res["prediction"] == 1
                cid = (res.get("customer_id") or "—").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
                badge_cls = "explain-badge-high" if risk_high else "explain-badge-low"
                badge_txt = "High churn risk" if risk_high else "Low churn risk"
                s1 = ex["churn_statement"].replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
                s2 = ex["key_factors_summary"].replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
                s3 = ex["recommended_action"].replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
                st.markdown(f"""
                    <div class="explain-hero">
                        <div class="explain-hero-left">
                            <span class="explain-ai-badge">AI Powered</span><br>
                            <strong>Customer</strong> {cid}<br>
                            <span style="opacity:0.9;">Model {res.get('model_version', '—')} ({res.get('model_stage', '—')})</span>
                        </div>
                        <div class="explain-hero-mid">{prob:.0f}%</div>
                        <div><span class="explain-badge {badge_cls}">{badge_txt}</span></div>
                    </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                    <div class="explain-card-summary">
                        <h4>Summary</h4>
                        <p>{s1}</p>
                    </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                    <div class="explain-card-factors">
                        <h4>Key factors</h4>
                        <p>{s2}</p>
                    </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                    <div class="explain-card-recommendation">
                        <h4>Recommendation</h4>
                        <p>{s3}</p>
                    </div>
                """, unsafe_allow_html=True)
            else:
                st.error(str(res) if isinstance(res, str) else repr(res))

# Drift tab
with tab4:
    st.markdown("""
        <div class="drift-header">
            <div class="drift-header-icon">&#128200;</div>
            <div>
                <div style="font-size:1.15rem; font-weight:700;">Drift Detection</div>
                <div style="font-size:0.85rem; opacity:0.95; margin-top:0.2rem;">Compare your data against reference distribution</div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    fd = st.file_uploader("CSV for drift check", type=["csv"])
    if fd and st.button("Check drift", type="primary"):
        fd.seek(0)
        with st.spinner("Analyzing drift..."):
            ok, res = check_drift(fd)
        if ok:
            has_drift = False
            drift_score = 0.0
            report = {}
            if isinstance(res, list) and len(res) >= 3:
                has_drift = bool(res[0])
                drift_score = float(res[1]) if isinstance(res[1], (int, float)) else 0.0
                report = res[2] if isinstance(res[2], dict) else {}
            elif isinstance(res, dict):
                has_drift = res.get("dataset_drift") or res.get("drift_detected") or False
                drift_score = float(res.get("drift_score", 0) or 0)
                report = res
            score_pct = round(drift_score * 100, 1)
            threshold_pct = round(float(report.get("threshold", 0) or 0) * 100, 1)
            n_drifted = int(report.get("number_of_drifted_columns", 0) or 0)
            n_total = int(report.get("number_of_columns", 0) or 0)
            drifted_features = report.get("drifted_features") or []
            drift_details = report.get("drift_details") or []

            hero_cls = "drift-hero-yes" if has_drift else "drift-hero-no"
            badge_cls = "drift-hero-badge-yes" if has_drift else "drift-hero-badge-no"
            badge_txt = "Drift detected" if has_drift else "No drift"
            st.markdown(f"""
                <div class="drift-hero {hero_cls}">
                    <div>
                        <div class="drift-hero-label">Drift score</div>
                        <div class="drift-hero-value">{score_pct}%</div>
                        <div class="drift-hero-label">Threshold: {threshold_pct}%</div>
                    </div>
                    <div><span class="drift-hero-badge {badge_cls}">{badge_txt}</span></div>
                </div>
            """, unsafe_allow_html=True)

            st.markdown(f"""
                <div class="drift-card drift-card-overview">
                    <h4>Overview</h4>
                    <p><strong>{n_drifted}</strong> of <strong>{n_total}</strong> features show distribution shift. Dataset drift: <strong>{'Yes' if has_drift else 'No'}</strong>.</p>
                </div>
            """, unsafe_allow_html=True)

            if drifted_features:
                feats_esc = "".join(f"<li>{f.replace('<', '&lt;')}</li>" for f in drifted_features)
                st.markdown(f"""
                    <div class="drift-card drift-card-features">
                        <h4>Drifted features</h4>
                        <ul>{feats_esc}</ul>
                    </div>
                """, unsafe_allow_html=True)

            if drift_details:
                rows = []
                for d in drift_details[:10]:
                    f = (d.get("feature") or "").replace("<", "&lt;")
                    pv = d.get("p_value")
                    pv_str = f"{pv:.4f}" if isinstance(pv, (int, float)) else str(pv)
                    rows.append(f'<div class="drift-detail-row"><strong>{f}</strong> — p-value: {pv_str}</div>')
                st.markdown(f"""
                    <div class="drift-card drift-card-details">
                        <h4>Statistical details (p-value &lt; 0.05 = drift)</h4>
                        <div>{"".join(rows)}</div>
                    </div>
                """, unsafe_allow_html=True)
        else:
            st.error(str(res) if isinstance(res, str) else repr(res))

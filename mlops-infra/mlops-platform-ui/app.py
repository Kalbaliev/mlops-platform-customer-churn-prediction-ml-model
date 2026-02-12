import os
import streamlit as st
import requests
import html

# Use Docker network hostnames when running inside a container (status checks)
USE_DOCKER_NETWORK = os.path.exists("/.dockerenv") or os.environ.get("PLATFORM_USE_DOCKER_NETWORK", "").lower() in ("1", "true", "yes")

st.set_page_config(
    page_title="MLOps Platform",
    page_icon="",
    layout="wide",
    initial_sidebar_state="collapsed"
)

ICONS = {
    "pgAdmin": '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/><path d="M3 12c0 1.66 4 3 9 3s9-1.34 9-3"/></svg>',
    "MLflow": '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3v18h18"/><path d="M18 9l-5 5-4-4-3 3"/></svg>',
    "MinIO": '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>',
    "Jenkins": '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83"/></svg>',
    "Gitea": '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="6" y1="3" x2="6" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/></svg>',
    "Registry UI": '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="7.5 4.21 12 6.81 16.5 4.21"/></svg>',
    "Production API": '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 20V10"/><path d="M12 20V4"/><path d="M6 20v-6"/></svg>',
    "Test API": '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 20V10"/><path d="M12 20V4"/><path d="M6 20v-6"/></svg>',
    "Churn Predictor": '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/><path d="M9 21V9"/></svg>',
}

st.markdown("""
<style>
[data-testid="stSidebar"] { display: none; }
header { visibility: hidden; height: 0; }
.main .block-container { max-width: 1000px; margin: 0 auto; padding: 1.5rem 2rem; }
.main { background: #f1f5f9; }
.platform-header {
    background: #1e293b;
    color: #f8fafc;
    padding: 0.9rem 1.25rem;
    margin-bottom: 1.25rem;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.75rem;
}
.platform-header-title { font-size: 1rem; font-weight: 600; }
.platform-header-badge { display: flex; align-items: center; gap: 0.4rem; font-size: 0.85rem; color: #94a3b8; }
.platform-header-badge .dot { width: 6px; height: 6px; border-radius: 50%; }
.platform-header-badge .dot-on { background: #22c55e; }
.platform-header-badge .dot-off { background: #ef4444; }
.platform-card {
    display: block;
    text-decoration: none;
    color: inherit;
    background: #fff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 1.25rem;
    margin-bottom: 1rem;
    position: relative;
    transition: box-shadow 0.2s, border-color 0.2s;
    cursor: pointer;
}
.platform-card:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.08); border-color: #cbd5e1; }
.platform-card-pill {
    position: absolute; top: 0.75rem; right: 0.75rem;
    font-size: 0.65rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em;
    padding: 0.2rem 0.45rem; border-radius: 6px;
}
.platform-card[data-tint="core"] .platform-card-pill { background: #dbeafe; color: #1d4ed8; }
.platform-card[data-tint="devops"] .platform-card-pill { background: #fef3c7; color: #b45309; }
.platform-card[data-tint="app"] .platform-card-pill { background: #d1fae5; color: #047857; }
.platform-card-icon {
    width: 44px; height: 44px; border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    margin-bottom: 0.75rem;
}
.platform-card[data-tint="core"] .platform-card-icon { background: #eff6ff; color: #3b82f6; }
.platform-card[data-tint="devops"] .platform-card-icon { background: #fffbeb; color: #f59e0b; }
.platform-card[data-tint="app"] .platform-card-icon { background: #ecfdf5; color: #10b981; }
.platform-card-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 0.5rem; }
.platform-card-name { font-weight: 600; color: #1e293b; font-size: 0.95rem; margin: 0; }
.platform-card-status { display: flex; align-items: center; gap: 0.3rem; font-size: 0.7rem; font-weight: 500; }
.platform-card-status .d { width: 5px; height: 5px; border-radius: 50%; }
.platform-card-status .d-on { background: #22c55e; }
.platform-card-status .d-off { background: #ef4444; }
.platform-card-status .t-on { color: #16a34a; }
.platform-card-status .t-off { color: #dc2626; }
.platform-card-port { font-size: 0.75rem; color: #64748b; font-family: monospace; margin-top: 0.25rem; }
.platform-card-desc { font-size: 0.8rem; color: #64748b; margin-top: 0.4rem; line-height: 1.35; }
.platform-card-cta { margin-top: 0.75rem; padding-top: 0.6rem; border-top: 1px solid #f1f5f9; font-size: 0.8rem; color: #64748b; }
.platform-card-cta svg { width: 12px; height: 12px; vertical-align: middle; }
</style>
""", unsafe_allow_html=True)

SERVICES = {
    "Core Services": [
        {"name": "pgAdmin", "description": "PostgreSQL management", "url": "http://localhost:5050", "port": 5050, "check_host": "pgadmin", "check_port": 80},
        {"name": "MLflow", "description": "ML tracking", "url": "http://localhost:5001", "port": 5001, "check_host": "mlflow", "check_port": 5000},
        {"name": "MinIO", "description": "Object storage", "url": "http://localhost:9001", "port": 9001, "check_host": "minio", "check_port": 9001},
    ],
    "DevOps Tools": [
        {"name": "Jenkins", "description": "CI/CD", "url": "http://localhost:8080", "port": 8080, "check_host": "jenkins", "check_port": 8080},
        {"name": "Gitea", "description": "Git service", "url": "http://localhost:3000", "port": 3000, "check_host": "gitea", "check_port": 3000},
        {"name": "Registry UI", "description": "Docker registry", "url": "http://localhost:8090", "port": 8090, "check_host": "registry-ui", "check_port": 80},
    ],
    "Applications": [
        {"name": "Churn Predictor", "description": "Churn prediction UI", "url": "http://localhost:3001", "port": 3001, "check_host": "mlops-app-ui", "check_port": 3001},
        {"name": "Production API", "description": "Churn API (Prod)", "url": "http://localhost:8012/docs", "port": 8012, "check_host": "prod", "check_port": 8012},
        {"name": "Test API", "description": "Churn API (Test)", "url": "http://localhost:8011/docs", "port": 8011, "check_host": "test", "check_port": 8011},
    ]
}

TINT_MAP = {"Core Services": "core", "DevOps Tools": "devops", "Applications": "app"}

_status_cache = {}

def check_service_status(svc):
    port = svc["port"]
    if USE_DOCKER_NETWORK and svc.get("name") in ("Test API", "Production API"):
        check_host, check_port = "host.docker.internal", port
    elif USE_DOCKER_NETWORK and svc.get("check_host") and svc.get("check_port") is not None:
        check_host, check_port = svc["check_host"], svc["check_port"]
    else:
        check_host, check_port = "localhost", port
    cache_key = (check_host, check_port, port)
    if cache_key not in _status_cache:
        try:
            url = f"http://{check_host}:{check_port}"
            requests.get(url, timeout=2)
            _status_cache[cache_key] = True
        except Exception:
            _status_cache[cache_key] = False
    return _status_cache[cache_key]

def card_html(svc, category):
    up = check_service_status(svc)
    tint = TINT_MAP.get(category, "core")
    cat_short = "Core" if category == "Core Services" else ("DevOps" if category == "DevOps Tools" else "App")
    d_cls = "d-on" if up else "d-off"
    t_cls = "t-on" if up else "t-off"
    status_label = "Online" if up else "Offline"
    icon = ICONS.get(svc["name"], ICONS.get("Production API", ""))
    url, name, desc = html.escape(svc["url"]), html.escape(svc["name"]), html.escape(svc["description"])
    port = svc["port"]
    return f'''<a href="{url}" target="_blank" rel="noopener noreferrer" class="platform-card" data-tint="{tint}">
        <span class="platform-card-pill">{cat_short}</span>
        <div class="platform-card-icon">{icon}</div>
        <div class="platform-card-top">
            <span class="platform-card-name">{name}</span>
            <span class="platform-card-status"><span class="d {d_cls}"></span><span class="{t_cls}">{status_label}</span></span>
        </div>
        <div class="platform-card-port">localhost:{port}</div>
        <div class="platform-card-desc">{desc}</div>
        <div class="platform-card-cta">Open <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg></div>
    </a>'''

total = sum(len(s) for s in SERVICES.values())
online = sum(1 for cat in SERVICES.values() for svc in cat if check_service_status(svc))
all_online = online == total

st.markdown(f"""
<div class="platform-header">
    <span class="platform-header-title">MLOps Platform</span>
    <span class="platform-header-badge">
        <span class="dot {'dot-on' if all_online else 'dot-off'}"></span>
        <span>{online} / {total} services</span>
    </span>
</div>
""", unsafe_allow_html=True)

st.title("Service dashboard")
col_ref, col_t, col_o = st.columns([1, 1, 1])
with col_ref:
    if st.button("Refresh"):
        _status_cache.clear()
        st.rerun()
with col_t:
    st.metric("Total", total)
with col_o:
    st.metric("Online", online)

flat = [(cat, svc) for cat, services in SERVICES.items() for svc in services]
row1, row2, row3 = flat[:4], flat[4:8], flat[8:]

for row in (row1, row2):
    cols = st.columns(4)
    for idx, (category, svc) in enumerate(row):
        with cols[idx]:
            st.markdown(card_html(svc, category), unsafe_allow_html=True)
if row3:
    cols = st.columns(4)
    with cols[0]:
        st.markdown(card_html(row3[0][1], row3[0][0]), unsafe_allow_html=True)

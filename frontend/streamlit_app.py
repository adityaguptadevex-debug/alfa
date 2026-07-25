"""Resume AI – Streamlit Frontend."""

import os
import streamlit as st
import requests
import base64
import json

from requests.adapters import HTTPAdapter
from urllib3.util import Retry

API_BASE = os.getenv("RESUME_AI_API_BASE", "http://127.0.0.1:8000/api").rstrip("/")
ENABLE_PDF = os.getenv("RESUME_AI_ENABLE_PDF", "true").lower() == "true"

@st.cache_resource
def get_http_session():
    s = requests.Session()
    retries = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[500, 502, 503, 504],
        raise_on_status=False
    )
    adapter = HTTPAdapter(
        pool_connections=20,
        pool_maxsize=50,
        max_retries=retries
    )
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    return s

session = get_http_session()


# ── Page Config ──────────────────────────────────────────────────────
st.set_page_config(
    page_title="Resume AI – Smart Resume Builder",
    page_icon="📄",
    layout="wide",
)

# ── Custom CSS ───────────────────────────────────────────────────────
st.markdown("""
<style>
    .main .block-container { max-width: 900px; padding-top: 2rem; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 24px;
        border-radius: 8px 8px 0 0;
        font-weight: 600;
    }
    div[data-testid="stExpander"] details {
        border: 1px solid #e0e0e0;
        border-radius: 8px;
    }
    .diff-add { background-color: #e6ffed; padding: 2px 6px; border-radius: 4px; }
    .diff-del { background-color: #ffeef0; padding: 2px 6px; border-radius: 4px; text-decoration: line-through; }
    .stat-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 16px 20px;
        border-radius: 10px;
        text-align: center;
    }
    .stat-card h3 { margin: 0; font-size: 28px; }
    .stat-card p { margin: 0; font-size: 13px; opacity: 0.85; }
</style>
""", unsafe_allow_html=True)

# ── Header ───────────────────────────────────────────────────────────
st.markdown("# 📄 Resume AI")
st.markdown("**Tailor your resume to any job description using AI – or create one from scratch.**")
st.divider()

# ── Sidebar: AI Configuration ───────────────────────────────────────
with st.sidebar:
    st.header("⚙️ AI Configuration")

    provider = st.selectbox(
        "AI Provider",
        ["openai", "openrouter", "anthropic", "google", "mistral", "groq"],
        index=0,
    )

    model_suggestions = {
        "openai": "gpt-4o",
        "openrouter": "openai/gpt-4o-mini",
        "anthropic": "claude-sonnet-4-20250514",
        "google": "gemini-1.5-pro",
        "mistral": "mistral-large-latest",
        "groq": "llama-3.1-70b-versatile",
    }
    model = st.text_input("Model", value=model_suggestions.get(provider, ""))
    api_key = st.text_input("API Key", type="password")

    if st.button("🔑 Validate Key", use_container_width=True):
        if api_key:
            with st.spinner("Validating..."):
                try:
                    resp = session.post(
                        f"{API_BASE}/validate-key",
                        json={"provider": provider, "model": model, "api_key": api_key},
                        timeout=30,
                    )
                    result = resp.json()
                    if result.get("valid"):
                        st.success(result["message"])
                    else:
                        st.error(result["message"])
                except requests.exceptions.ConnectionError:
                    st.error("Cannot connect to API. Is FastAPI running on port 8000?")
                except Exception as e:
                    st.error(f"Error: {e}")
        else:
            st.warning("Enter an API key first.")

    st.divider()
    st.header("📐 Output Settings")
    template = st.selectbox("Template", ["classic", "modern", "minimal", "executive"])
    skill_style = st.selectbox("Skill Style", ["Professional", "Creative", "Technical", "Executive", "None"], index=0)
    uploaded_skill = st.file_uploader("📎 Custom Skill (.md)", type=["md"], key="skill_upload")
    format_options = ["pdf", "docx"] if ENABLE_PDF else ["docx"]
    output_format = st.radio("Format", format_options, horizontal=True)

# ── Main: Mode Tabs ─────────────────────────────────────────────────
tab_modify, tab_create = st.tabs(["✏️ Modify Existing Resume", "🆕 Create From Scratch"])

# ═══════════════════════════════════════════════════════════════════
# TAB 1: MODIFY EXISTING RESUME
# ═══════════════════════════════════════════════════════════════════
with tab_modify:
    st.subheader("Upload your resume and paste the job description")

    col1, col2 = st.columns(2)
    with col1:
        uploaded_file = st.file_uploader(
            "📎 Upload Resume (PDF or DOCX)",
            type=["pdf", "docx"],
            key="resume_upload",
        )
        if uploaded_file:
            st.success(f"Uploaded: {uploaded_file.name} ({uploaded_file.size / 1024:.1f} KB)")
            can_preserve = uploaded_file.name.lower().endswith(".docx") and output_format == "docx"
            preserve_formatting = st.checkbox(
                "Preserve original DOCX formatting",
                value=can_preserve,
                disabled=not can_preserve,
                help="Best for DOCX uploads. Keeps the original layout and updates the text in place.",
            )
        else:
            preserve_formatting = False

    with col2:
        jd_text = st.text_area(
            "📋 Paste Job Description",
            height=250,
            placeholder="Paste the full job description here...",
            key="jd_modify",
        )

    if st.button("🚀 Generate Tailored Resume", use_container_width=True, type="primary", key="btn_modify"):
        if not api_key:
            st.error("Please enter your API key in the sidebar.")
        elif not uploaded_file:
            st.error("Please upload a resume file.")
        elif not jd_text.strip():
            st.error("Please paste a job description.")
        else:
            with st.spinner("🔄 Processing your resume... This may take 30-60 seconds."):
                try:
                    files = {"resume_file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    if uploaded_skill:
                        files["skill_file"] = (uploaded_skill.name, uploaded_skill.getvalue(), "text/markdown")

                    data = {
                        "provider": provider,
                        "model": model,
                        "api_key": api_key,
                        "jd_text": jd_text,
                        "template": template,
                        "skill_name": skill_style if skill_style != "None" else None,
                        "output_format": output_format,
                        "preserve_formatting": str(preserve_formatting).lower(),
                    }
                    resp = session.post(f"{API_BASE}/generate", files=files, data=data, timeout=180)

                    if resp.status_code == 200:
                        result = resp.json()
                        st.success(result["message"])

                        # Stats Row
                        st.markdown("### 📊 Change Statistics")
                        stats = result.get("stats", {})
                        c1, c2, c3 = st.columns(3)
                        with c1:
                            st.markdown(f"""<div class="stat-card"><h3>{stats.get('skills_added', 0)}</h3><p>Skills Added</p></div>""", unsafe_allow_html=True)
                        with c2:
                            st.markdown(f"""<div class="stat-card"><h3>{stats.get('bullets_rewritten', 0)}</h3><p>Bullets Rewritten</p></div>""", unsafe_allow_html=True)
                        with c3:
                            total = stats.get('total_bullets', 1)
                            rewritten = stats.get('bullets_rewritten', 0)
                            pct = int(rewritten / total * 100) if total else 0
                            st.markdown(f"""<div class="stat-card"><h3>{pct}%</h3><p>Content Changed</p></div>""", unsafe_allow_html=True)

                        # Diff Viewer
                        diffs = result.get("diffs", [])
                        if diffs:
                            st.markdown("### 🔍 Change Details")
                            for d in diffs:
                                with st.expander(f"{d['section']} → {d['field']}"):
                                    if d["original"]:
                                        st.markdown(f"**Before:** <span class='diff-del'>{d['original']}</span>", unsafe_allow_html=True)
                                    st.markdown(f"**After:** <span class='diff-add'>{d['modified']}</span>", unsafe_allow_html=True)

                        # Download
                        file_b64 = stats.get("file_b64", "")
                        if file_b64:
                            file_bytes = base64.b64decode(file_b64)
                            fname = result.get("filename", f"resume.{output_format}")
                            mime = "application/pdf" if output_format == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            st.download_button(
                                f"⬇️ Download {fname}",
                                data=file_bytes,
                                file_name=fname,
                                mime=mime,
                                use_container_width=True,
                            )
                    else:
                        detail = resp.json().get("detail", resp.text)
                        st.error(f"API Error ({resp.status_code}): {detail}")

                except requests.exceptions.ReadTimeout:
                    st.error("⏱️ The AI provider took too long to respond. Try a faster model or try again.")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot connect to the API. Make sure FastAPI is running: `uvicorn app.main:app --port 8000`")
                except Exception as e:
                    st.error(f"Unexpected error: {e}")

# ═══════════════════════════════════════════════════════════════════
# TAB 2: CREATE FROM SCRATCH
# ═══════════════════════════════════════════════════════════════════
with tab_create:
    st.subheader("Enter your details and the target job description")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 👤 Personal Information")
        full_name = st.text_input("Full Name", key="create_name")
        email = st.text_input("Email", key="create_email")
        phone = st.text_input("Phone", key="create_phone")
        linkedin = st.text_input("LinkedIn URL", key="create_linkedin")
        github = st.text_input("GitHub URL", key="create_github")

    with col2:
        st.markdown("#### 💼 Professional Background")
        current_title = st.text_input("Current/Most Recent Title", key="create_title")
        current_company = st.text_input("Current/Most Recent Company", key="create_company")
        years_exp = st.number_input("Years of Experience", min_value=0, max_value=50, value=3, key="create_years")
        skills_input = st.text_area("Skills (comma-separated)", key="create_skills", placeholder="Python, JavaScript, SQL, ...")

    st.markdown("#### 📝 Experience Summary")
    exp_summary = st.text_area(
        "Describe your work experience (will be used to generate bullet points)",
        height=150,
        key="create_exp",
        placeholder="e.g. At ABC Corp, I built REST APIs, led a team of 5, reduced deploy time by 40%...",
    )

    st.markdown("#### 🎓 Education")
    edu_degree = st.text_input("Degree (e.g. B.S. Computer Science)", key="create_degree")
    edu_institution = st.text_input("Institution", key="create_institution")
    edu_year = st.number_input("Graduation Year", min_value=1970, max_value=2030, value=2022, key="create_year")

    st.divider()
    jd_text_create = st.text_area(
        "📋 Paste Target Job Description",
        height=200,
        placeholder="Paste the full job description here...",
        key="jd_create",
    )

    if st.button("🚀 Create Resume", use_container_width=True, type="primary", key="btn_create"):
        if not api_key:
            st.error("Please enter your API key in the sidebar.")
        elif not full_name or not email:
            st.error("Please enter at least your name and email.")
        elif not jd_text_create.strip():
            st.error("Please paste a job description.")
        else:
            user_info = {
                "full_name": full_name,
                "email": email,
                "phone": phone or None,
                "linkedin": linkedin or None,
                "github": github or None,
                "current_title": current_title,
                "current_company": current_company,
                "years_of_experience": years_exp,
                "skills": [s.strip() for s in skills_input.split(",") if s.strip()],
                "experience_summary": exp_summary,
                "education": {
                    "degree": edu_degree,
                    "institution": edu_institution,
                    "year": edu_year,
                },
            }

            with st.spinner("🔄 Creating your resume... This may take 30-60 seconds."):
                try:
                    skill_content = None
                    if uploaded_skill:
                        skill_content = uploaded_skill.getvalue().decode("utf-8")

                    payload = {
                        "provider": provider,
                        "model": model,
                        "api_key": api_key,
                        "jd_text": jd_text_create,
                        "template": template,
                        "skill_name": skill_style if skill_style != "None" else None,
                        "skill_content": skill_content,
                        "output_format": output_format,
                        "user_info": user_info,
                    }
                    resp = session.post(f"{API_BASE}/create", json=payload, timeout=180)

                    if resp.status_code == 200:
                        result = resp.json()
                        st.success(result["message"])

                        file_b64 = result.get("stats", {}).get("file_b64", "")
                        if file_b64:
                            file_bytes = base64.b64decode(file_b64)
                            fname = result.get("filename", f"resume.{output_format}")
                            mime = "application/pdf" if output_format == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            st.download_button(
                                f"⬇️ Download {fname}",
                                data=file_bytes,
                                file_name=fname,
                                mime=mime,
                                use_container_width=True,
                            )
                    else:
                        detail = resp.json().get("detail", resp.text)
                        st.error(f"API Error ({resp.status_code}): {detail}")

                except requests.exceptions.ReadTimeout:
                    st.error("⏱️ The AI provider took too long to respond. Try a faster model or try again.")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot connect to the API. Make sure FastAPI is running: `uvicorn app.main:app --port 8000`")
                except Exception as e:
                    st.error(f"Unexpected error: {e}")

# ── Footer ───────────────────────────────────────────────────────────
st.divider()
st.markdown(
    "<div style='text-align:center; color:#888; font-size:12px;'>"
    "Resume AI v1.0 – Powered by AI. Your data stays local."
    "</div>",
    unsafe_allow_html=True,
)

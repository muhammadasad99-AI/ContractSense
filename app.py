"""
app.py
Main Streamlit entry point for the AI-Powered Contract & Legal Document Risk Analyzer.
Ties together auth, document processing, AI analysis, semantic search, reporting,
the insights dashboard, and the admin panel.
"""

import streamlit as st

import database as db
import auth
import document_processor as dp
import ai_analyzer
import semantic_search
import report_generator
import dashboard
import admin_panel
from config import APP_NAME, APP_ICON

st.set_page_config(page_title=APP_NAME, page_icon=APP_ICON, layout="wide")

# ---------------------------------------------------------------------------
# Init
# ---------------------------------------------------------------------------
db.init_db()
auth.ensure_default_admin()

if "user" not in st.session_state:
    st.session_state.user = None
if "doc_index_cache" not in st.session_state:
    st.session_state.doc_index_cache = {}  # document_id -> DocumentIndex


def _inject_dark_theme():
    st.markdown("""
        <style>
        .risk-badge {
            display: inline-block; padding: 4px 12px; border-radius: 12px;
            font-weight: 600; font-size: 0.85rem;
        }
        .risk-low { background-color: #1e5631; color: #d4f7dc; }
        .risk-medium { background-color: #7a5c00; color: #fff3cd; }
        .risk-high { background-color: #7a2e00; color: #ffe0cc; }
        .risk-critical { background-color: #6b0f1a; color: #ffd6db; }

        div[data-testid="stExpander"] {
            border: 1px solid rgba(250, 250, 250, 0.15);
            border-radius: 10px;
        }

        div[data-testid="stMetricLabel"] {
            font-size: 0.85rem;
            opacity: 0.75;
        }

        section[data-testid="stSidebar"] div.stRadio > label {
            font-weight: 600;
        }
        </style>
    """, unsafe_allow_html=True)


_inject_dark_theme()


def _severity_badge(severity: str) -> str:
    cls = {"Low": "risk-low", "Medium": "risk-medium", "High": "risk-high", "Critical": "risk-critical"}.get(severity, "risk-low")
    return f'<span class="risk-badge {cls}">{severity}</span>'


# ---------------------------------------------------------------------------
# Auth screens
# ---------------------------------------------------------------------------

def render_login_register():
    st.title(f"{APP_ICON} {APP_NAME}")
    st.caption("Upload contracts. Get AI-powered risk analysis, summaries, and reports in seconds.")

    tab_login, tab_register = st.tabs(["Log In", "Register"])

    with tab_login:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log In", use_container_width=True)
            if submitted:
                success, result = auth.login_user(username, password)
                if success:
                    st.session_state.user = result
                    db.log_action(result["id"], "login")
                    st.rerun()
                else:
                    st.error(result)
        st.caption("The App is build by Muhammad Asad. you can contact me at muhammad.asadafridi99@gamil.com")
    with tab_register:
        with st.form("register_form"):
            full_name = st.text_input("Full Name")
            username = st.text_input("Choose a Username")
            email = st.text_input("Email")
            password = st.text_input("Choose a Password", type="password")
            submitted = st.form_submit_button("Create Account", use_container_width=True)
            if submitted:
                success, message = auth.register_user(username, email, password, full_name)
                if success:
                    st.success(message)
                else:
                    st.error(message)


# ---------------------------------------------------------------------------
# Core feature: Upload & Analyze
# ---------------------------------------------------------------------------

def render_upload_and_analyze():
    st.subheader("📄 Upload & Analyze a Document")

    uploaded_file = st.file_uploader("Upload a contract (PDF, DOCX, or TXT)", type=["pdf", "docx", "txt"])

    if uploaded_file is not None:
        is_valid, message = dp.validate_file(uploaded_file)
        if not is_valid:
            st.error(message)
            return

        if st.button("🔍 Analyze Document", type="primary"):
            with st.spinner("Extracting text..."):
                try:
                    text = dp.extract_text(uploaded_file)
                except ValueError as e:
                    st.error(str(e))
                    return

            document_id = db.save_document(
                st.session_state.user["id"], uploaded_file.name,
                uploaded_file.name.split(".")[-1], text
            )

            with st.spinner("Running AI extraction..."):
                extraction = ai_analyzer.extract_contract_fields(text)

            with st.spinner("Detecting risks..."):
                findings = ai_analyzer.detect_risks(text)
                risk_score = ai_analyzer.compute_overall_risk_score(findings)

            with st.spinner("Generating summary..."):
                summary = ai_analyzer.generate_summary(text)

            analysis_id = db.save_analysis(document_id, extraction, summary, risk_score)
            db.save_risk_findings(analysis_id, findings)
            db.log_action(st.session_state.user["id"], "document_analyzed", uploaded_file.name)

            st.session_state["last_document_id"] = document_id
            st.success("Analysis complete! See results below or check Document History.")
            st.rerun()

    if st.session_state.get("last_document_id"):
        st.markdown("---")
        render_analysis_results(st.session_state["last_document_id"])


def render_analysis_results(document_id: int):
    document = db.get_document(document_id)
    analysis = db.get_analysis_for_document(document_id)
    if not document or not analysis:
        st.info("No analysis found for this document.")
        return

    st.markdown(f"### Results: {document['filename']}")

    score = analysis["overall_risk_score"]
    score_color = "🟢" if score < 30 else "🟡" if score < 60 else "🟠" if score < 80 else "🔴"
    st.metric("Overall Risk Score", f"{score} / 100", help="0 = minimal risk, 100 = critical risk")
    st.markdown(f"{score_color} Risk level based on {len(analysis['findings'])} detected finding(s).")

    tab_overview, tab_risks, tab_summary, tab_search, tab_report = st.tabs(
        ["📋 Contract Overview", "⚠️ Risk Findings", "📝 AI Summary", "🔎 Ask the Document", "📤 Export Report"]
    )

    with tab_overview:
        import json
        c1, c2 = st.columns(2)
        with c1:
            st.write("**Contract Type:**", analysis.get("contract_type") or "—")
            st.write("**Parties:**", ", ".join(json.loads(analysis.get("parties") or "[]")))
            st.write("**Effective Date:**", analysis.get("effective_date") or "—")
            st.write("**Expiry Date:**", analysis.get("expiry_date") or "—")
        with c2:
            st.write("**Payment Terms:**", analysis.get("payment_terms") or "—")
            st.write("**Renewal Clause:**", analysis.get("renewal_clause") or "—")
            st.write("**Confidentiality Clause:**", analysis.get("confidentiality_clause") or "—")
            st.write("**Termination Clause:**", analysis.get("termination_clause") or "—")

        responsibilities = json.loads(analysis.get("responsibilities") or "[]")
        if responsibilities:
            st.write("**Responsibilities:**")
            for r in responsibilities:
                st.write(f"- {r}")

    with tab_risks:
        if analysis["findings"]:
            for f in analysis["findings"]:
                st.markdown(
                    f"{_severity_badge(f['severity'])} &nbsp; **{f['risk_type']}** — "
                    f"{f['description']} &nbsp; *(confidence: {f['confidence']*100:.0f}%)*",
                    unsafe_allow_html=True,
                )
                st.caption(f['explanation'])
                st.markdown("---")
        else:
            st.success("No significant risks detected.")

    with tab_summary:
        import json
        st.write("**Executive Summary**")
        st.write(analysis.get("executive_summary") or "—")

        st.write("**Key Obligations**")
        for item in json.loads(analysis.get("key_obligations") or "[]"):
            st.write(f"- {item}")

        st.write("**Important Dates**")
        for item in json.loads(analysis.get("important_dates") or "[]"):
            st.write(f"- {item}")

        st.write("**Recommended Actions**")
        for item in json.loads(analysis.get("recommended_actions") or "[]"):
            st.write(f"- {item}")

    with tab_search:
        st.write("Ask a natural-language question about this document:")
        question = st.text_input(
            "Your question",
            placeholder="e.g. What are the termination conditions?",
            key=f"search_q_{document_id}",
        )
        if st.button("Search", key=f"search_btn_{document_id}"):
            if document_id not in st.session_state.doc_index_cache:
                with st.spinner("Building semantic index (first query only)..."):
                    st.session_state.doc_index_cache[document_id] = semantic_search.build_index_for_document(document["raw_text"])
            index = st.session_state.doc_index_cache[document_id]

            with st.spinner("Searching document and generating answer..."):
                relevant_chunks = index.search(question, top_k=4)
                answer = ai_analyzer.answer_question_with_context(question, relevant_chunks)

            st.markdown("**Answer:**")
            st.write(answer)
            with st.expander("Show retrieved excerpts"):
                for i, chunk in enumerate(relevant_chunks):
                    st.markdown(f"**Excerpt {i+1}:**")
                    st.caption(chunk)

    with tab_report:
        st.write("Export the full risk assessment as a report:")
        c1, c2 = st.columns(2)
        with c1:
            pdf_bytes = report_generator.build_pdf_report(document["filename"], analysis)
            st.download_button(
                "⬇️ Download PDF Report", data=pdf_bytes,
                file_name=f"{document['filename']}_risk_report.pdf",
                mime="application/pdf", use_container_width=True,
            )
        with c2:
            docx_bytes = report_generator.build_docx_report(document["filename"], analysis)
            st.download_button(
                "⬇️ Download DOCX Report", data=docx_bytes,
                file_name=f"{document['filename']}_risk_report.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )


# ---------------------------------------------------------------------------
# Document History
# ---------------------------------------------------------------------------

def render_history():
    st.subheader("🗂️ Document History")
    docs = db.get_documents_for_user(st.session_state.user["id"])
    if not docs:
        st.info("You haven't analyzed any documents yet.")
        return

    for d in docs:
        analysis = db.get_analysis_for_document(d["id"])
        score = analysis["overall_risk_score"] if analysis else None
        label = f"{d['filename']} — uploaded {d['uploaded_at'][:10]}"
        if score is not None:
            label += f" — risk score: {score}/100"
        with st.expander(label):
            if st.button("View Full Analysis", key=f"view_{d['id']}"):
                st.session_state["last_document_id"] = d["id"]
                st.session_state["nav"] = "Upload & Analyze"
                st.rerun()


# ---------------------------------------------------------------------------
# Account Settings (shared by admin and regular users)
# ---------------------------------------------------------------------------

def render_account_settings():
    st.subheader("👤 My Account")
    user = st.session_state.user

    c1, c2 = st.columns(2)
    with c1:
        st.write("**Username:**", user["username"])
        st.write("**Full Name:**", user["full_name"] or "—")
    with c2:
        st.write("**Email:**", user["email"])
        st.write("**Role:**", user["role"].capitalize())

    st.markdown("---")
    st.markdown("**Change Password**")

    with st.form("change_password_form", clear_on_submit=True):
        current_pw = st.text_input("Current Password", type="password")
        new_pw = st.text_input("New Password", type="password")
        confirm_pw = st.text_input("Confirm New Password", type="password")
        submitted = st.form_submit_button("Update Password", type="primary")

        if submitted:
            if not current_pw or not new_pw or not confirm_pw:
                st.error("All fields are required.")
            elif new_pw != confirm_pw:
                st.error("New passwords don't match.")
            else:
                success, message = auth.change_password(user["id"], current_pw, new_pw)
                if success:
                    db.log_action(user["id"], "password_changed")
                    st.success(message)
                else:
                    st.error(message)


# ---------------------------------------------------------------------------
# Main navigation
# ---------------------------------------------------------------------------

def render_main_app():
    user = st.session_state.user

    with st.sidebar:
        st.title(f"{APP_ICON} {APP_NAME}")
        st.write(f"Logged in as **{user['full_name'] or user['username']}** ({user['role']})")

        nav_options = ["Upload & Analyze", "Document History", "Insights Dashboard", "My Account"]
        if auth.is_admin(user):
            nav_options.append("Admin Panel")

        default_nav = st.session_state.get("nav", "Upload & Analyze")
        nav = st.radio("Navigate", nav_options, index=nav_options.index(default_nav) if default_nav in nav_options else 0)
        st.session_state["nav"] = nav

        st.markdown("---")
        if st.button("Log Out", use_container_width=True):
            db.log_action(user["id"], "logout")
            st.session_state.user = None
            st.session_state.pop("last_document_id", None)
            st.rerun()

    if nav == "Upload & Analyze":
        render_upload_and_analyze()
    elif nav == "Document History":
        render_history()
    elif nav == "Insights Dashboard":
        dashboard.render_dashboard(user_id=user["id"])
    elif nav == "My Account":
        render_account_settings()
    elif nav == "Admin Panel" and auth.is_admin(user):
        admin_panel.render_admin_panel()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if st.session_state.user is None:
    render_login_register()
else:
    render_main_app()
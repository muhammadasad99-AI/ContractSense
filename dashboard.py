"""
dashboard.py
Renders the AI Insights Dashboard: totals, average risk score, high-risk documents,
frequently detected risk types, and processing history — using Plotly for visuals.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

import database as db


def render_dashboard(user_id=None, is_admin_view=False):
    st.subheader("📊 AI Insights Dashboard")

    if is_admin_view:
        analyses = db.get_all_analyses()
        findings = db.get_all_risk_findings()
    else:
        docs = db.get_documents_for_user(user_id)
        doc_ids = {d["id"] for d in docs}
        analyses = [a for a in db.get_all_analyses() if a["document_id"] in doc_ids]
        findings = [f for f in db.get_all_risk_findings() if f["analysis_id"] in {a["id"] for a in analyses}]

    if not analyses:
        st.info("No documents analyzed yet. Upload a document to see insights here.")
        return

    df = pd.DataFrame(analyses)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Documents", len(df))
    col2.metric("Average Risk Score", f"{df['overall_risk_score'].mean():.1f} / 100")
    high_risk_count = (df["overall_risk_score"] >= 60).sum()
    col3.metric("High-Risk Documents", int(high_risk_count))
    col4.metric("Total Risk Findings", len(findings))

    st.markdown("---")

    left, right = st.columns(2)

    with left:
        st.markdown("**Risk Score Distribution**")
        fig = px.histogram(
            df, x="overall_risk_score", nbins=10,
            labels={"overall_risk_score": "Risk Score"},
            color_discrete_sequence=["#E74C3C"],
        )
        fig.update_layout(template="plotly_dark", height=350, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.markdown("**Frequently Detected Risk Types**")
        if findings:
            fdf = pd.DataFrame(findings)
            counts = fdf["risk_type"].value_counts().reset_index()
            counts.columns = ["Risk Type", "Count"]
            fig2 = px.bar(
                counts, x="Count", y="Risk Type", orientation="h",
                color_discrete_sequence=["#3498DB"],
            )
            fig2.update_layout(template="plotly_dark", height=350, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No risk findings recorded yet.")

    st.markdown("**Processing History**")
    history_df = df[["filename", "contract_type", "overall_risk_score", "analyzed_at"]].copy()
    history_df.columns = ["Document", "Contract Type", "Risk Score", "Analyzed At"]
    st.dataframe(history_df.sort_values("Analyzed At", ascending=False), use_container_width=True, hide_index=True)
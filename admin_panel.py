"""
admin_panel.py
Admin-only views: user management, processing statistics, AI usage monitoring,
document oversight, and system logs.
"""

import streamlit as st
import pandas as pd

import database as db
import dashboard


def render_admin_panel():
    st.header("🛠️ Admin Panel")

    tab_users, tab_stats, tab_docs, tab_logs = st.tabs(
        ["User Management", "Processing Statistics", "All Documents", "System Logs"]
    )

    with tab_users:
        st.subheader("Manage Users")
        users = db.get_all_users()
        udf = pd.DataFrame(users)
        st.dataframe(udf, use_container_width=True, hide_index=True)

        st.markdown("**Update a user**")
        if users:
            usernames = [u["username"] for u in users]
            selected = st.selectbox("Select user", usernames, key="admin_select_user")
            selected_user = next(u for u in users if u["username"] == selected)

            c1, c2 = st.columns(2)
            with c1:
                new_role = st.selectbox(
                    "Role", ["user", "admin"],
                    index=0 if selected_user["role"] == "user" else 1,
                    key="admin_role_select",
                )
                if st.button("Update Role"):
                    db.set_user_role(selected_user["id"], new_role)
                    db.log_action(None, "role_change", f"{selected} -> {new_role}")
                    st.success(f"Updated {selected}'s role to {new_role}.")
                    st.rerun()
            with c2:
                is_active = bool(selected_user["is_active"])
                toggle_label = "Deactivate User" if is_active else "Activate User"
                if st.button(toggle_label):
                    db.set_user_active(selected_user["id"], not is_active)
                    db.log_action(None, "status_change", f"{selected} active={not is_active}")
                    st.success(f"{selected} is now {'inactive' if is_active else 'active'}.")
                    st.rerun()

    with tab_stats:
        dashboard.render_dashboard(is_admin_view=True)

    with tab_docs:
        st.subheader("All Uploaded Documents")
        docs = db.get_all_documents()
        if docs:
            ddf = pd.DataFrame(docs)[["id", "username", "filename", "file_type", "uploaded_at"]]
            ddf.columns = ["ID", "Uploaded By", "Filename", "Type", "Uploaded At"]
            st.dataframe(ddf, use_container_width=True, hide_index=True)
        else:
            st.info("No documents uploaded yet.")

    with tab_logs:
        st.subheader("System Logs")
        logs = db.get_logs()
        if logs:
            ldf = pd.DataFrame(logs)
            st.dataframe(ldf, use_container_width=True, hide_index=True)
        else:
            st.info("No log entries yet.")
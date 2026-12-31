
import re
from datetime import date

import streamlit as st
from supabase import create_client


# --------------------------------------------------
# PAGE SETTINGS
# --------------------------------------------------
st.set_page_config(
    page_title="PARTH INVEST | IPO Research",
    page_icon="📈",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #f5f8ff;
}
.block-container {
    padding-top: 2rem;
}
h1, h2, h3 {
    color: #174ea6;
}
[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #e3eaf7;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SUPABASE CONNECTION
# --------------------------------------------------
@st.cache_data
def get_supabase_settings():
    return (
        st.secrets["supabase"]["url"],
        st.secrets["supabase"]["key"]
    )


try:
    SUPABASE_URL, SUPABASE_KEY = get_supabase_settings()
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception as error:
    st.error("Supabase connection settings are missing or incorrect.")
    st.info("Check Settings → Secrets in your Streamlit app.")
    st.stop()


# Restore this browser session's login
if (
    st.session_state.get("access_token")
    and st.session_state.get("refresh_token")
):
    try:
        supabase.auth.set_session(
            st.session_state["access_token"],
            st.session_state["refresh_token"]
        )
    except Exception:
        st.session_state.pop("access_token", None)
        st.session_state.pop("refresh_token", None)
        st.session_state.pop("profile", None)


def save_login_session(auth_session):
    st.session_state["access_token"] = auth_session.access_token
    st.session_state["refresh_token"] = auth_session.refresh_token


def get_profile(email):
    result = (
        supabase.table("profiles")
        .select("*")
        .eq("email", email)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def make_slug(company_name):
    slug = re.sub(r"[^a-z0-9]+", "-", company_name.lower()).strip("-")
    return slug


def logout():
    try:
        supabase.auth.sign_out()
    except Exception:
        pass

    for key in ["access_token", "refresh_token", "profile"]:
        st.session_state.pop(key, None)

    st.rerun()


# --------------------------------------------------
# HEADER
# --------------------------------------------------
st.title("📈 PARTH INVEST")
st.caption("IPO Research & Analysis Platform")
st.divider()


# --------------------------------------------------
# LOGIN / REGISTRATION
# --------------------------------------------------
if "profile" not in st.session_state:

    login_tab, register_tab = st.tabs(["Investor / Admin Login", "Investor Registration"])

    with login_tab:
        st.subheader("Login")

        with st.form("login_form"):
            login_email = st.text_input("Gmail / Email")
            login_password = st.text_input("Password", type="password")
            login_submit = st.form_submit_button("Login", use_container_width=True)

        if login_submit:
            if not login_email or not login_password:
                st.warning("Please enter your email and password.")
            else:
                try:
                    response = supabase.auth.sign_in_with_password({
                        "email": login_email.strip().lower(),
                        "password": login_password
                    })

                    if response.session:
                        save_login_session(response.session)

                    profile = get_profile(login_email.strip().lower())

                    if not profile:
                        st.error("Profile not found. Please contact the administrator.")
                    else:
                        st.session_state["profile"] = profile
                        st.rerun()

                except Exception:
                    st.error("Login failed. Please check your email and password.")

    with register_tab:
        st.subheader("Create Investor Account")
        st.write("Register with your Gmail or another email address.")

        with st.form("register_form"):
            full_name = st.text_input("Full Name")
            register_email = st.text_input("Gmail / Email")
            register_password = st.text_input("Create Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")
            register_submit = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if register_submit:
            if not full_name.strip() or not register_email.strip():
                st.warning("Please enter your name and email.")
            elif len(register_password) < 6:
                st.warning("Password must contain at least 6 characters.")
            elif register_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                try:
                    response = supabase.auth.sign_up({
                        "email": register_email.strip().lower(),
                        "password": register_password,
                        "options": {
                            "data": {
                                "full_name": full_name.strip()
                            }
                        }
                    })

                    if response.session:
                        save_login_session(response.session)

                    st.success(
                        "Registration submitted. Please verify your email if "
                        "Supabase asks you to, then wait for admin approval."
                    )

                except Exception:
                    st.error(
                        "Registration could not be completed. "
                        "Check the email or try another password."
                    )

    st.caption("© 2026 PARTH INVEST. All rights reserved.")
    st.stop()


# --------------------------------------------------
# LOGGED-IN USER
# --------------------------------------------------
profile = st.session_state["profile"]
user_email = profile.get("email", "")
user_role = profile.get("role", "investor")
approval_status = profile.get("approval_status", "pending")

top_left, top_right = st.columns([4, 1])
with top_left:
    st.write(f"Welcome, **{profile.get('full_name') or user_email}**")
with top_right:
    if st.button("Logout", use_container_width=True):
        logout()


# --------------------------------------------------
# ACCESS CHECK
# --------------------------------------------------
if approval_status != "approved":
    st.warning(f"Your account status is: {approval_status.upper()}")
    st.info("Your account must be approved by the PARTH INVEST administrator.")
    st.stop()


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------
if user_role == "admin":

    st.header("🔐 Admin Dashboard")

    admin_tab1, admin_tab2, admin_tab3 = st.tabs([
        "IPO Management",
        "Investor Approvals",
        "Published IPOs"
    ])

    # IPO ADD / EDIT / DELETE
    with admin_tab1:
        st.subheader("Add or Update IPO")

        try:
            ipo_result = (
                supabase.table("ipos")
                .select("*")
                .order("id", desc=True)
                .execute()
            )
            all_ipos = ipo_result.data or []
        except Exception as error:
            st.error(f"Could not load IPOs: {error}")
            all_ipos = []

        ipo_choices = {"➕ Add New IPO": None}
        for ipo in all_ipos:
            ipo_choices[
                f"{ipo['company_name']} (ID: {ipo['id']})"
            ] = ipo

        selected_label = st.selectbox(
            "Choose IPO to edit or add a new IPO",
            list(ipo_choices.keys())
        )
        selected_ipo = ipo_choices[selected_label]

        default_name = selected_ipo.get("company_name", "") if selected_ipo else ""
        default_type = selected_ipo.get("ipo_type", "Mainboard") if selected_ipo else "Mainboard"
        default_price = selected_ipo.get("price_band", "") if selected_ipo else ""
        default_lot = selected_ipo.get("lot_size") if selected_ipo else 1
        default_issue = selected_ipo.get("issue_size", "") if selected_ipo else ""
        default_gmp = selected_ipo.get("gmp", "") if selected_ipo else ""
        default_status = selected_ipo.get("status", "Upcoming") if selected_ipo else "Upcoming"
        default_description = selected_ipo.get("description", "") if selected_ipo else ""
        default_financial = selected_ipo.get("financial_analysis", "") if selected_ipo else ""
        default_risks = selected_ipo.get("risk_factors", "") if selected_ipo else ""
        default_recommendation = selected_ipo.get("recommendation", "Neutral") if selected_ipo else "Neutral"
        default_published = selected_ipo.get("is_published", False) if selected_ipo else False

        with st.form("ipo_form"):
            company_name = st.text_input("Company Name", value=default_name)

            ipo_type = st.selectbox(
                "IPO Type",
                ["Mainboard", "SME"],
                index=0 if default_type == "Mainboard" else 1
            )

            date1, date2, date3 = st.columns(3)
            with date1:
                open_date = st.date_input("Opening Date", value=date.today())
            with date2:
                close_date = st.date_input("Closing Date", value=date.today())
            with date3:
                listing_date = st.date_input("Listing Date", value=date.today())

            price_band = st.text_input("Price Band", value=default_price)
            lot_size = st.number_input(
                "Lot Size",
                min_value=1,
                value=max(1, int(default_lot or 1))
            )
            issue_size = st.text_input("Issue Size", value=default_issue)
            gmp = st.text_input("GMP (manual update)", value=default_gmp)

            status_options = ["Upcoming", "Open", "Closed", "Listed"]
            status_index = (
                status_options.index(default_status)
                if default_status in status_options else 0
            )
            status = st.selectbox("IPO Status", status_options, index=status_index)

            description = st.text_area("Company / Business Overview", value=default_description)
            financial_analysis = st.text_area("Financial Analysis", value=default_financial)
            risk_factors = st.text_area("Risk Factors", value=default_risks)

            recommendation_options = ["Apply", "Neutral", "Avoid"]
            recommendation_index = (
                recommendation_options.index(default_recommendation)
                if default_recommendation in recommendation_options else 1
            )
            recommendation = st.selectbox(
                "Research Recommendation",
                recommendation_options,
                index=recommendation_index
            )

            is_published = st.checkbox(
                "Publish this IPO for approved investors",
                value=bool(default_published)
            )

            save_ipo = st.form_submit_button(
                "Save IPO",
                use_container_width=True
            )

        if save_ipo:
            if not company_name.strip():
                st.error("Company name is required.")
            elif close_date < open_date:
                st.error("Closing date cannot be before opening date.")
            else:
                ipo_data = {
                    "company_name": company_name.strip(),
                    "slug": make_slug(company_name),
                    "ipo_type": ipo_type,
                    "open_date": open_date.isoformat(),
                    "close_date": close_date.isoformat(),
                    "listing_date": listing_date.isoformat(),
                    "price_band": price_band.strip(),
                    "lot_size": int(lot_size),
                    "issue_size": issue_size.strip(),
                    "gmp": gmp.strip(),
                    "status": status,
                    "description": description.strip(),
                    "financial_analysis": financial_analysis.strip(),
                    "risk_factors": risk_factors.strip(),
                    "recommendation": recommendation,
                    "is_published": is_published
                }

                try:
                    if selected_ipo:
                        (
                            supabase.table("ipos")
                            .update(ipo_data)
                            .eq("id", selected_ipo["id"])
                            .execute()
                        )
                        st.success("IPO updated successfully.")
                    else:
                        (
                            supabase.table("ipos")
                            .insert(ipo_data)
                            .execute()
                        )
                        st.success("New IPO added successfully.")

                    st.rerun()

                except Exception as error:
                    st.error(f"Could not save IPO: {error}")

        if selected_ipo:
            if st.button("Delete Selected IPO", type="secondary"):
                try:
                    (
                        supabase.table("ipos")
                        .delete()
                        .eq("id", selected_ipo["id"])
                        .execute()
                    )
                    st.success("IPO deleted.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not delete IPO: {error}")

    # INVESTOR APPROVALS
    with admin_tab2:
        st.subheader("Investor Account Approvals")

        try:
            investor_result = (
                supabase.table("profiles")
                .select("*")
                .eq("role", "investor")
                .order("created_at", desc=True)
                .execute()
            )
            investors = investor_result.data or []

            if not investors:
                st.info("No investor accounts found.")
            else:
                for investor in investors:
                    with st.container(border=True):
                        st.write(f"**{investor.get('full_name') or 'Investor'}**")
                        st.write(investor.get("email", ""))
                        st.write(
                            f"Status: **{investor.get('approval_status', 'pending')}**"
                        )

                        approve_col, reject_col = st.columns(2)

                        with approve_col:
                            if st.button(
                                "Approve",
                                key=f"approve_{investor['id']}"
                            ):
                                (
                                    supabase.table("profiles")
                                    .update({"approval_status": "approved"})
                                    .eq("id", investor["id"])
                                    .execute()
                                )
                                st.success("Investor approved.")
                                st.rerun()

                        with reject_col:
                            if st.button(
                                "Reject",
                                key=f"reject_{investor['id']}"
                            ):
                                (
                                    supabase.table("profiles")
                                    .update({"approval_status": "rejected"})
                                    .eq("id", investor["id"])
                                    .execute()
                                )
                                st.warning("Investor rejected.")
                                st.rerun()

        except Exception as error:
            st.error(f"Could not load investor accounts: {error}")

    # PUBLISHED IPO LIST
    with admin_tab3:
        st.subheader("All IPO Records")
        try:
            result = (
                supabase.table("ipos")
                .select("*")
                .order("id", desc=True)
                .execute()
            )
            if result.data:
                st.dataframe(result.data, use_container_width=True)
            else:
                st.info("No IPOs have been added yet.")
        except Exception as error:
            st.error(f"Could not load IPO records: {error}")


# --------------------------------------------------
# INVESTOR DASHBOARD
# --------------------------------------------------
else:
    st.header("Investor Dashboard")

    try:
        result = (
            supabase.table("ipos")
            .select("*")
            .eq("is_published", True)
            .order("open_date", desc=True)
            .execute()
        )
        investor_ipos = result.data or []
    except Exception as error:
        st.error(f"Could not load IPO information: {error}")
        investor_ipos = []

    if not investor_ipos:
        st.info("No IPOs have been published yet. Please check again later.")
    else:
        upcoming = sum(1 for ipo in investor_ipos if ipo["status"] == "Upcoming")
        open_count = sum(1 for ipo in investor_ipos if ipo["status"] == "Open")
        closed = sum(1 for ipo in investor_ipos if ipo["status"] in ["Closed", "Listed"])

        metric1, metric2, metric3 = st.columns(3)
        metric1.metric("Upcoming IPOs", upcoming)
        metric2.metric("Open IPOs", open_count)
        metric3.metric("Closed / Listed", closed)

        st.divider()

        filter_status = st.selectbox(
            "Filter IPOs",
            ["All", "Upcoming", "Open", "Closed", "Listed"]
        )

        for ipo in investor_ipos:
            if filter_status != "All" and ipo["status"] != filter_status:
                continue

            with st.container(border=True):
                st.subheader(ipo["company_name"])
                st.caption(f"{ipo.get('ipo_type', 'IPO')} | {ipo['status']}")

                c1, c2, c3 = st.columns(3)
                c1.write(f"**Price Band**\n\n{ipo.get('price_band') or 'Not updated'}")
                c2.write(f"**Lot Size**\n\n{ipo.get('lot_size') or 'Not updated'}")
                c3.write(f"**GMP**\n\n{ipo.get('gmp') or 'Not updated'}")

                st.write(
                    f"**Open:** {ipo.get('open_date') or 'Not updated'}  "
                    f" | **Close:** {ipo.get('close_date') or 'Not updated'}"
                )
                st.write(
                    f"**Listing Date:** {ipo.get('listing_date') or 'Not updated'}"
                )

                with st.expander("View IPO Research & Analysis"):
                    st.write("**Business Overview**")
                    st.write(ipo.get("description") or "Not available.")

                    st.write("**Financial Analysis**")
                    st.write(ipo.get("financial_analysis") or "Not available.")

                    st.write("**Risk Factors**")
                    st.write(ipo.get("risk_factors") or "Not available.")

                    st.write("**PARTH INVEST Research View**")
                    st.write(ipo.get("recommendation") or "Not updated.")

st.divider()
st.caption("© 2026 PARTH INVEST | IPO Research & Analysis Platform")

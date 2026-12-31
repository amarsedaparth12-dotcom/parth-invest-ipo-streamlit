
import streamlit as st

st.set_page_config(
    page_title="PARTH INVEST | IPO Research",
    page_icon="📈",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #f5f8ff;
}
.main-title {
    color: #174ea6;
    font-size: 42px;
    font-weight: 800;
}
.subtitle {
    color: #53657d;
    font-size: 18px;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="main-title">PARTH INVEST</div>',
    unsafe_allow_html=True
)
st.markdown(
    '<div class="subtitle">IPO Research & Analysis Platform</div>',
    unsafe_allow_html=True
)

st.divider()

st.subheader("Welcome to PARTH INVEST")

col1, col2, col3 = st.columns(3)

with col1:
    st.info("📊 IPO Research")

with col2:
    st.info("📈 IPO Analysis")

with col3:
    st.info("🔐 Investor Dashboard")

st.write("Your IPO research platform is being prepared.")

st.caption("© 2026 PARTH INVEST. All rights reserved.")

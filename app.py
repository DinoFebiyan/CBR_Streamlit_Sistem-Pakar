import streamlit as st
from page import main_page, pakar_page

if "page" not in st.session_state:
    st.session_state.page = "main"

if st.session_state.page == "main":
    main_page()
elif st.session_state.page == "pakar":
    pakar_page()
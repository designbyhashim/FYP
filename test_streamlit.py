
import streamlit as st

st.set_page_config(
    page_title="GraduPredict Test",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 GraduPredict")
st.header("Streamlit is Working!")

st.success("Your web application is displaying content successfully.")

st.write("This is a test page for GraduPredict.")

name = st.text_input("Enter your name")

if st.button("Submit"):
    st.success(f"Welcome, {name}!")

from pathlib import Path

import streamlit as st


PROJECT_DIR = Path(__file__).resolve().parent
UPLOADS_DIR = PROJECT_DIR / "TestDataUploads"
UPLOADS_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="WeAR Wardrobe", page_icon="W", layout="wide")

st.title("WeAR Wardrobe")

page = st.sidebar.radio(
    "Navigate",
    ["Add Clothes", "My Wardrobe", "Outfit Suggestions", "Settings"],
)

if page == "Add Clothes":
    st.header("Add Clothes")
    st.write("Add clothing items to your local wardrobe.")
elif page == "My Wardrobe":
    st.header("My Wardrobe")
    st.write("Your saved clothing items will appear here.")
elif page == "Outfit Suggestions":
    st.header("Outfit Suggestions")
    st.write("Outfit ideas based on your wardrobe will appear here.")
else:
    st.header("Settings")
    st.write("Wardrobe app settings will appear here.")

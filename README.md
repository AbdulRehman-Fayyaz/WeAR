# WeAR - your local wardrobe assistant by ARF

WeAR is being built as a private wardrobe assistant that will run on your own
computer. The long-term plan is to use Ollama for local AI, Streamlit for the
browser interface, and SQLite for saved wardrobe and event information.

## What works today

This project is still being built step by step. At this stage, it contains the
database structure and helper code, but it does **not** have the wardrobe app
screen yet.

You can install the Python packages and run the database tests. There is no
`app.py` yet, so `streamlit run app.py` will not work at this stage. The Ollama
models are not needed for the current database tests.


# WeAR — your local wardrobe assistant

WeAR helps you organize clothes, track laundry, and plan today's outfits.
It runs on your own computer. Your wardrobe database and photos stay on
that computer, and AI features use Ollama running locally.

## Add clothes

Start WeAR with `run_app.bat` and select a locally installed, vision-capable Ollama model in
Settings. Ollama 0.40.15 or newer must be running for local-only image analysis.
In Add Clothes, select one or more JPG, PNG, or WebP photos and click
**Analyze and Save**. Each successful photo is saved in `uploads/`, and its
image path and AI-generated details are stored in `wardrobe.db`. New clothing
categories are added automatically. Failed photos are reported separately.
When starting manually, use `py -m streamlit run app.py --server.address 127.0.0.1`
to keep the app accessible only from your computer.

Both `uploads/` and `*.db` are ignored by Git. Git does not ignore files that
were already tracked. If the project is in OneDrive or another synced folder,
that service may still sync your photos and database.
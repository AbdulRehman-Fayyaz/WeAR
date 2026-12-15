from pathlib import Path
import sqlite3
from uuid import uuid4

import httpx
import ollama
from PIL import Image
import streamlit as st

from ai_helper import analyze_clothing_image, get_installed_models, matches_category, suggest_outfit
from database import (
    UPLOADS_DIR,
    clear_all_data,
    create_category,
    get_categories,
    get_category_details,
    get_clean_clothes_for_categories,
    get_clothing_descriptions,
    get_clothing_items,
    get_vision_model,
    increment_wear_count,
    initialize_database,
    move_matching_item,
    save_clothing_item,
    set_clothing_laundry_status,
    set_vision_model,
    update_clothing_category,
    update_category,
)


PROJECT_DIR = Path(__file__).resolve().parent
UPLOADS_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="WeAR Wardrobe", page_icon="W", layout="wide")
initialize_database()

st.markdown(
    """
    <style>
    .stApp, [data-testid="stAppViewContainer"] {
        background: #f5f7f3;
        color: #20332f;
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] {
        max-width: 1180px;
        padding: 2rem 2rem 3rem;
    }
    .wear-dashboard {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        color: #20332f;
    }
    .wear-topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding-bottom: 1.5rem;
        border-bottom: 1px solid #dfe7df;
    }
    .wear-brand { display: flex; align-items: center; gap: .75rem; }
    .wear-brand-mark {
        display: grid;
        place-items: center;
        width: 42px;
        height: 42px;
        border-radius: 14px;
        background: #294d42;
        color: #fff;
        font-size: 1.3rem;
        font-weight: 800;
    }
    .wear-brand-name { font-size: 1.25rem; font-weight: 750; letter-spacing: -.04em; }
    .wear-brand-caption { color: #74877e; font-size: .73rem; }
    .wear-local {
        border: 1px solid #d9e6da;
        border-radius: 99px;
        padding: .45rem .8rem;
        color: #47705a;
        background: #edf5eb;
        font-size: .75rem;
        font-weight: 650;
    }
    .wear-intro { padding: 2.2rem 0 1.7rem; }
    .wear-eyebrow {
        color: #66836e;
        font-size: .7rem;
        font-weight: 750;
        letter-spacing: .14em;
        text-transform: uppercase;
    }
    .wear-dashboard h1 {
        color: #20332f;
        font-size: clamp(2.2rem, 5vw, 3.5rem);
        line-height: 1.1;
        letter-spacing: -.055em;
        margin: .55rem 0 .65rem;
        padding: 0;
    }
    .wear-intro p { color: #687b72; font-size: 1rem; margin: 0; }
    .wear-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }
    .wear-card {
        display: flex;
        flex-direction: column;
        min-height: 205px;
        padding: 1.35rem 1.5rem;
        border: 1px solid #e2eae1;
        border-radius: 20px;
        background: #fff;
        box-shadow: 0 8px 26px rgba(34, 60, 45, .035);
    }
    .wear-card-top { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
    .wear-icon {
        display: grid;
        place-items: center;
        width: 44px;
        height: 44px;
        border-radius: 14px;
        color: #3e6952;
        background: #e8f2e7;
    }
    .wear-icon svg { width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    .wear-icon.peach { color: #a45b48; background: #faeee8; }
    .wear-icon.lavender { color: #78619c; background: #f0ecf7; }
    .wear-icon.blue { color: #53738b; background: #eaf1f5; }
    .wear-status { color: #83938a; font-size: .7rem; font-weight: 650; letter-spacing: .04em; text-transform: uppercase; }
    .wear-dashboard h2 { color: #20332f; font-size: 1.2rem; letter-spacing: -.025em; margin: 1rem 0 .35rem; padding: 0; }
    .wear-card p { color: #708178; font-size: .9rem; line-height: 1.5; margin: 0; }
    .wear-card-note { margin-top: auto; padding-top: 1rem; color: #73917a; font-size: .75rem; font-weight: 650; }
    @media (max-width: 640px) {
        [data-testid="stMainBlockContainer"] { padding: 1rem 1rem 2rem; }
        .wear-intro { padding: 1.6rem 0 1.3rem; }
        .wear-grid { grid-template-columns: 1fr; }
        .wear-card { min-height: 180px; }
    }
    </style>
    <main class="wear-dashboard">
        <div class="wear-topbar">
            <div class="wear-brand">
                <div class="wear-brand-mark" aria-hidden="true">W</div>
                <div>
                    <div class="wear-brand-name">WeAR</div>
                    <div class="wear-brand-caption">YOUR WARDROBE, SIMPLIFIED</div>
                </div>
            </div>
            <div class="wear-local">Made for your computer</div>
        </div>
        <div class="wear-intro">
            <div class="wear-eyebrow">A little more you, every day</div>
            <h1>Welcome to your wardrobe.</h1>
            <p>A calmer space for your clothes and the outfits you love.</p>
        </div>
        <div class="wear-grid">
            <section class="wear-card">
                <div class="wear-card-top">
                    <div class="wear-icon peach" aria-hidden="true">
                        <svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>
                    </div>
                    <span class="wear-status">Add below</span>
                </div>
                <h2>Add Clothes</h2>
                <p>Upload and analyze clothing photos below.</p>
                <div class="wear-card-note">Your collection starts here</div>
            </section>
            <section class="wear-card">
                <div class="wear-card-top">
                    <div class="wear-icon" aria-hidden="true">
                        <svg viewBox="0 0 24 24"><path d="m8 4 4 2 4-2 4 4-3 3v8H7v-8L4 8l4-4Z"/><path d="M10 5a2 2 0 0 0 4 0"/></svg>
                    </div>
                    <span class="wear-status">Your items</span>
                </div>
                <h2>My Wardrobe</h2>
                <p>Browse your clothing, update categories, and track wear and laundry.</p>
                <div class="wear-card-note">A home for your clothes</div>
            </section>
            <section class="wear-card">
                <div class="wear-card-top">
                    <div class="wear-icon lavender" aria-hidden="true">
                        <svg viewBox="0 0 24 24"><path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z"/><path d="M19 15v4M17 17h4"/></svg>
                    </div>
                    <span class="wear-status">Explore below</span>
                </div>
                <h2>Outfit Suggestions</h2>
                <p>Find fresh combinations from the pieces you already have.</p>
                <div class="wear-card-note">Ideas from your clean clothes</div>
            </section>
            <section class="wear-card">
                <div class="wear-card-top">
                    <div class="wear-icon blue" aria-hidden="true">
                        <svg viewBox="0 0 24 24"><path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/></svg>
                    </div>
                    <span class="wear-status">Configure below</span>
                </div>
                <h2>Settings</h2>
                <p>Choose your local Ollama vision model below.</p>
                <div class="wear-card-note">Your space, your preferences</div>
            </section>
        </div>
    </main>
    """,
    unsafe_allow_html=True,
)

st.subheader("Add Clothes")
st.caption("Choose one photo per item. Each successful item is saved immediately.")
if "upload_widget_version" not in st.session_state:
    st.session_state["upload_widget_version"] = uuid4().hex
uploaded_images = st.file_uploader(
    "Clothing photos",
    type=["jpg", "jpeg", "png", "webp"],
    accept_multiple_files=True,
    key=f"clothing_photos_{st.session_state['upload_widget_version']}",
)
if st.button("Analyze and Save", type="primary"):
    model_name = get_vision_model()
    if not uploaded_images:
        st.warning("Choose at least one clothing photo.")
    elif not model_name:
        st.warning("Choose a vision model in Settings first.")
    else:
        progress = st.progress(0, text="Preparing clothing photos...")
        for index, uploaded_image in enumerate(uploaded_images, start=1):
            image_path = UPLOADS_DIR / f"{uuid4().hex}{Path(uploaded_image.name).suffix.lower()}"
            created = False
            saved = False
            try:
                with image_path.open("xb") as image_file:
                    created = True
                    image_file.write(uploaded_image.getbuffer())
                with Image.open(image_path) as image:
                    image.verify()
                details = analyze_clothing_image(image_path, model_name, get_categories())
                save_clothing_item(
                    str(image_path.relative_to(PROJECT_DIR)),
                    details["category"],
                    details["color"],
                    details["style_description"],
                )
                saved = True
            except (
                OSError,
                sqlite3.Error,
                ConnectionError,
                httpx.HTTPError,
                ollama.RequestError,
                ollama.ResponseError,
                ValueError,
                Image.DecompressionBombError,
            ) as error:
                st.error(f"Could not save {uploaded_image.name}: {error}")
            finally:
                if created and not saved:
                    try:
                        image_path.unlink()
                    except OSError as cleanup_error:
                        st.error(f"Could not remove the failed upload {image_path.name}: {cleanup_error}")
            if saved:
                st.success(f"Saved {uploaded_image.name} as {details['category']}.")
            progress.progress(index / len(uploaded_images), text=f"Processed {index} of {len(uploaded_images)}")

st.subheader("My Wardrobe")


def save_wardrobe_category(item_id: int, widget_key: str) -> None:
    selected = st.session_state[widget_key]
    if selected != "Add a new category...":
        try:
            update_clothing_category(item_id, selected)
        except (ValueError, sqlite3.Error) as error:
            st.session_state[f"wardrobe_category_error_{item_id}"] = str(error)


filter_name = st.selectbox(
    "Show",
    ["All Clothes", "Clean Clothes Only", "In Laundry Basket"],
    key="wardrobe_filter",
)
clothing_items = get_clothing_items(filter_name)
if not clothing_items:
    st.info("No clothing items match this filter yet.")
else:
    category_names = get_categories()
    item_columns = st.columns(3)
    for index, item in enumerate(clothing_items):
        item_id = int(item["id"])
        item_category = str(item["category"])
        with item_columns[index % len(item_columns)]:
            st.markdown(f"#### {item['color']} {item_category}")
            stored_image = (PROJECT_DIR / str(item["image_path"])).resolve()
            try:
                stored_image.relative_to(UPLOADS_DIR.resolve())
            except ValueError:
                st.error("This item's saved image path is outside the uploads folder.")
            else:
                if stored_image.is_file():
                    st.image(str(stored_image), use_container_width=True)
                else:
                    st.warning("The saved image file is missing from uploads.")

            st.write(str(item["style_description"]))
            wear_count = int(item["wear_count"])
            wear_limit = int(item["max_wears_before_laundry"])
            st.write(f"Worn: {wear_count} / {wear_limit}")
            if wear_count >= wear_limit:
                st.warning("Suggested: Move to laundry basket!")
            if int(item["in_laundry"]):
                st.info("In laundry basket")
            else:
                st.caption("Clean")

            category_choices = sorted(
                set(category_names + [item_category]), key=str.casefold
            )
            category_choices.append("Add a new category...")
            category_widget_key = f"wardrobe_category_{item_id}"
            selected_before = st.session_state.get(category_widget_key)
            if st.session_state.pop(f"reset_wardrobe_category_{item_id}", False) or (
                selected_before is not None
                and selected_before != item_category
                and selected_before != "Add a new category..."
            ):
                st.session_state[category_widget_key] = item_category
            category_error = st.session_state.pop(f"wardrobe_category_error_{item_id}", None)
            if category_error:
                st.error(f"Could not update category: {category_error}")
            selected_category = st.selectbox(
                "Category",
                category_choices,
                index=category_choices.index(item_category),
                key=category_widget_key,
                on_change=save_wardrobe_category,
                args=(item_id, category_widget_key),
            )
            if selected_category == "Add a new category...":
                custom_category = st.text_input(
                    "New category",
                    key=f"wardrobe_new_category_{item_id}",
                )
                if st.button(
                    "Save new category",
                    key=f"save_category_{item_id}",
                    disabled=not custom_category.strip(),
                ):
                    try:
                        update_clothing_category(item_id, custom_category)
                    except (ValueError, sqlite3.Error) as error:
                        st.error(str(error))
                    else:
                        st.session_state[f"reset_wardrobe_category_{item_id}"] = True
                        st.rerun()

            if int(item["in_laundry"]):
                if st.button("Mark as Clean", key=f"mark_clean_{item_id}"):
                    try:
                        set_clothing_laundry_status(
                            item_id, in_laundry=False, expected_status=True
                        )
                    except ValueError as error:
                        st.error(str(error))
                    else:
                        st.rerun()
            else:
                wear_col, laundry_col = st.columns(2)
                with wear_col:
                    if st.button("+1 Wear", key=f"wear_{item_id}"):
                        try:
                            increment_wear_count(item_id)
                        except ValueError as error:
                            st.error(str(error))
                        else:
                            st.rerun()
                with laundry_col:
                    if st.button("Move to Laundry Basket", key=f"laundry_{item_id}"):
                        try:
                            set_clothing_laundry_status(
                                item_id, in_laundry=True, expected_status=False
                            )
                        except ValueError as error:
                            st.error(str(error))
                        else:
                            st.rerun()

st.subheader("Outfit Suggestions")
selected_categories = st.multiselect(
    "Categories to wear today",
    get_categories(),
    key="outfit_categories",
)
outfit_model = get_vision_model()
st.caption("Uses the model selected in Settings. Clothing descriptions stay on your computer.")
clean_items = get_clean_clothes_for_categories(selected_categories)
available_categories = {item["category"].casefold() for item in clean_items}
missing_categories = [
    category for category in selected_categories
    if category.casefold() not in available_categories
]
if missing_categories:
    st.warning(f"No clean clothes available for: {', '.join(missing_categories)}.")

if st.button("Suggest an Outfit", key="suggest_outfit"):
    st.session_state.pop("outfit_suggestion", None)
    if not selected_categories:
        st.warning("Choose at least one category.")
    elif missing_categories:
        st.warning("Choose categories with clean clothes before requesting an outfit.")
    elif not outfit_model:
        st.warning("Choose an Ollama model in Settings first.")
    else:
        try:
            with st.spinner("Ollama is choosing an outfit..."):
                item_ids, explanation = suggest_outfit(
                    clean_items, selected_categories, outfit_model
                )
            st.session_state["outfit_suggestion"] = {
                "categories": list(selected_categories),
                "model": outfit_model,
                "inventory": clean_items,
                "item_ids": item_ids,
                "explanation": explanation,
            }
        except (
            ConnectionError,
            httpx.HTTPError,
            ollama.RequestError,
            ollama.ResponseError,
            ValueError,
        ) as error:
            st.error(f"Could not suggest an outfit: {error}")

suggestion = st.session_state.get("outfit_suggestion")
if suggestion:
    current_clean_items = get_clean_clothes_for_categories(selected_categories)
    if (
        suggestion["categories"] != selected_categories
        or suggestion["model"] != outfit_model
        or suggestion["inventory"] != current_clean_items
    ):
        st.session_state.pop("outfit_suggestion", None)
        st.info("Your selection or wardrobe changed. Request a new outfit.")
    else:
        st.write(suggestion["explanation"])
        items_by_id = {item["id"]: item for item in current_clean_items}
        outfit_columns = st.columns(min(len(suggestion["item_ids"]), 3))
        for index, item_id in enumerate(suggestion["item_ids"]):
            item = items_by_id[item_id]
            with outfit_columns[index % len(outfit_columns)]:
                st.write(f"{item['color']} {item['category']}")
                image_path = (PROJECT_DIR / item["image_path"]).resolve()
                try:
                    image_path.relative_to(UPLOADS_DIR.resolve())
                except ValueError:
                    st.error("This item's saved image path is outside the uploads folder.")
                else:
                    if image_path.is_file():
                        st.image(str(image_path), use_container_width=True)
                    else:
                        st.warning("The saved image file is missing from uploads.")

st.subheader("Settings")
st.caption(
    "Choose a local vision-capable model. The list may include text-only or cloud models."
)
saved_model = get_vision_model()
if saved_model:
    st.write(f"Saved vision model: {saved_model}")
else:
    st.info("No vision model is saved yet.")

try:
    available_models = get_installed_models()
except (ConnectionError, httpx.RequestError, ollama.ResponseError, ValueError) as error:
    st.error(f"Could not load Ollama models. Make sure Ollama is running locally. Details: {error}")
else:
    if not available_models:
        st.info("No models are installed in Ollama. Install a vision model, then refresh this page.")
    else:
        if saved_model and saved_model not in available_models:
            st.warning("The saved model is not in Ollama's installed model list. Choose an available model.")

        def save_model_selection() -> None:
            set_vision_model(st.session_state["vision_model_selection"])

        st.selectbox(
            "Vision model",
            available_models,
            index=available_models.index(saved_model) if saved_model in available_models else None,
            placeholder="Choose an installed model",
            key="vision_model_selection",
            on_change=save_model_selection,
        )

st.subheader("Manage Categories")
st.caption("Rename categories or change how many wears are suggested before washing.")
category_notice = st.session_state.pop("category_notice", None)
if category_notice:
    st.success(category_notice["message"])
    for error in category_notice["errors"]:
        st.warning(error)

for category in get_category_details():
    category_id = category["id"]
    with st.form(f"edit_category_{category_id}"):
        st.write(category["name"])
        name_column, limit_column = st.columns(2)
        with name_column:
            category_name = st.text_input("Category name", value=category["name"])
        with limit_column:
            wear_limit = st.number_input(
                "Wears before laundry",
                min_value=1,
                value=max(1, category["max_wears_before_laundry"]),
                step=1,
            )
        if st.form_submit_button("Save category"):
            try:
                update_category(category_id, category_name, int(wear_limit))
            except (ValueError, sqlite3.Error) as error:
                st.error(f"Could not update category: {error}")
            else:
                st.session_state["category_notice"] = {
                    "message": "Category and wear limit saved.",
                    "errors": [],
                }
                st.rerun()


def reanalyze_category(category_id: int, category_name: str) -> tuple[int, list[str]]:
    model_name = get_vision_model()
    if not model_name:
        return 0, ["Choose a local Ollama model in Settings before re-analysis."]
    items = get_clothing_descriptions()
    items = [
        item for item in items
        if item["category"] is None or item["category"].casefold() != category_name.casefold()
    ]
    if not items:
        return 0, []
    errors = []
    moved = 0
    progress = st.progress(0, text="Re-analyzing existing clothes...")
    for index, item in enumerate(items, start=1):
        try:
            if matches_category(item, category_name, model_name):
                if move_matching_item(item, category_id, category_name):
                    moved += 1
                else:
                    errors.append(f"Item {item['id']} changed during re-analysis and was skipped.")
        except (ConnectionError, httpx.RequestError) as error:
            errors.append(
                f"Could not contact Ollama for item {item['id']}: {error}. "
                f"Stopped with {len(items) - index} item(s) unchecked; retry when Ollama is running."
            )
            break
        except (
            httpx.HTTPStatusError,
            ollama.RequestError,
            ollama.ResponseError,
            sqlite3.Error,
            ValueError,
        ) as error:
            errors.append(f"Item {item['id']} could not be re-analyzed: {error}")
        progress.progress(index / len(items), text=f"Checked {index} of {len(items)} items")
    return moved, errors


with st.form("create_category", clear_on_submit=True):
    new_category_name = st.text_input("New category name")
    new_wear_limit = st.number_input("Wear limit for new category", min_value=1, value=3, step=1)
    reanalyze_new = st.checkbox(
        "Re-analyze existing clothes to see if any fit into this new category?"
    )
    create_submitted = st.form_submit_button("Create category")

if create_submitted:
    try:
        new_category_id = create_category(new_category_name, int(new_wear_limit))
    except (ValueError, sqlite3.Error) as error:
        st.error(f"Could not create category: {error}")
    else:
        errors = []
        message = f"Category '{new_category_name.strip()}' created."
        if reanalyze_new:
            try:
                moved, errors = reanalyze_category(new_category_id, new_category_name.strip())
                message += f" Moved {moved} item(s)."
            except sqlite3.Error as error:
                errors = [f"Could not load clothes for re-analysis: {error}"]
        st.session_state["category_notice"] = {"message": message, "errors": errors}
        st.rerun()

with st.expander("Re-analyze clothes for an existing category"):
    reanalysis_categories = get_category_details()
    if reanalysis_categories:
        names_by_id = {category["id"]: category["name"] for category in reanalysis_categories}
        target_id = st.selectbox(
            "Target category",
            list(names_by_id),
            format_func=lambda category_id: names_by_id[category_id],
        )
        if st.button("Re-analyze clothes"):
            try:
                moved, errors = reanalyze_category(target_id, names_by_id[target_id])
            except sqlite3.Error as error:
                st.error(f"Could not load clothes for re-analysis: {error}")
            else:
                st.session_state["category_notice"] = {
                    "message": f"Re-analysis finished. Moved {moved} item(s).",
                    "errors": errors,
                }
                st.rerun()

st.subheader("Reset App")
st.warning(
    "This permanently deletes all wardrobe records and uploaded files, and restores "
    "the starter categories and model setting. No backup is created."
)
confirm_reset = st.checkbox("I understand that all wardrobe data and uploaded files will be deleted.")
if st.button("Clear All Data & Reset App", disabled=not confirm_reset):
    try:
        clear_all_data()
    except (OSError, sqlite3.Error) as error:
        st.error(
            f"Reset could not be completed: {error}. Some files may already have "
            "been deleted. Fix the problem and try again."
        )
    else:
        st.session_state.clear()
        st.session_state["upload_widget_version"] = uuid4().hex
        st.rerun()

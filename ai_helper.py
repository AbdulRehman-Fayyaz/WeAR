import json
from pathlib import Path
import re

import httpx
import ollama


OLLAMA_HOST = "http://127.0.0.1:11434"


def get_installed_models() -> list[str]:
    client = ollama.Client(host=OLLAMA_HOST, timeout=5.0, trust_env=False)
    models = client.list().models
    names = []
    for model in models:
        if not model.model:
            raise ValueError("Ollama returned a model without a name.")
        names.append(model.model)
    return names


def analyze_clothing_image(
    image_path: Path, model_name: str, existing_categories: list[str]
) -> dict[str, str]:
    if not model_name.strip():
        raise ValueError("Choose a vision model in Settings first.")
    if model_name.lower().endswith((":cloud", "-cloud")):
        raise ValueError("Cloud models cannot be used for clothing photos.")

    response = httpx.get(f"{OLLAMA_HOST}/api/version", timeout=5.0, trust_env=False)
    response.raise_for_status()
    version_data = response.json()
    if not isinstance(version_data, dict) or not isinstance(version_data.get("version"), str):
        raise ValueError("Ollama returned an invalid version response.")
    version = version_data["version"]
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    if not match or tuple(map(int, match.groups())) < (0, 40, 15):
        raise ValueError(
            "Ollama 0.40.15 or newer is required to enforce local-only photo analysis."
        )

    local_model = model_name if model_name.lower().endswith(":local") else f"{model_name}:local"
    client = ollama.Client(
        host=OLLAMA_HOST, timeout=httpx.Timeout(600.0, connect=5.0), trust_env=False
    )
    result = client.generate(
        model=local_model,
        prompt=(
            "Analyze the clothing item in this image. Return a JSON object with exactly "
            "three non-empty string fields: category, color, and style_description. "
            f"Choose category from this list when one fits: {json.dumps(existing_categories)}. "
            "Otherwise use a short new category name. Describe visible fabric appearance, "
            "fit, season, occasion, and pattern in style_description. State uncertainty "
            "instead of inventing details that cannot be determined from the image."
        ),
        images=[image_path],
        format="json",
    )
    if not result.response:
        raise ValueError("The vision model returned an empty response.")
    data = json.loads(result.response)
    if not isinstance(data, dict):
        raise ValueError("The vision model did not return a JSON object.")

    fields = {}
    for key in ("category", "color", "style_description"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"The vision model returned an invalid {key}.")
        fields[key] = value.strip()
    return fields
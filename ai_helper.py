import ollama


def get_installed_models() -> list[str]:
    client = ollama.Client(host="http://127.0.0.1:11434", timeout=5.0, trust_env=False)
    models = client.list().models
    names = []
    for model in models:
        if not model.model:
            raise ValueError("Ollama returned a model without a name.")
        names.append(model.model)
    return names
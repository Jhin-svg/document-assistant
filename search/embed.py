"""Turn text into vectors with BGE-M3, running in Ollama on this computer."""

import json
import urllib.error
import urllib.request

URL = "http://127.0.0.1:11434/api/embed"


def embed(texts):
    """Return one list of 1,024 numbers per text."""
    body = {"model": "bge-m3", "input": texts,
            "keep_alive": "30s"}  # free the 1.2 GB of memory soon after the last use
    request = urllib.request.Request(URL, json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)["embeddings"]
    except urllib.error.HTTPError as error:
        raise SystemExit(f"Ollama refused: {error.read().decode()}")
    except urllib.error.URLError:
        raise SystemExit("Ollama isn't running. Open the Ollama app and try again.")

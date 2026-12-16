"""Diagnose Azure OpenAI connectivity: prints what the app actually loaded and probes the embedding deployment."""

from urllib.parse import urlparse

import httpx

from insurer_ai.clients.azure import build_openai_client
from insurer_ai.config.loader import get_settings


def main() -> None:
    s = get_settings()
    endpoint = s.azure_openai_endpoint
    print("endpoint            :", repr(endpoint))
    print("embedding deployment:", repr(s.azure_openai_embedding_deployment))
    print("chat deployment     :", repr(s.azure_openai_chat_deployment))
    print("api version         :", repr(s.azure_openai_api_version))
    print("dimensions          :", s.embedding_dimensions)
    print("api key set         :", s.azure_openai_api_key is not None)

    parsed = urlparse(endpoint)
    if parsed.path not in ("", "/"):
        print("!! endpoint has a path; it must be the bare resource root, e.g. https://<name>.openai.azure.com/")
    if "/api/projects/" in endpoint or "services.ai.azure.com" in parsed.netloc:
        print("!! this looks like a Foundry project endpoint; use https://<name>.openai.azure.com/")

    if s.azure_openai_api_key:
        url = f"{endpoint.rstrip('/')}/openai/deployments?api-version=2023-03-15-preview"
        try:
            r = httpx.get(url, headers={"api-key": s.azure_openai_api_key.get_secret_value()}, timeout=20)
            print(f"\nlist deployments -> HTTP {r.status_code}")
            if r.status_code == 200:
                for d in r.json().get("data", []):
                    print("  deployment:", d.get("id"), "| model:", d.get("model"))
            else:
                print(" ", r.text[:300])
        except httpx.HTTPError as exc:
            print("\nlist deployments failed:", exc)

    client = build_openai_client(s)
    for label, name in (
        ("embedding", s.azure_openai_embedding_deployment),
        ("chat", s.azure_openai_chat_deployment),
    ):
        try:
            if label == "embedding":
                client.embeddings.create(model=name, input=["ping"])
            else:
                client.chat.completions.create(
                    model=name, messages=[{"role": "user", "content": "ping"}], max_tokens=1
                )
            print(f"\n[{label}] '{name}' OK")
        except Exception as exc:  # diagnostic script: show whatever the SDK raised
            print(f"\n[{label}] '{name}' FAILED: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()

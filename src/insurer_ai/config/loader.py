"""Builds Settings, topping up missing secrets from Key Vault when configured."""

from functools import lru_cache

from insurer_ai.config.key_vault import fetch_secrets
from insurer_ai.config.settings import Settings

# Key Vault secret name -> Settings field
SECRET_FIELDS: dict[str, str] = {
    "azure-openai-api-key": "azure_openai_api_key",
    "azure-search-api-key": "azure_search_api_key",
    "claims-api-key": "claims_api_key",
    "agent-entitlement-secret": "agent_entitlement_secret",
}


@lru_cache
def get_settings() -> Settings:
    settings = Settings()  # type: ignore[call-arg]  # required fields come from env
    if not settings.key_vault_url:
        return settings

    missing = [name for name, field in SECRET_FIELDS.items() if getattr(settings, field) is None]
    if not missing:
        return settings

    fetched = fetch_secrets(settings.key_vault_url, missing)
    return settings.model_copy(update={SECRET_FIELDS[name]: value for name, value in fetched.items()})

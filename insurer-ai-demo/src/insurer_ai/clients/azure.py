"""Factories for Azure SDK clients. API key if provided, otherwise Entra ID (managed identity)."""

from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from openai import AzureOpenAI

from insurer_ai.config.settings import Settings

_COGNITIVE_SCOPE = "https://cognitiveservices.azure.com/.default"


def build_openai_client(settings: Settings) -> AzureOpenAI:
    if settings.azure_openai_api_key:
        return AzureOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key.get_secret_value(),
            api_version=settings.azure_openai_api_version,
        )
    token_provider = get_bearer_token_provider(DefaultAzureCredential(), _COGNITIVE_SCOPE)
    return AzureOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        azure_ad_token_provider=token_provider,
        api_version=settings.azure_openai_api_version,
    )


def _search_credential(settings: Settings):
    if settings.azure_search_api_key:
        return AzureKeyCredential(settings.azure_search_api_key.get_secret_value())
    return DefaultAzureCredential()


def build_search_client(settings: Settings) -> SearchClient:
    return SearchClient(
        endpoint=settings.azure_search_endpoint,
        index_name=settings.azure_search_index_name,
        credential=_search_credential(settings),
    )


def build_search_index_client(settings: Settings) -> SearchIndexClient:
    return SearchIndexClient(
        endpoint=settings.azure_search_endpoint,
        credential=_search_credential(settings),
    )

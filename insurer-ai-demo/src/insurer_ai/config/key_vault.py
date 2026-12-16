"""Fetch secrets from Azure Key Vault using DefaultAzureCredential (managed identity on Azure)."""

from azure.core.exceptions import ResourceNotFoundError
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from pydantic import SecretStr


def fetch_secrets(vault_url: str, secret_names: list[str]) -> dict[str, SecretStr]:
    client = SecretClient(vault_url=vault_url, credential=DefaultAzureCredential())
    found: dict[str, SecretStr] = {}
    for name in secret_names:
        try:
            value = client.get_secret(name).value
        except ResourceNotFoundError:
            continue
        if value:
            found[name] = SecretStr(value)
    return found

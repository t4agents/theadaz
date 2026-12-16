PS A:\theadaz> az logout
PS A:\theadaz> az account clear
PS A:\theadaz> az login --tenant 4abfb7d7-6759-4d7f-83b0-45fdce30cdd6 --use-device-code

Foundry Project: aystacked-project
Foundry IQ: 

az login --tenant "4abfb7d7-6759-4d7f-83b0-45fdce30cdd6" --scope "https://management.core.windows.net//.default"
az account set --subscription "63fd62a9-18db-4f66-af98-185756636dd5"

$MY_OID     = az ad signed-in-user show --query id -o tsv
$SEARCH_ID  = az search service show -n "aisearch8" -g "rg-insurer-ai" --query id -o tsv
$FOUNDRY_ID = az cognitiveservices account show -n "haystacked" -g "rg-insurer-ai" --query id -o tsv

az role assignment create --assignee-object-id $MY_OID --assignee-principal-type User --role "Search Index Data Contributor" --scope $SEARCH_ID --output none
az role assignment create --assignee-object-id $MY_OID --assignee-principal-type User --role "Search Service Contributor" --scope $SEARCH_ID --output none
az role assignment create --assignee-object-id $MY_OID --assignee-principal-type User --role "Cognitive Services OpenAI User" --scope $FOUNDRY_ID --output none

# Search 要允许角色访问（只需一次）
az search service update -n "aisearch8" -g "rg-insurer-ai" --auth-options aadOrApiKey --aad-auth-failure-mode http401WithBearerChallenge

uv run python scripts/check_azure.py
uv run python scripts/chat.py
uv run python scripts/run_eval.py
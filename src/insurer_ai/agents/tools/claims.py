import json
import re
from typing import Any

from insurer_ai.agents.models import ToolResult, ToolSpec
from insurer_ai.identity import UserContext
from insurer_ai.integrations.claims.client import ClaimsClient
from insurer_ai.integrations.claims.models import ClaimsApiError

_CLAIM_ID = re.compile(r"^CLM-\d{4,10}$")


NAME = "get_claim_status"
DESCRIPTION = "Look up the current status of one of the customer's own claims."
PARAMETERS: dict[str, Any] = {
    "type": "object",
    "properties": {"claim_id": {"type": "string", "description": "Claim number, e.g. CLM-1001"}},
    "required": ["claim_id"],
}


def build_claim_status_tool(client: ClaimsClient) -> ToolSpec:
    def handler(arguments: dict[str, Any], user: UserContext) -> ToolResult:
        claim_id = str(arguments.get("claim_id", "")).strip().upper()
        if not _CLAIM_ID.match(claim_id):
            return ToolResult(json.dumps({"error": "claim_id must look like CLM-1234"}))
        try:
            claim = client.get_claim_status(claim_id, user.user_id)
        except ClaimsApiError:
            return ToolResult(json.dumps({"error": "claims service unavailable"}))
        if claim is None:
            # Same answer for "does not exist" and "not yours": no claim enumeration.
            return ToolResult(json.dumps({"error": "claim not found for this customer"}))
        return ToolResult(json.dumps(claim.to_public_dict()))

    return ToolSpec(name=NAME, description=DESCRIPTION, parameters=PARAMETERS, handler=handler)

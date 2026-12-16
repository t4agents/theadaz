from dataclasses import dataclass


@dataclass(frozen=True)
class ClaimStatus:
    claim_id: str
    owner_user_id: str
    status: str
    last_updated: str
    adjuster: str
    next_step: str

    def to_public_dict(self) -> dict[str, str]:
        """What the model may see: never the owner id."""
        return {
            "claim_id": self.claim_id,
            "status": self.status,
            "last_updated": self.last_updated,
            "adjuster": self.adjuster,
            "next_step": self.next_step,
        }


class ClaimsApiError(RuntimeError):
    pass

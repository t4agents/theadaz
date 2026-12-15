from insurer_ai.integrations.claims.models import ClaimStatus

DEMO_CLAIMS: tuple[ClaimStatus, ...] = (
    ClaimStatus(
        claim_id="CLM-1001",
        owner_user_id="demo-user",
        status="In review",
        last_updated="2026-12-10",
        adjuster="Jordan Lee",
        next_step="Awaiting contractor estimate",
    ),
    ClaimStatus(
        claim_id="CLM-1002",
        owner_user_id="demo-user",
        status="Approved",
        last_updated="2026-12-08",
        adjuster="Jordan Lee",
        next_step="Payment will be issued within 10 business days",
    ),
    ClaimStatus(
        claim_id="CLM-2001",
        owner_user_id="other-user",
        status="Denied",
        last_updated="2026-12-05",
        adjuster="Priya Nair",
        next_step="Appeal window open for 30 days",
    ),
)

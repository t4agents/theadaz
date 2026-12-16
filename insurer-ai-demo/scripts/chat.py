"""Interactive CLI. Usage: python scripts/chat.py [user_id] [group1,group2]

Example: python scripts/chat.py demo-user underwriters
"""

import sys

from insurer_ai.bootstrap import build_orchestrator
from insurer_ai.config.loader import get_settings
from insurer_ai.identity import UserContext


def main() -> None:
    user_id = sys.argv[1] if len(sys.argv) > 1 else "demo-user"
    groups = frozenset(g for g in (sys.argv[2] if len(sys.argv) > 2 else "").split(",") if g)
    user = UserContext(user_id=user_id, groups=groups)
    orchestrator = build_orchestrator(get_settings())

    print(f"user={user_id} groups={sorted(user.effective_groups())}  (Ctrl-D to quit)")
    while True:
        try:
            message = input("\nyou> ").strip()
        except EOFError:
            break
        if not message:
            continue
        answer = orchestrator.handle(message, user)
        print(f"\nassistant> {answer.text}")
        for citation in answer.citations:
            print(f"  source: {citation.title} [{citation.chunk_id}] {citation.source_url}")
        print(f"  trace: {' | '.join(answer.trace)}")


if __name__ == "__main__":
    main()

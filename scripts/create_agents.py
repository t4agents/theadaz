"""Create (or update) the agents in the Microsoft Foundry project. Run once, and after any prompt
or tool-schema change. Each run publishes a new version; the app always calls the latest.

Usage:
  python scripts/create_agents.py             # needs FOUNDRY_PROJECT_ENDPOINT and `az login`
  python scripts/create_agents.py --dry-run   # print what would be created, touch nothing
"""

import sys

from insurer_ai.agents.foundry_agents import blueprints
from insurer_ai.agents.prompts import load_prompt
from insurer_ai.clients.azure import build_project_client
from insurer_ai.config.loader import get_settings


def main() -> int:
    dry_run = "--dry-run" in sys.argv[1:]
    settings = get_settings()
    plan = blueprints(settings.foundry_agent_prefix)

    if dry_run:
        for bp in plan:
            tools = ", ".join(t.name for t in bp.tools) or "none"
            print(f"{bp.name}: model={settings.foundry_model()} prompt={bp.prompt}.md tools={tools}")
        return 0

    from azure.ai.projects.models import FunctionTool, PromptAgentDefinition

    with build_project_client(settings) as project:
        for bp in plan:
            tools = [
                # strict=False: our schemas do not set additionalProperties=false on purpose.
                FunctionTool(
                    name=t.name, description=t.description, parameters=t.parameters, strict=False
                )
                for t in bp.tools
            ]
            agent = project.agents.create_version(
                agent_name=bp.name,
                definition=PromptAgentDefinition(
                    model=settings.foundry_model(),
                    instructions=load_prompt(bp.prompt),
                    tools=tools,
                ),
            )
            print(f"created {agent.name} version {agent.version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

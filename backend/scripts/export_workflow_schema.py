import json
from pathlib import Path

from app.schemas.workflow import WorkflowDefinition

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs" / "schemas" / "workflow.schema.json"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(WorkflowDefinition.model_json_schema(), indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()

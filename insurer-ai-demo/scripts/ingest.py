"""Create/update the search index and ingest data/sample_docs.

Usage: python scripts/ingest.py [docs_dir]
"""

import sys
from pathlib import Path

from insurer_ai.bootstrap import build_ingestion_pipeline
from insurer_ai.config.loader import get_settings

DEFAULT_DOCS_DIR = Path(__file__).resolve().parent.parent / "data" / "sample_docs"


def main() -> None:
    docs_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DOCS_DIR
    report = build_ingestion_pipeline(get_settings(), docs_dir).run()
    print(f"Ingested {report.documents} documents into {report.chunks} chunks")


if __name__ == "__main__":
    main()

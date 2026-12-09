"""CLI wrapper for the KE4.1 offline Excel-to-FFO importer.

Usage (dry-run, default):
  python backend/scripts/knowledge_ingest.py docs/validation/knowledge_expansion/ke2/Fansivibe_Knowledge_Master.xlsx
Explicit staging (writes proposals outside the corpus only):
  python backend/scripts/knowledge_ingest.py <workbook.xlsx> --stage <dir>
Exit codes: 0 = clean plan, 2 = holds/conflicts/rejects present, 1 = fatal.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.data.ffo.excel_import import main

if __name__ == '__main__':
    raise SystemExit(main())

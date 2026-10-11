#!/usr/bin/env python3
"""Turn every Prosper build into fine-tuning data (Prosper-2B). The code lives in core/training_export.py (it also serves the Settings page);
this is the same command line as before:  python scripts/export_training_set.py --workspace /workspace --out /workspace/training  (see that module's docstring)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core.training_export as _impl  # noqa: E402

globals().update({k: v for k, v in vars(_impl).items() if not k.startswith('__')})   # tests and callers use this module's names
main = _impl.main

if __name__ == "__main__":
    sys.exit(main())

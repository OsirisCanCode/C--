"""Shared pytest configuration.

Many tests run the CLI in a subprocess (``python -m cmm ...``), some of them
from inside ``tests/errors``. Without this, such subprocesses import whatever
``cmm`` package happens to be installed in the environment (for example an
older editable install from another checkout) instead of the code in this
repository. Putting the repository root first on PYTHONPATH makes every
subprocess test the code under test.
"""

import os
from pathlib import Path

REPO_ROOT = str(Path(__file__).resolve().parent.parent)

_existing = os.environ.get("PYTHONPATH", "")
_parts = [p for p in _existing.split(os.pathsep) if p]
if not _parts or _parts[0] != REPO_ROOT:
    os.environ["PYTHONPATH"] = os.pathsep.join([REPO_ROOT, *_parts])

"""Make the core platform package importable for the shared model-layout helpers.

The AI workflows read model paths, curation files and locus crosswalks through
``scripts.gem_annotate``; those helpers live in ``platform/`` and are not installed as a
separate distribution in this checkout.
"""

import sys
from pathlib import Path

PLATFORM = Path(__file__).resolve().parent.parent / "platform"
if str(PLATFORM) not in sys.path:
    sys.path.insert(0, str(PLATFORM))

"""Compatibility entry point for the iYali26 builder.

The pre-refactor body that lived in this module was replaced by the
:mod:`scripts.gem_annotate` package. This shim exists only so external callers and the
``--resolve-entry-smoke`` check keep resolving the one supported builder.
"""

import sys
from pathlib import Path

# Import this checkout's platform package even when run as a plain script.
if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def _load_unified_main():
    """Resolve the one supported builder from package and direct-script entrypoints."""

    from scripts.gem_annotate.cli import main as unified_main

    return unified_main


def legacy_main():
    """Retired compatibility entry point forwarding to the unified builder."""

    return _load_unified_main()()


def main():
    """Compatibility entry point forwarding to the single supported builder."""
    return legacy_main()


if __name__ == "__main__":
    if "--resolve-entry-smoke" in sys.argv:
        _load_unified_main()
        print("update_model entry resolution: OK")
    else:
        main()

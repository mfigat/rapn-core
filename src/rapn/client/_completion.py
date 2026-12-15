from __future__ import annotations

import argparse


def enable_argcomplete(parser: argparse.ArgumentParser) -> None:
    """Enable shell completion when the optional ``argcomplete`` package exists."""
    try:
        import argcomplete
    except ImportError:
        return
    argcomplete.autocomplete(parser)

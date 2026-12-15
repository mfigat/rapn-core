from __future__ import annotations

import argparse
from pathlib import Path

from rapn.docs.model_doc import generate_model_markdown


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="rapn-doc",
        description="Generate Markdown documentation for a RAPN model.",
    )
    parser.add_argument("model", help="Path to net.yaml")
    parser.add_argument(
        "--output",
        default="MODEL.md",
        help="Output Markdown file (default: MODEL.md)",
    )

    args = parser.parse_args()

    output_path = generate_model_markdown(
        model_path=args.model,
        output_path=args.output,
    )

    print(f"Model documentation saved to: {Path(output_path).resolve()}")


if __name__ == "__main__":
    main()

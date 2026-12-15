from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from rapn.client._completion import enable_argcomplete
from rapn.docs.model_doc import generate_model_markdown
from rapn.template_loader import get_template_path, list_templates, load_template

MODEL_SUFFIX = "MODEL.md"
GENERATED_NET_SUFFIX = "net.yaml"
MC_CONFIG_FILE = "mc.yaml"
RUN_CONFIG_FILE = "run.yaml"
README_FILE = "README.md"
DOCS_FILE = "DOCS.md"

README_TEMPLATE_NAME = "README_template.md"
DOCS_TEMPLATE_NAME = "DOCS_template.md"
RUN_TEMPLATE_NAME = "run_template.yaml"
MC_TEMPLATE_NAME = "mc_template.yaml"


def build_parser(available_templates: list[str]) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rapn-init",
        description="Initialize a RAPN project.",
    )

    parser.add_argument(
        "path",
        nargs="?",
        help="Path where the project will be created (default: ~/rapn_test/<template>)",
    )

    parser.add_argument(
        "--template",
        default="01_basics/01_minimal",
        choices=available_templates,
        help="Project template to use",
    )

    return parser


def copy_template_dependencies(template_name: str, project_path: Path) -> None:
    template_path = get_template_path(template_name)

    source_subnetworks = template_path.parent / "subnetworks"
    target_subnetworks = project_path / "subnetworks"

    if source_subnetworks.exists() and source_subnetworks.is_dir():
        if target_subnetworks.exists():
            shutil.rmtree(target_subnetworks)

        shutil.copytree(source_subnetworks, target_subnetworks)


def main() -> None:
    available_templates = list_templates()
    parser = build_parser(available_templates)

    enable_argcomplete(parser)
    args = parser.parse_args()

    # Default path logic
    if args.path is None:
        base_dir = Path.home() / "rapn_test"
        project_path = base_dir / args.template
    else:
        project_path = Path(args.path).expanduser().resolve()

    if project_path.exists():
        raise SystemExit(f"Path already exists: {project_path}")

    project_path.mkdir(parents=True)
    (project_path / "generated").mkdir()

    try:
        template_content = load_template(args.template)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    (project_path / GENERATED_NET_SUFFIX).write_text(template_content, encoding="utf-8")

    (project_path / RUN_CONFIG_FILE).write_text(load_template(RUN_TEMPLATE_NAME), encoding="utf-8")
    (project_path / MC_CONFIG_FILE).write_text(load_template(MC_TEMPLATE_NAME), encoding="utf-8")

    copy_template_dependencies(args.template, project_path)
    (project_path / README_FILE).write_text(load_template(README_TEMPLATE_NAME), encoding="utf-8")
    (project_path / DOCS_FILE).write_text(load_template(DOCS_TEMPLATE_NAME), encoding="utf-8")

    #######

    # Generate MODEL.md automatically
    net_path = project_path / GENERATED_NET_SUFFIX
    model_doc_path = project_path / MODEL_SUFFIX

    if net_path.exists():
        generate_model_markdown(net_path, model_doc_path)

    #######

    print(f"Created RAPN project at: {project_path}")
    print(f"Template: {args.template}")
    print("Next steps:")
    print(f'  cd "{project_path}"')
    print("  rapn --config run.yaml")
    print("  rapn-draw net.yaml")


if __name__ == "__main__":
    main()

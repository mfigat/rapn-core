from importlib.resources import files

TEMPLATES_PACKAGE = "rapn.templates"


def get_template_path(template_name: str):
    root = files(TEMPLATES_PACKAGE)

    if template_name.endswith((".yaml", ".yml", ".md")):
        template_path = root / template_name
    else:
        template_path = root / f"{template_name}.yaml"

    if not template_path.is_file():
        raise ValueError(f"Template '{template_name}' not found.")

    return template_path


def load_template(template_name: str) -> str:
    template_path = get_template_path(template_name)
    return template_path.read_text(encoding="utf-8")


def list_templates() -> list[str]:
    root = files(TEMPLATES_PACKAGE)
    result: list[str] = []

    def walk(directory, prefix: str = "") -> None:
        for item in directory.iterdir():
            relative_name = f"{prefix}{item.name}"

            if item.is_file() and item.name.endswith(".yaml"):
                if item.name.endswith("_template.yaml"):
                    continue

                if "/subnetworks/" in relative_name:
                    continue

                result.append(f"{prefix}{item.name[:-5]}")

            elif item.is_dir():
                walk(item, prefix=f"{prefix}{item.name}/")

    walk(root)
    return sorted(result)

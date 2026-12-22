#!/usr/bin/env python3
"""Check local links, anchors and assets in the generated documentation."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import yaml


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.animations = []
        self.ids = set()
        self.render_errors = set()
        self.pre_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag == "pre":
            self.pre_depth += 1
        attributes = dict(attrs)
        if tag == "img" and "rapn-animation" in attributes.get("class", "").split():
            animation = attributes.get("data-animation")
            poster = attributes.get("src")
            if animation and poster:
                # Match new URL(image.dataset.animation, image.src) in the controller.
                self.animations.append((poster, animation))
            else:
                self.render_errors.add("animation requires src and data-animation")
        for key, value in attrs:
            if key in ("href", "src") and value:
                self.links.append(value)
            if key == "id" and value:
                self.ids.add(value)

    def handle_endtag(self, tag):
        if tag == "pre":
            self.pre_depth = max(0, self.pre_depth - 1)

    def handle_data(self, data):
        if self.pre_depth and "<figcaption" in data:
            self.render_errors.add("figure caption rendered as a code block")
        if not self.pre_depth and "](" in data and ".rapn-button" in data:
            self.render_errors.add("navigation button rendered as raw Markdown")


def check_site(root: Path, site_url: str = "") -> list[str]:
    root = root.resolve()
    base_path = unquote(urlsplit(site_url).path).rstrip("/")
    pages = {}
    for path in root.rglob("*.html"):
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        pages[path.resolve()] = page
    errors = []
    for path, page in pages.items():
        errors.extend(f"{path.relative_to(root)}: {message}" for message in page.render_errors)
        page_url = f"{base_path}/{path.relative_to(root).as_posix()}"
        animation_links = [
            urljoin(urljoin(page_url, poster), animation) for poster, animation in page.animations
        ]
        for link in [*page.links, *animation_links]:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            if url.path.startswith("/"):
                local_path = unquote(url.path)
                if base_path:
                    if local_path == base_path:
                        local_path = "/"
                    elif local_path.startswith(base_path + "/"):
                        local_path = local_path[len(base_path) :]
                    else:
                        errors.append(f"{path.relative_to(root)}: outside site prefix {link}")
                        continue
                target = (root / local_path.lstrip("/")).resolve()
            if target.is_dir():
                target /= "index.html"
            if not target.is_file():
                errors.append(f"{path.relative_to(root)}: missing {link}")
            elif (
                url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids
            ):
                errors.append(f"{path.relative_to(root)}: missing anchor {link}")
    return sorted(set(errors))


def main() -> int:
    project = Path(__file__).resolve().parents[2]
    root = project / "site"
    if not (root / "index.html").is_file():
        raise SystemExit("Build the documentation first: mkdocs build --strict")
    config = yaml.safe_load((project / "mkdocs.yml").read_text())
    errors = check_site(root, config.get("site_url", ""))
    if errors:
        print("Site check: FAIL")
        print("\n".join(errors))
        return 1
    count = sum(1 for _ in root.rglob("*.html"))
    print(f"Site check: PASS ({count} HTML pages; local links, anchors and assets)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

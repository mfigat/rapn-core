"""Check documentation links under both local and GitHub Pages URL prefixes."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/validation/check_site.py"
SPEC = importlib.util.spec_from_file_location("rapn_check_site", SCRIPT)
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


def test_project_site_absolute_relative_links_and_anchors(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "index.html").write_text(
        '<h1 id="home">Home</h1><a href="/rapn-core/guide/#ready">Guide</a>'
        '<img src="/rapn-core/logo.svg"><a href="https://example.org/">External</a>'
    )
    (tmp_path / "guide/index.html").write_text(
        '<h1 id="ready">Ready</h1><a href="../#home">Home</a>'
        '<a href="/rapn-core">Root without trailing slash</a>'
    )
    (tmp_path / "404.html").write_text('<a href="/rapn-core/guide/">Guide</a>')
    (tmp_path / "logo.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    assert checker.check_site(tmp_path, "https://mfigat.github.io/rapn-core/") == []


def test_project_site_reports_broken_targets_and_wrong_prefix(tmp_path):
    (tmp_path / "index.html").write_text(
        '<a href="/rapn-core/#missing">Missing anchor</a><img src="/rapn-core/missing.svg">'
        '<a href="/rapn-other/">Wrong prefix</a>'
    )
    errors = checker.check_site(tmp_path, "https://mfigat.github.io/rapn-core/")
    assert errors == [
        "index.html: missing /rapn-core/missing.svg",
        "index.html: missing anchor /rapn-core/#missing",
        "index.html: outside site prefix /rapn-other/",
    ]


def test_site_at_domain_root(tmp_path):
    (tmp_path / "index.html").write_text('<h1 id="home">Home</h1><a href="/#home">Home</a>')
    assert checker.check_site(tmp_path, "http://127.0.0.1:8765/") == []


def test_site_reports_caption_and_navigation_rendering_regressions(tmp_path):
    (tmp_path / "index.html").write_text(
        "<pre><code>&lt;figcaption&gt;A model.&lt;/figcaption&gt;</code></pre>"
        "<div>[Next](next.md){ .rapn-button }</div>"
    )
    assert checker.check_site(tmp_path) == [
        "index.html: figure caption rendered as a code block",
        "index.html: navigation button rendered as raw Markdown",
    ]


def test_site_accepts_real_captions_and_inline_html_examples(tmp_path):
    (tmp_path / "index.html").write_text(
        "<figure><figcaption>A model.</figcaption></figure>"
        "<p>The inline element is <code>&lt;figcaption&gt;</code>.</p>"
        '<a href="#next" class="rapn-button">Next</a><h2 id="next">Next</h2>'
    )
    assert checker.check_site(tmp_path) == []

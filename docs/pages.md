# Documentation website

The website uses MkDocs Material and the same visual style as rapn-ral-2026.
It is a local build until the owner explicitly enables publication. The planned
address is `https://mfigat.github.io/rapn-core/`; it is not advertised as a live
site. The two Pages endpoints returned HTTP 404 during the 2026-12-15 review.

## Build and preview locally

Local preview remains useful after GitHub Pages is available: it shows the
documentation from your checkout, including changes you have not published.
After installing the dependencies, you can read and edit these local pages
without an internet connection. External links still require network access.

### 1. Prepare the documentation environment

Open a terminal in `rapn-core/`, next to `mkdocs.yml`. With Python 3.12:

```bash
python3.12 -m venv .venv-docs
source .venv-docs/bin/activate
python -m pip install -r requirements-docs.txt
```

On Windows PowerShell, create the environment with
`py -3.12 -m venv .venv-docs` and activate it with
`.venv-docs\Scripts\Activate.ps1`. Dependency installation requires internet
access or a prepared package cache. This environment only installs the website
tools; use your experiment environment for RAPN commands.

### 2. Open the documentation in your browser

```bash
python -m mkdocs serve --dev-addr 127.0.0.1:8000
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser and keep
the terminal running. MkDocs rebuilds the site and refreshes the browser when
you save a documentation change. Press Ctrl+C in the terminal to stop it.
For later sessions, activate `.venv-docs` and run the same serve command.

The Core guide uses port 8000 and the companion guide uses port 8001, so you can
preview both at once. If a port is already in use, choose another, for example
`--dev-addr 127.0.0.1:8002`, and open that address instead.
If MkDocs cannot find `mkdocs.yml`, return to the repository root.

### 3. Check a static build

After stopping the preview, check the generated pages, links and assets:

```bash
python -m mkdocs build --strict
python scripts/validation/check_site.py
```

The generated HTML is in `site/`, which Git ignores. These commands create a
local website; GitHub Pages uses the same sources when publication is enabled.

The website reads `docs/` directly. Tutorial figures, captions and navigation
are checked in the generated HTML, in addition to strict MkDocs validation.

## Enable publication only after owner approval

The **Documentation** workflow builds and validates on pull requests, pushes
to `main`, and manual runs. Publishing is disabled unless the repository
variable **`RAPN_PAGES_ENABLED`** is exactly **`true`**. Do not set that variable
as part of local validation. Only the deploy job has Pages-write/OIDC permissions.

After the owner approves public deployment:

1. Review the intended commit, generated site, rights and current CI results.
2. In repository **Settings / Pages**, choose **GitHub Actions** as the source.
3. Configure the `github-pages` environment to permit `main`; add review rules
   if required by the repository's publication policy.
4. In **Settings / Secrets and variables / Actions / Variables**, add repository
   variable `RAPN_PAGES_ENABLED` with value `true`.
5. Run **Actions / Documentation / Run workflow**, selecting `main`.
6. Verify the deployment URL, navigation, search, images, captions, reports,
   copyable code and a narrow/mobile viewport. Subsequent pushes to `main`
   update the site automatically while the variable remains enabled.

Unsetting the variable or changing it to `false` prevents future deployments;
it does not remove a site that has already been published. Review Pages settings
separately if the owner wants an existing site taken down.

GitHub documents [Pages source configuration](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
and [custom build/deploy workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).
The workflow uses an explicit `needs: build` dependency and the `github-pages`
environment. Local validation does not certify remote Actions or Pages settings.

## Cross-references and archival releases

The companion site is planned at `https://mfigat.github.io/rapn-ral-2026/`.
Until both sites are deployed and verified, use the
[rapn-ral-2026 repository](https://github.com/mfigat/rapn-ral-2026) and its Markdown
documentation. Replace planned addresses with live links after checking them.
GitHub Pages is documentation hosting; it does not create a software release or
Zenodo DOI. Follow [the publication guide](release.md) for those separate steps.

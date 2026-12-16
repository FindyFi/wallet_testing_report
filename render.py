#!/usr/bin/env python3
"""Build the wallet interop report page from data/report.json (stdlib only).

    python3 render.py                       # reads data/, writes _site/
    python3 render.py --data DIR --out DIR2 [--content content/info.json]

The renderer formats and lays out; it never counts. Every figure is in report.json already, as
codes, numbers, dates and names. It reads report.json, template/text.json (all the wording) and
content/info.json only (never data/runs/). A code the data uses that text.json has no wording for
stops the build with a message naming it. A report.json with a missing or
unsupported schema_version stops the build with a non-zero exit, so a deploy that depends on it
leaves the live page as it is.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from renderer import history as r_history          # noqa: E402
from renderer import matrix as r_matrix            # noqa: E402
from renderer import page as r_page                # noqa: E402
from renderer.check import check_text              # noqa: E402
from renderer.common import Ctx, TEMPLATE, TextError, day, esc, fill  # noqa: E402

SUPPORTED = {1}


def check_schema(data: dict, name: str) -> None:
    """Exit non-zero, with a one-line reason, unless `data` has a supported schema_version."""
    version = data.get("schema_version") if isinstance(data, dict) else None
    if version not in SUPPORTED:
        shown = "missing" if version is None else f"schema_version {version}"
        sys.exit(f"{name} is {shown}; this renderer supports "
                 f"{', '.join(str(v) for v in sorted(SUPPORTED))}")


def load_json(path: Path, name: str) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        sys.exit(f"cannot read {name}: {exc}")
    except ValueError as exc:
        sys.exit(f"{name} is not valid JSON: {exc}")


def render_page(report: dict, info, site: Path = ROOT, template: Path = TEMPLATE) -> str:
    """The whole page as one HTML string. `site` holds icons/."""
    ctx = Ctx(report, site, template)
    check_text(report, ctx.copy)
    page_text = ctx.copy["page"]
    about, ids = r_page.render_about(report, ctx, info)
    page = (template / "page.html").read_text(encoding="utf-8")
    parts = {
        "title": esc(fill(page_text["title"], date=day(report["run"]["ts"]))),
        "css": (template / "style.css").read_text(encoding="utf-8"),
        "header": r_page.render_header(report, ctx, ids),
        "status": r_matrix.render_status(report, ctx),
        "results": r_matrix.render_results(report, ctx),
        "flowline": r_matrix.render_flow(report, ctx),
        "history": r_history.render_history(report, ctx, r_matrix.render_since(report, ctx)),
        "about": about,
        "footer": esc(fill(page_text["footer"], datetime=r_page.footer_time(report))),
        "script": (template / "script.js").read_text(encoding="utf-8"),
    }
    # One pass over the template, so a value that happens to contain "{{x}}" is left alone.
    out, rest = [], page
    while "{{" in rest:
        head, _, tail = rest.partition("{{")
        key, _, rest = tail.partition("}}")
        out += [head, parts[key]]
    return "".join(out) + rest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default=str(ROOT / "data"), help="directory with report.json")
    ap.add_argument("--out", default=str(ROOT / "_site"), help="output directory (default _site/)")
    ap.add_argument("--content", default=str(ROOT / "content" / "info.json"),
                    help="the authored info blocks")
    ap.add_argument("--site", default=str(ROOT), help="directory holding icons/ and CNAME")
    args = ap.parse_args(argv)

    report = load_json(Path(args.data) / "report.json", "report.json")
    check_schema(report, "report.json")
    info = None
    content = Path(args.content)
    if content.exists():
        info = load_json(content, content.name)
        check_schema(info, content.name)
    else:
        print(f"note: no {content}; rendering without the info section", file=sys.stderr)

    site = Path(args.site)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    try:
        html = render_page(report, info, site)
    except TextError as exc:
        sys.exit(f"cannot render: {exc}")
    (out / "index.html").write_text(html, encoding="utf-8")
    icons = site / "icons"
    if icons.is_dir():
        shutil.copytree(icons, out / "icons", dirs_exist_ok=True)
    if (site / "CNAME").exists():
        shutil.copy2(site / "CNAME", out / "CNAME")
    print(f"wrote {out / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""The page frame: header, the About section with the authored info blocks, the footer."""

from __future__ import annotations

import sys
from datetime import datetime

from .common import esc, fill, run_date, slugify

# Glyphs an info block's link may name in its "icon" key; the SVGs live in template/glyphs/.
LINK_ICON_FILES = {"github": "link-github.svg"}


def render_header(report: dict, ctx, targets: set) -> str:
    links = [f'<a href="#{slug}">{esc(label)}</a>' for slug, label in ctx.copy["top_links"]
             if slug in targets]
    line = ('<p class="toplinks detail-only">' + '<span class="sep"> · </span>'.join(links) + '</p>'
            if links else "")
    page = ctx.copy["page"]
    subline = fill(page["subline"], datetime=run_date(report["run"]["ts"]))
    # The Findynet mark, as the old report showed it beside the title. Optional: the page
    # renders without it when icons/findynet.png is not in the site.
    logo = ('<img class="logo" src="icons/findynet.png" alt="" />'
            if (ctx.site / "icons" / "findynet.png").exists() else "")
    return (
        f'<header class="page-head"><div class="wrap"><div class="head-row">{logo}'
        f'<div><h1>{esc(page["h1"])}</h1>'
        f'<p class="subline">{esc(subline)}</p>{line}</div></div></div></header>'
    )


def _body_html(body) -> str:
    """A block body as one paragraph of raw inline HTML; a list is joined with single spaces."""
    text = " ".join(str(p) for p in body) if isinstance(body, (list, tuple)) else str(body)
    return f"<p>{text}</p>"


def _links_html(links, ctx) -> str:
    parts = []
    for link in links:
        href = str(link.get("href", ""))
        label = str(link.get("label", ""))
        if not href.startswith(tuple(ctx.copy["safe_link_schemes"])):
            print(f"note: skipping link with unsupported href {href!r}", file=sys.stderr)
            continue
        glyph_file = LINK_ICON_FILES.get(link.get("icon", ""))
        glyph = (ctx.template / "glyphs" / glyph_file).read_text(encoding="utf-8") if glyph_file else ""
        parts.append(
            f'<a class="repo-link" href="{esc(href, quote=True)}"'
            ' target="_blank" rel="noopener">'
            f'{glyph}<span>{esc(label)}</span></a>'
        )
    if not parts:
        return ""
    return f'<div class="repo-links">{"".join(parts)}</div>'


def render_about(report: dict, ctx, info) -> tuple:
    """The reference blocks at the foot of the page and the ids they carry for the link line.

    The two fixed blocks open the left column. Authored blocks (content/info.json) follow: a
    "column" of "left" or "right" puts one there, in file order; a block that names none
    alternates. A block with a "legend" is skipped. Each authored h3 gets its title's slug as id."""
    with_history = bool((report.get("about") or {}).get("has_history"))
    left_out = ctx.copy["left_out"] + (ctx.copy["left_out_history"] if with_history else "")
    page = ctx.copy["page"]
    ids = {"about", "about-tests", "left-out"}
    columns = {
        "left": [f'<div class="info-block"><h3 id="about-tests">'
                 f'{esc(page["about_tests_heading"])}</h3>'
                 f'<p>{esc(ctx.copy["about_tests"])}</p></div>',
                 f'<div class="info-block"><h3 id="left-out">{esc(page["left_out_heading"])}</h3>'
                 f'<p>{esc(left_out)}</p></div>'],
        "right": [],
    }
    auto = 1
    for block in (info or {}).get("blocks", []):
        if block.get("legend"):
            continue
        title = str(block.get("title", ""))
        slug = slugify(title)
        id_attr = ""
        if slug and slug not in ids:
            ids.add(slug)
            id_attr = f' id="{slug}"'
        inner = [f'<h3{id_attr}>{esc(title)}</h3>']
        if block.get("body"):
            inner.append(_body_html(block["body"]))
        if block.get("links"):
            inner.append(_links_html(block["links"], ctx))
        side = str(block.get("column", "")).strip().lower()
        if side not in columns:
            side = "left" if auto % 2 == 0 else "right"
            auto += 1
        columns[side].append(f'<div class="info-block">{"".join(inner)}</div>')
    cols = "".join(f'<div class="info-col">{"".join(columns[side])}</div>'
                   for side in ("left", "right") if columns[side])
    return (f'<section class="sec about" id="about"><h2>{esc(page["about_heading"])}</h2>'
            f'<div class="info">{cols}</div></section>', ids)


def footer_time(report: dict) -> str:
    """"16 Dec 2026, 14:09": when the data was generated, not when the page was built."""
    try:
        dt = datetime.fromisoformat(report["generated"])
    except (KeyError, ValueError):
        return ""
    return f"{dt.day} {dt:%b %Y, %H:%M}"

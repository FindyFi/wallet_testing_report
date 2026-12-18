"""Helpers shared by the renderer's modules: the page text, escaping, dates, the one number format,
icons, glyphs.

Nothing here counts. Every figure (including every percentage) arrives in report.json already
computed; the renderer only formats it (dates, plurals, joining names) and does geometry (a
precomputed count times a precomputed scale). report.json holds codes, not words: every word on
the page comes from template/text.json, through `Ctx.copy`, which stops the build with a message
naming the missing key instead of rendering a blank."""

from __future__ import annotations

import html
import json
import re
from datetime import date, datetime
from pathlib import Path

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NBSP = " "
ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "template"

esc = html.escape

# Plot geometry in pixels (not wording): the All panel's height, the top margin, the room for the
# week bracket, one lane of the testing tool strip.
BAR_GEOMETRY = {"all_plot": 160, "top": 4, "bracket_pad": 20, "note_lane": 12}
CHANGE_GLYPH = {"fixed": "▲", "broke": "▼"}


class TextError(Exception):
    """template/text.json has no entry for something the data names."""


class Text(dict):
    """The page text. A missing key raises TextError naming its path in text.json."""

    def __init__(self, data: dict, path: str = ""):
        super().__init__({k: Text(v, f"{path}{k}.") if isinstance(v, dict) else v
                          for k, v in data.items()})
        self.path = path

    def __missing__(self, key):
        raise TextError(f"template/text.json has no entry \"{self.path}{key}\"")


def load_text(template: Path = None) -> Text:
    return Text(json.loads(((template or TEMPLATE) / "text.json").read_text(encoding="utf-8")))


def fill(text: str, **values) -> str:
    """A text string with {name} holes."""
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def join_names(names, ctx) -> str:
    """"a", "a and b", "a, b and c"."""
    word = ctx.copy["matrix"]["join_and"]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + word + names[-1]


def device_text(device: dict, ctx) -> str:
    """A device as one phrase: "Emulator · Android 13", "Phone (moto g24) · Android 14"."""
    os_part = " ".join(p for p in (device["platform"], device["version"]) if p)
    templates = ctx.copy["vocab"]["device"]
    return fill(templates[device["kind"] or "none"], os=os_part, model=device["model"] or "")


def build_text(build: dict, ctx) -> str:
    """A build as the page shows it: "1.3.0 (34)", "1.3.0", "build 34"."""
    c = ctx.copy["matrix"]
    if build["main"] and build["code"]:
        return fill(c["build_main_code"], main=build["main"], code=build["code"])
    return build["main"] or fill(c["build_only"], code=build["code"])


class Ctx:
    """What the section renderers share: the page text, the glyphs and the icons directory.
    `site` is the directory that holds icons/."""

    def __init__(self, report: dict, site: Path, template: Path = TEMPLATE):
        self.report = report
        self.site = Path(site)
        self.template = Path(template)
        self.copy = load_text(self.template)
        self.vocab = self.copy["vocab"]
        self._glyphs = {}

    def glyph(self, state: str) -> str:
        """The inline SVG of a status state (pass, fail, incon, skip, none, uncounted, blocked,
        undelivered) or of the Summary's verdict "error"."""
        if state not in self._glyphs:
            # Finer states draw their verdict's mark (data from before the verdicts).
            name = {"blocked": "incon", "undelivered": "fail", "uncounted": "error"}.get(state, state)
            svg = (self.template / "glyphs" / f"{name}.svg").read_text(encoding="utf-8")
            # A Summary verdict mark ("error") is named by the verdicts' text.
            label = esc(self.vocab["states"].get(state) or self.copy["verdicts"][state]["term"],
                        quote=True)
            self._glyphs[state] = re.sub(r'aria-label="[^"]*"', f'aria-label="{label}"', svg,
                                         count=1)
        return self._glyphs[state]

    def icon(self, icon: dict, role: str = "") -> str:
        """An <img> for the first candidate file that exists in icons/, else the initials badge.
        `icon` is {"candidates": ["wallets/x.png", ...], "initials": "XY", "hue": 212}."""
        for candidate in icon.get("candidates") or []:
            if (self.site / "icons" / candidate).exists():
                return f'<img class="icon" src="{esc("icons/" + candidate, quote=True)}" alt="" />'
        return (f'<span class="icon badge" style="background:hsl({int(icon.get("hue", 0))}, '
                f'55%, 50%)">{esc(icon.get("initials", ""))}</span>')


def decorative(svg: str) -> str:
    """A glyph the text beside it already names: hidden from screen readers."""
    return re.sub(r' role="img" aria-label="[^"]*"', ' aria-hidden="true"', svg, count=1)


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def run_dt(run_ts: str):
    try:
        return datetime.strptime(str(run_ts), "%Y-%m-%d_%H-%M-%S")
    except ValueError:
        return None


def day(run_ts: str) -> str:
    """A run directory name as a date without the time: "24 Sep 2026"."""
    dt = run_dt(run_ts)
    return f"{dt.day} {dt:%b %Y}" if dt else str(run_ts)


def run_date(run_ts: str) -> str:
    """A run directory name as a date and time: "24 Sep 2026, 22:00"."""
    dt = run_dt(run_ts)
    return f"{dt.day} {dt:%b %Y, %H:%M}" if dt else str(run_ts)


def nb_day(run_ts: str) -> str:
    """A date that never breaks across lines: "24 Nov 2026" with no-break spaces."""
    return day(run_ts).replace(" ", NBSP)


def d_mon(dt: datetime) -> str:
    return f"{dt.day} {MONTHS[dt.month - 1]}"


def fmt_date(iso: str) -> str:
    """An ISO date ("2026-11-28") as "28 Nov 2026"."""
    d = date.fromisoformat(str(iso)[:10])
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def date_range(first_ts: str, last_ts: str) -> str:
    """"29 Jun to 6 Sep 2026", with the year once when both dates share it."""
    a, b = day(first_ts), day(last_ts)
    a_parts, b_parts = a.rsplit(" ", 1), b.rsplit(" ", 1)
    if len(a_parts) == 2 and len(b_parts) == 2 and a_parts[1] == b_parts[1]:
        a = a_parts[0]
    return f"{a} to {b}"


def plural(n: int, word: str = "test case") -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def share(part: int, whole: int) -> str:
    """A CSS width for part/whole: geometry from two precomputed counts."""
    return f"{100 * part / whole:.2f}%" if whole else "0%"


def bar(part: int, whole: int, cls: str = "") -> str:
    """The page's one bar: a track with the passed share filled."""
    extra = f" {cls}" if cls else ""
    return (f'<span class="bar{extra}" aria-hidden="true">'
            f'<span class="fill" style="width:{share(part, whole)}"></span></span>')


def stat(passed: int, total: int, pct=None) -> str:
    """The page's one number format: "31% 54/176", or the bare fraction "8/10" when `pct` (the
    integer the generator rounded) is None."""
    frac = f'<span class="frac">{passed}/{total}</span>'
    if pct is not None and total:
        return f'<span class="stat"><span class="pct">{pct}%</span> {frac}</span>'
    return f'<span class="stat">{frac}</span>'

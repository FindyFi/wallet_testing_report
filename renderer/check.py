"""Check, before anything is drawn, that template/text.json has wording for every code the data
uses. A code without text stops the build with one message listing them all, instead of a blank
or a half-built page."""

from __future__ import annotations

from .common import Text, TextError


WHY_KINDS = {"colls_joined", "colls_left", "total", "passed"}


def _walk(node):
    """Every dict in a JSON tree."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def missing_text(report: dict, text: Text) -> list:
    """The text paths report.json needs and text.json lacks, sorted."""
    need = set()
    vocab = text.get("vocab", {})

    def want(section: str, key, *more):
        node = vocab
        path = ["vocab", section, str(key), *map(str, more)]
        for part in path[1:]:
            if not isinstance(node, dict) or part not in node:
                need.add(".".join(path))
                return
            node = node[part]

    for d in _walk(report):
        if "state" in d and "reason" in d and "change" in d:              # a matrix cell
            want("states", d["state"])
            if d["reason"]:
                want("reasons", d["reason"])
            if d["change"]:
                want("changes", d["change"])
        if "flow" in d and "cells" in d:                                   # a matrix row
            want("roles", d["flow"])
            if d.get("offer_delivery"):
                want("offer_delivery", d["offer_delivery"])
        if "types" in d and "anchor" in d:                                 # a matrix purpose
            if d["key"] not in text.get("purposes", {}):
                need.add(f"purposes.{d['key']}")
        if "role" in d and "rows" in d:                                    # a role block
            if d["role"] not in text.get("roles", {}):
                need.add(f"roles.{d['role']}")
        if "kind" in d and "model" in d:                                   # a device
            if d["kind"]:
                want("device", d["kind"])
        if d.get("kind") in WHY_KINDS | {"out", "back", "joined"} and ("names" in d or "from" in d):
            if d["kind"] not in text.get("why", {}):                       # a why item
                need.add(f"why.{d['kind']}")
    matrix = report.get("matrix") or {}
    for entry in (matrix.get("key") or {}).get("reasons", []):
        want("reasons", entry["key"])
    flow = report.get("flow") or {}
    for suite in ("issuance", "verification"):
        if suite in flow:
            want("suites", suite)
            for step in flow[suite]["steps"]:
                want("steps", suite, step["key"])
                for r in step["reasons"]:
                    want("reasons", r["key"])
    if flow.get("off_line"):
        for reason in ("setup", "lost_session"):
            want("reasons", reason)
    glyphs = {g for view in ((report.get("history") or {}).get("summary"),
                             (report.get("history") or {}).get("detailed")) if view
              for g in view.get("glyphs", [])}
    glyphs |= {c["glyph"] for view in ((report.get("history") or {}).get("summary"),
                                       (report.get("history") or {}).get("detailed")) if view
               and view.get("panels") for p in view["panels"] for c in p["cells"]
               if c and "glyph" in c}
    for g in sorted(glyphs):
        for section in ("glyph_label", "glyph_sentence"):
            if g not in text.get(section, {}):
                need.add(f"{section}.{g}")
    states = {"pass", "fail", "incon", "skip", "none", "uncounted", "blocked", "undelivered"}
    for state in sorted(states):
        want("states", state)
    want("reasons", "blocked")
    want("reasons", "unroutable")
    verdicts = text.get("verdicts", {})
    for verdict in ("pass", "fail", "incon", "error"):
        for field in ("term", "tip", "key_detail"):
            if field not in verdicts.get(verdict, {}):
                need.add(f"verdicts.{verdict}.{field}")
    if "tip_with_reason" not in verdicts:
        need.add("verdicts.tip_with_reason")
    return sorted(need)


def check_text(report: dict, text: Text) -> None:
    """Raise TextError naming every missing text path."""
    missing = missing_text(report, text)
    if missing:
        raise TextError("template/text.json has no entry for: " + ", ".join(missing))

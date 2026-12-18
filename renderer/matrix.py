"""Overview, results matrix, flow line and the "Since the run of" block.

Everything here formats what report.json already holds: the counts, states, codes and
selections are the generator's. All wording is in template/text.json (key "matrix" for the
sentences, "vocab" for the words tied to the tester's categories). Nothing is summed or decided
here."""

from __future__ import annotations

from .common import (CHANGE_GLYPH, bar, build_text, day, decorative, device_text, esc, fill,
                     join_names, plural, stat)


def _lines(items) -> str:
    return "\n".join(items)


SEP = '<span class="sep"> · </span>'


def _attr(text: str) -> str:
    return esc(text, quote=True)


# ---------------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------------


def _view_switch(ctx) -> str:
    page = ctx.copy["page"]
    return (
        '<div class="view-row"><label class="view-switch" for="view-detail">'
        f'<span class="vs-text vs-summary">{esc(page["view_summary"])}</span>'
        '<input type="checkbox" role="switch" id="view-detail" class="vs-input" '
        f'aria-label="{_attr(page["view_aria"])}" />'
        '<span class="vs-track" aria-hidden="true"><span class="vs-knob"></span></span>'
        f'<span class="vs-text vs-detail">{esc(page["view_detailed"])}</span></label>'
        f'<span class="vs-hint">{esc(page["view_hint"])}</span></div>')


def render_status(report, ctx):
    ov = report["overview"]
    c = ctx.copy["matrix"]
    reasons = ctx.vocab["reasons"]
    page = ctx.copy["page"]
    errors = ov.get("errors", 0)
    split = fill(c["split"], passed=ov["passed"], failed=ov["failed"],
                 inconclusive=ov.get("inconclusive", 0), errors=errors,
                 s="" if errors == 1 else "s")
    # The finer states under Failed and Error (Detailed only); the parts that are zero are left
    # out. Inconclusive is all Blocked, so it needs no line.
    tips = {"time_limit": reasons["processing"]["description"],
            "undelivered": reasons["unroutable"]["description"],
            "setup": ctx.copy["framework_tip"],
            "unclassified": c["unclassified_tip"]}
    finer = []
    for verdict, tmpl in (("fail", c["fail_detail"]), ("error", c["error_detail"])):
        parts = [f'<span class="blocked-n" title="{_attr(tips[k])}">{n} '
                 f'{esc(c["breakdown"][k])}</span>'
                 for k, n in ((ov.get("breakdown") or {}).get(verdict) or {}).items()
                 if n and k in tips]
        if parts:
            finer.append(fill(esc(tmpl), list=", ".join(parts)))
    finer_html = f'<p class="split split-finer">{" ".join(finer)}</p>' if finer else ""
    errors_line = fill(c["errors_line_one" if errors == 1 else "errors_line"], n=errors)
    outage = ""
    if ov["outage"]:
        outage = ('<p class="outage-line detail-only">'
                  + fill(c["outage"], errors=ov["outage"]["errors"], ran=ov["outage"]["ran"])
                  + '</p>')
    pct = f' ({ov["pct"]}%)' if ov["pct"] is not None else ""
    lines = []
    # Per credential purpose (iter-5); data from before it has only the old collections.
    groups = ov.get("purposes")
    if groups is None:
        groups = ov["collections"]
    for coll in groups:
        name = esc(ctx.copy["purposes"][coll["key"]] if "name" not in coll else coll["name"])
        notes = ""
        if coll.get("errors"):
            notes += (f'<span class="cl-left">· {coll["errors"]} '
                      f'{esc(c["error_word" if coll["errors"] == 1 else "errors_word"])}</span>')
        cpct = f' ({coll["pct"]}%)' if coll["pct"] is not None else ""
        lines.append(f'<li><span class="cl-name">{name}</span>'
                     f'{bar(coll["passed"], coll["total"], "bar-120")}'
                     f'<span class="cl-fig"><span class="cl-stat">'
                     f'{esc(fill(c["coll_passed"], passed=coll["passed"], total=coll["total"]))}'
                     f'{cpct}</span>{notes}</span></li>')
    dropped = ov.get("dropped")
    dropped_html = ""
    if dropped:
        text = fill(c["dropped"], day=day(dropped["since"]), names=", ".join(dropped["names"]))
        dropped_html = f'<p class="cl-dropped">{esc(text)}</p>'
    switch = _view_switch(ctx)
    return (
        f'<section class="band" aria-label="{_attr(page["status_aria"])}">'
        '<div class="wrap band-grid">'
        '<div class="status">'
        f'<p class="headline detail-only"><span class="figure">{ov["passed"]} / {ov["total"]}</span>'
        f'<span class="fig-text">{esc(c["headline"])}{pct}</span></p>'
        '<div class="detail-only">'
        f'<p class="split">{esc(split)}</p>{finer_html}</div>'
        f'{switch}<p class="summary-text summary-only">{esc(ctx.copy["summary_text"])}</p>'
        f'{outage}</div>'
        f'<div class="score summary-only">'
        f'<p class="score-figure">{ov["passed"]} / {ov["total"]}</p>'
        f'<p class="score-text">{esc(c["headline"])}</p>'
        f'<p class="score-errors">{esc(errors_line)}</p></div>'
        f'<div class="coll-part detail-only"><ul class="coll-lines">{"".join(lines)}</ul>'
        f'{dropped_html}<p class="cl-note">{esc(ctx.copy["overview_note"])}</p></div>'
        '</div></section>'
    )


# ---------------------------------------------------------------------------
# Results matrix
# ---------------------------------------------------------------------------


def _wallet_th(col, ctx) -> str:
    c = ctx.copy["matrix"]
    tip = col["tip"]
    note = c["no_report"] if tip["no_report"] else ""
    lines = [tip["label"] + note]
    if tip["build"]:
        lines.append(fill(c["tip_build"], build=build_text(tip["build"], ctx)))
    if tip["package"]:
        lines.append(tip["package"])
    if tip["device"]:
        lines.append(device_text(tip["device"], ctx))
    if tip["updated"]:
        lines.append(fill(c["tip_updated"], **{"from": tip["updated"]["from"],
                                               "to": tip["updated"]["to"]}))
    elif tip["update_available"]:
        lines.append(c["tip_update_available"])
    name = esc(col["name"])
    if col["variant"]:
        name += f'<span class="variant"> ({esc(col["variant"])})</span>'
    ver = ""
    if col["build"]:
        build = col["build"]
        text = (f'{esc(build["main"])}<span class="ver-code"> ({esc(build["code"])})</span>'
                if build["main"] and build["code"] else esc(build_text(build, ctx)))
        ver = f'<span class="ver mono detail-only">{text}</span>'
    return (f'<th scope="col" class="wcol" title="{_attr(_lines(lines))}">'
            f'<span class="wlabel">{ctx.icon(col["icon"])}'
            f'<span class="wname">{name}</span></span>{ver}</th>')


def _td(cell, flow, report, ctx) -> str:
    c = ctx.copy["matrix"]
    vocab = ctx.vocab
    state = cell["state"]
    if state == "none":
        return (f'<td class="cell s-none" title="{esc(c["no_test"])}">'
                f'<span class="mark">{ctx.glyph("none")}</span></td>')
    cls = f"cell s-{state}"
    if state == "blocked":
        what = cell["blocked_type"]
        tmpl = vocab["blocked"]["tip_typed" if what["typed"] else "tip_untyped"]
        title = [fill(tmpl, type=type_title(what, ctx) if what["typed"] else what["key"])]
    elif state == "undelivered":
        title = [vocab["undelivered"]["tip"][flow]]
    else:
        title = [vocab["states"][state]]
    if cell["reason"]:
        meta = vocab["reasons"][cell["reason"]]
        title.append(fill(c["reason_line"], label=meta["label"], description=meta["description"]))
    # The short caption under the mark: the reason, else blocked / not delivered; a retry wins.
    short = (vocab["reasons"]["blocked" if state == "blocked" else
                             "unroutable" if state == "undelivered" else cell["reason"]]["short"]
             if state in ("blocked", "undelivered") or cell["reason"] else None)
    if cell["flaky"]:
        short = c["retry_caption"]
    caption = f'<span class="reason detail-only">{esc(short)}</span>' if short else ""
    if cell["detail"]:
        title.append(cell["detail"])
    if cell["reached"]:
        n = cell["steps"]
        reached = vocab["steps"][flow][cell["reached"]]["label"]
        title.append(fill(c["reached"], reached=reached, n=n, s="" if n == 1 else "s"))
    if cell["flaky"]:
        cls += " flaky"
        k = cell["earlier_attempts"]
        title.append(fill(c["retry"], attempts=cell["attempts"], earlier=k,
                          s="" if k == 1 else "s"))
    change = cell["change"]
    marker = ""
    if change:
        meta = vocab["changes"][change]
        compared = report["run"]["compared_to"]
        was = cell["previous_reason"]
        if change == "reason" and not was:
            note = meta["tooltip_unknown"]
        else:
            # A category the text does not know (an old run's) is named as it was recorded.
            was_label = vocab["reasons"][was]["label"] if was in vocab["reasons"] else was
            note = fill(meta["tooltip"], prev_date=day(compared) if compared else "",
                        prev_reason=was_label)
        title.append(note)
        if change in ("fixed", "broke"):
            cls += f" change-{change}"
            marker = (f'<span class="chg chg-{change} detail-only" aria-hidden="true">'
                      f'{CHANGE_GLYPH[change]}</span>')
    # The mark follows the verdict in both views (user, 2026-12-17); the caption and tooltip
    # keep the finer state.
    verdict = cell.get("verdict")
    detailed = (f'<span class="cv detail-only" title="{_attr(_lines(title))}">'
                f'<span class="mark">{ctx.glyph(verdict or state)}{marker}</span>{caption}</span>')
    if not verdict:                 # a skipped cell, or data from before the verdicts
        return f'<td class="{cls}" title="{_attr(_lines(title))}">{detailed}</td>'
    return (f'<td class="{cls} v-{verdict}">'
            f'<span class="cv summary-only" title="{_attr(_verdict_tip(cell, verdict, ctx))}">'
            f'<span class="mark">{ctx.glyph(verdict)}</span></span>{detailed}</td>')


def _verdict_tip(cell, verdict, ctx) -> str:
    """The Summary cell's tooltip: the verdict, and the short reason when there is one
    ("Fail: rejected"). Inconclusive is always "no credential to present"."""
    vocab = ctx.vocab
    if verdict == "incon":
        return ctx.copy["verdicts"]["incon"]["tip"]
    state = cell["state"]
    key = ("blocked" if state == "blocked" else "unroutable" if state == "undelivered"
           else cell["reason"])
    term = ctx.copy["verdicts"][verdict]["term"]
    if key and key in vocab["reasons"]:
        return fill(ctx.copy["verdicts"]["tip_with_reason"], verdict=term,
                    reason=vocab["reasons"][key]["short"])
    return term


def type_title(ctype, ctx) -> str:
    """"PID as SD-JWT"; "Type not set" for untyped rows. An unknown format code shows as is."""
    if not ctype.get("name"):
        return ctx.copy["matrix"]["type_untyped"]
    fmt = ctype.get("format")
    return fill(ctx.copy["matrix"]["type_title"], name=ctype["name"],
                format=ctx.copy["formats"].get(fmt, fmt or ""))


def _agent_row(row, role, report, ctx) -> str:
    cells = "".join(_td(cell, row["flow"], report, ctx) for cell in row["cells"])
    tip = row["full_label"]
    if row.get("offer_delivery"):
        tip = f'{tip}\n{ctx.vocab["offer_delivery"][row["offer_delivery"]]}'
    return (
        f'<tr class="agent role-{role}">'
        f'<th scope="row" class="row-head" title="{_attr(tip)}">'
        f'<span class="label">{ctx.icon(row["icon"])}'
        f'<span class="lines"><span class="name">{esc(row["label"])}</span>'
        f'</span></span></th>'
        f'{cells}</tr>'
    )


def _purpose_body(purpose, ncols, report, ctx) -> str:
    """One purpose: its band, then per credential type a type row, a role row per role and the
    role's agent rows."""
    c = ctx.copy["matrix"]
    span = ncols + 1
    notes = ""
    if purpose.get("errors"):
        n = purpose["errors"]
        notes += (f'<span class="cb-note">'
                  f'· {n} {esc(c["error_word" if n == 1 else "errors_word"])}</span>')
    body = [f'<tr class="purpose-band"><th scope="rowgroup" colspan="{span}">'
            f'<span class="band-label"><span class="pb-name">'
            f'{esc(ctx.copy["purposes"][purpose["key"]])}</span>'
            f'<span class="detail-only"><span class="cb-stat">'
            f'{stat(purpose["passed"], purpose["total"], purpose["pct"])} '
            f'{esc(c["purpose_stat"])}</span>{notes}</span></span></th></tr>']
    for ctype in purpose["types"]:
        caption = c["join_types"].join(c["join_formats"].join(pair) for pair in ctype["ids"])
        tcap = (f'<span class="tb-cap mono detail-only">{esc(caption)}</span>'
                if caption else "")
        body.append(f'<tr class="type-band"><th scope="rowgroup" colspan="{span}">'
                    f'<span class="band-label"><span class="tb-name">'
                    f'{esc(type_title(ctype, ctx))}</span>{tcap}</span></th></tr>')
        for role in ctype["roles"]:
            body.append(f'<tr class="role-band role-{role["role"]}"><th scope="rowgroup" '
                        f'colspan="{span}"><span class="band-label">'
                        f'{esc(ctx.copy["roles"][role["role"]])}</span></th></tr>')
            body.extend(_agent_row(row, role["role"], report, ctx) for row in role["rows"])
    return (f'<tbody class="purpose" id="{esc(purpose["anchor"], quote=True)}">'
            f'{"".join(body)}</tbody>')


def _key(report, ctx) -> str:
    c = ctx.copy["matrix"]
    vocab = ctx.vocab
    key = report["matrix"]["key"]
    sep = esc(c["key_sep"])
    verdicts = ctx.copy["verdicts"]
    # The four marks, as in the Summary; the finer labels under the marks are explained by the
    # reason key below.
    items = [(v, esc(verdicts[v]["term"]), esc(verdicts[v]["key_detail"]))
             for v in ("pass", "fail", "incon", "error")]
    lis = [f'<li><span class="k-glyph">{decorative(ctx.glyph(state))}</span>'
           f'<span><strong>{term}</strong>{sep}{text}</span></li>' for state, term, text in items]
    changes = ""
    if key["change_since"]:
        changes = (
            '<ul class="key key-changes detail-only">'
            f'<li><span class="k-glyph"><span class="chg chg-fixed">{CHANGE_GLYPH["fixed"]}'
            f'</span></span><span><strong>{esc(c["key_started"])}</strong> '
            f'{esc(fill(c["key_started_since"], date=day(key["change_since"])))}</span></li>'
            f'<li><span class="k-glyph"><span class="chg chg-broke">{CHANGE_GLYPH["broke"]}'
            f'</span></span><span><strong>{esc(c["key_stopped"])}</strong> '
            f'{esc(c["key_stopped_since"])}</span></li></ul>')
    entries = []
    for entry in key["reasons"]:
        meta = vocab["reasons"][entry["key"]]
        entries.append(f'<div><dt>{esc(meta["label"])}</dt><dd>{esc(meta["description"])} · '
                       f'{entry["count"]} {esc(c["in_matrix"])}</dd></div>')
    reasons = ""
    if entries:
        reasons = (f'<div class="reason-key detail-only"><p class="caption">'
                   f'{esc(c["reason_key_caption"])}</p><dl>{"".join(entries)}</dl></div>')
    verdicts = ctx.copy["verdicts"]
    line = "".join(f'<li title="{_attr(verdicts[v]["tip"])}">'
                   f'<span class="k-glyph">{decorative(ctx.glyph(v))}</span>'
                   f'{esc(verdicts[v]["term"])}</li>' for v in ("pass", "fail", "incon", "error"))
    return (f'<div class="key-block"><ul class="key-line summary-only">{line}</ul>'
            f'<ul class="key detail-only">{"".join(lis)}</ul>{changes}{reasons}</div>')


def _devices_note(devices, ctx) -> str:
    c = ctx.copy["matrix"]
    groups = devices["groups"]
    if len(groups) == 1:
        text = fill(c["devices_one"], phrase=device_text(groups[0]["device"], ctx))
        was = devices["compared"]
        if was:
            quant = (c["devices_all"] if was["changed"] == was["of"]
                     else fill(c["devices_some"], k=was["changed"], n=was["of"]))
            where = device_text(was["where"], ctx) if was["where"] else c["devices_elsewhere"]
            text += fill(c["devices_was"], day=day(was["ts"]), quant=quant, where=where)
        return text
    parts = []
    for group in groups:
        names = group["wallets"]
        parts.append(fill(c["devices_many"], who=join_names(names, ctx),
                          phrase=device_text(group["device"], ctx)))
    return " ".join(parts)


def render_results(report, ctx):
    c = ctx.copy["matrix"]
    m = report["matrix"]
    if m["empty"]:
        text = c["empty_no_tests"] if m["empty"] == "no_tests" else c["empty_no_pass"]
        return (f'<section class="sec" id="results"><h2>{esc(c["results_heading"])}</h2>'
                f'<p class="empty">{esc(text)}</p></section>')
    head = (f'<tr><th scope="col" class="corner"><span class="sr-only">{esc(c["corner"])}</span>'
            '</th>' + "".join(_wallet_th(col, ctx) for col in m["columns"]) + '</tr>')
    fit = " ".join(cls for cls, on in (("fit-desktop", m["fit"]["desktop"]),
                                       ("fit-mobile", m["fit"]["mobile"])) if on)
    ncols = len(m["columns"])
    bodies = "".join(_purpose_body(p, ncols, report, ctx) for p in m["purposes"])
    note = ""
    if report.get("devices"):
        note = (f'<p class="caption devices-note detail-only">'
                f'{esc(_devices_note(report["devices"], ctx))}</p>')
    # An outage run gets a mark beside the heading in Summary: the sentence is its tooltip.
    mark = ""
    out = report["overview"].get("outage")
    if out:
        mark = (f'<span class="outage-mark summary-only" '
                f'title="{_attr(fill(c["outage"], errors=out["errors"], ran=out["ran"]))}">'
                f'<span aria-hidden="true">\u25c7</span> {esc(c["outage_mark"])}</span>')
    return (
        f'<section class="sec" id="results"><h2>{esc(c["results_heading"])}{mark}</h2>'
        f'{_key(report, ctx)}'
        f'<div class="matrix-frame"><div class="matrix-wrap {fit}"><table class="matrix">'
        f'<thead>{head}</thead>{bodies}</table></div></div>{note}</section>'
    )


# ---------------------------------------------------------------------------
# Where the flow broke down
# ---------------------------------------------------------------------------


def _flow_row(suite, data, ctx) -> str:
    c = ctx.copy["matrix"]
    vocab = ctx.vocab
    title = vocab["suites"][suite]
    low = title.lower()
    nodes = []
    for step in data["steps"]:
        meta = vocab["steps"][suite][step["key"]]
        n = step["stopped"]
        lines = "".join(f'<span class="s-reason">{r["count"]} '
                        f'{esc(vocab["reasons"][r["key"]]["short"])}</span>'
                        for r in step["reasons"])
        tip = [fill(c["flow_step_tip"], label=meta["label"], caption=meta["caption"])]
        tip.append(fill(c["flow_stopped_tip"], n=n, suite=low, s="" if n == 1 else "s") if n
                   else fill(c["flow_clear_tip"], suite=low))
        count_html = (f'<span class="n">{n}</span><span class="unit">{esc(c["flow_stopped"])}'
                      '</span>' if n else '<span class="n none">&mdash;</span>')
        nodes.append(
            f'<li class="stage {"stopped" if n else "clear"}" title="{_attr(_lines(tip))}">'
            '<span class="dot"></span>'
            f'<span class="s-label">{esc(meta["label"])}</span>'
            f'<span class="s-count">{count_html}</span>'
            + (f'<span class="s-reasons">{lines}</span>' if lines else "")
            + "</li>"
        )
    done = data["done"]
    tip = fill(c["flow_done_tip"], n=done, suite=low, s="" if done == 1 else "s")
    nodes.append(
        f'<li class="stage done" title="{_attr(tip)}">'
        '<span class="dot"></span>'
        f'<span class="s-label">{esc(c["flow_complete"])}</span>'
        f'<span class="s-count"><span class="n">{done}</span>'
        f'<span class="unit">{esc(c["flow_passed"])}</span></span></li>'
    )
    return (f'<div class="flow-row"><div class="flow-suite">{esc(title)}</div>'
            f'<ol class="stages">{"".join(nodes)}</ol></div>')


def _off_line_note(off, ctx) -> str:
    if not off:
        return ""
    c = ctx.copy["matrix"]
    total = off["count"]
    one = total == 1
    head = fill(c["off_head_one" if one else "off_head_many"], n=total)
    if off["unrecorded"]:
        tail = c["off_unrecorded_one" if one else "off_unrecorded_many"]
    else:
        tail = c["off_testing_one" if one else "off_testing_many"]
    return f'<p class="caption off-line">{head}{tail}</p>'


def render_flow(report, ctx):
    flow = report.get("flow")
    if not flow:
        return ""
    c = ctx.copy["matrix"]
    rows = "".join(_flow_row(suite, flow[suite], ctx) for suite in ("issuance", "verification"))
    return (
        f'<section class="sec flowline detail-only" id="flow"><h2>{esc(c["flow_heading"])}</h2>'
        f'<p class="caption">{esc(c["flow_caption"])}</p>'
        f'{rows}{_off_line_note(flow["off_line"], ctx)}</section>'
    )


# ---------------------------------------------------------------------------
# Since the run of ...
# ---------------------------------------------------------------------------


def _move_list(title: str, items: list, multi: bool, ctx) -> str:
    c = ctx.copy["matrix"]
    parts = [f'<div class="move-list"><h4>{esc(title)} ({len(items)})</h4>']
    if not items:
        parts.append(f'<p class="none">{esc(c["moves_none"])}</p>')
    current = None
    open_ul = False
    for item in items:
        if multi and item["collection"] != current:
            if open_ul:
                parts.append("</ul>")
            parts.append(f'<p class="mini-label">{esc(item["collection"])}</p>')
            current = item["collection"]
            open_ul = False
        if not open_ul:
            parts.append("<ul>")
            open_ul = True
        text = fill(c["move_item"], row=item["row"], role=ctx.vocab["roles"][item["flow"]],
                    column=item["column"])
        parts.append(f"<li>{esc(text)}</li>")
    if open_ul:
        parts.append("</ul>")
    parts.append("</div>")
    return "".join(parts)


def render_since(report, ctx):
    ch = report.get("changes")
    if not ch:
        return ""
    c = ctx.copy["matrix"]
    since = esc(day(ch["since"]))
    out = ""
    both = ch["both"]
    if both:
        line = (f'<strong>{esc(c["both_lead"])}</strong> {plural(both["n"])}. '
                f'{esc(c["both_now"])} {stat(both["passed_now"], both["n"], both["pct_now"])}, '
                f'{esc(c["both_then"])} {stat(both["passed_then"], both["n"], both["pct_then"])}.')
        out += f'<p class="lead-s">{line}</p>'
    if ch["left_out_then"]:
        out += ('<p class="caption">'
                + fill(esc(c["left_out_then"]), left=ch["left_out_then"], both=both["n"],
                       day=since) + '</p>')
    new = ch["new"]
    if new:
        out += (f'<p class="lead-s"><strong>{esc(c["new_lead"])}</strong> {plural(new["n"])}. '
                f'{esc(c["new_passed"])} {stat(new["passed"], new["n"], new["pct"])}.</p>')
    if ch["stopped_then"]:
        n = ch["stopped_then"]
        one = n == 1
        out += ('<p class="caption">'
                + fill(esc(c["stopped_then"]), n=n, s="" if one else "s", day=since,
                       them="it" if one else "them") + '</p>')
    after = esc(c["was_outage"]) if ch["was_outage"] else ""
    moves = ('<div class="moves">'
             + _move_list(c["started_title"], ch["started"], ch["grouped"], ctx)
             + _move_list(c["stopped_title"], ch["stopped"], ch["grouped"], ctx)
             + "</div>")
    return (f'<div class="hist-part detail-only"><h3>{esc(c["since_title"])} '
            f'{since}{after}</h3>{out}{moves}</div>')

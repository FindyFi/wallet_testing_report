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
    tip = _attr(ctx.copy["framework_tip"])
    extra = (f'{SEP}<span class="uncounted" title="{tip}">'
             f'{ov["not_counted"]} {esc(c["not_counted"])}</span>' if ov["not_counted"] else "")
    blocked_part = (f'{SEP}<span class="blocked-n" title="{_attr(reasons["blocked"]["description"])}">'
                    f'{ov["blocked"]} {esc(c["blocked"])}</span>' if ov["blocked"] else "")
    blocked_part += (f'{SEP}<span class="blocked-n" '
                     f'title="{_attr(reasons["unroutable"]["description"])}">'
                     f'{ov["undelivered"]} {esc(c["undelivered"])}</span>'
                     if ov["undelivered"] else "")
    outage = ""
    if ov["outage"]:
        outage = ('<p class="outage-line">'
                  + fill(c["outage"], errors=ov["outage"]["errors"], ran=ov["outage"]["ran"])
                  + '</p>')
    pct = f' ({ov["pct"]}%)' if ov["pct"] is not None else ""
    lines = []
    for coll in ov["collections"]:
        name = esc(coll["name"])
        if coll["anchor"]:
            name = f'<a href="#{esc(coll["anchor"], quote=True)}">{name}</a>'
        notes = ""
        if coll["not_counted"]:
            notes += (f'<span class="cl-left" title="{tip}">'
                      f'· {coll["not_counted"]} {esc(c["not_counted"])}</span>')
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
        f'<p class="headline"><span class="figure">{ov["passed"]} of {ov["total"]}</span>'
        f'<span class="fig-text">{esc(c["headline"])}{pct}</span></p>'
        f'<p class="split">{ov["failed"]} {esc(c["failed"])}{SEP}{ov["inconclusive"]} '
        f'{esc(c["inconclusive"])}{blocked_part}{extra}</p>{outage}'
        f'{switch}</div>'
        f'<div class="coll-part"><ul class="coll-lines">{"".join(lines)}</ul>'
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
        title = [fill(tmpl, type=what["key"])]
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
    return (f'<td class="{cls}" title="{_attr(_lines(title))}">'
            f'<span class="mark">{ctx.glyph(state)}{marker}</span>{caption}</td>')


def _collection_body(coll, ncols, report, ctx) -> str:
    c = ctx.copy["matrix"]
    span = ncols + 2
    cap = f'<span class="cb-cap">{esc(c["other_caption"])}</span>' if coll["other_caption"] else ""
    notes = ""
    if coll["not_counted"]:
        notes += (f'<span class="cb-note" title="{_attr(ctx.copy["framework_tip"])}">'
                  f'· {coll["not_counted"]} {esc(c["not_counted"])}</span>')
    body = [f'<tr class="coll-band"><th scope="rowgroup" colspan="{span}">'
            f'<span class="band-label"><span class="cb-name">{esc(coll["name"])}</span>'
            f'<span class="cb-stat">{stat(coll["passed"], coll["total"], coll["pct"])} '
            f'{esc(c["passed_word"])}</span>{notes}{cap}</span></th></tr>']
    for block in coll["blocks"]:
        caption = c["join_types"].join(c["join_formats"].join(pair) for pair in block["formats"])
        tcap = (f'<span class="tb-cap mono detail-only">{esc(caption)}</span>'
                if caption else "")
        title = block["title"] or ctx.vocab["roles_plural"][block["flow"]]
        body.append(f'<tr class="type-band"><th scope="rowgroup" colspan="{span}">'
                    f'<span class="band-label"><span class="tb-name">'
                    f'{esc(title)}</span>{tcap}</span></th></tr>')
        for row in block["rows"]:
            role = (f' <span class="role">{esc(ctx.vocab["roles"][row["flow"]])}</span>'
                    if coll["typed"] else "")
            cells = "".join(_td(cell, row["flow"], report, ctx) for cell in row["cells"])
            total = fill(c["row_total"], passed=row["passed"], total=row["total"])
            body.append(
                '<tr class="agent">'
                f'<th scope="row" class="row-head" title="{_attr(row["full_label"])}">'
                f'<span class="label">{ctx.icon(row["icon"])}'
                f'<span class="lines"><span class="name">{esc(row["label"])}{role}</span>'
                f'<span class="m-total m-only">{esc(total)}</span></span></span></th>'
                f'{cells}'
                f'<td class="rt">{stat(row["passed"], row["total"])}'
                f'{bar(row["passed"], row["total"], "bar-48")}</td></tr>'
            )
    return f'<tbody class="coll" id="{esc(coll["anchor"], quote=True)}">{"".join(body)}</tbody>'


def _key(report, ctx) -> str:
    c = ctx.copy["matrix"]
    vocab = ctx.vocab
    key = report["matrix"]["key"]
    failed = (f'<span class="summary-only">{esc(c["key_failed_summary"])}</span>'
              f'<span class="detail-only">{esc(c["key_failed_detail"])}</span>')
    sep = esc(c["key_sep"])
    items = [
        ("pass", esc(c["key_passed_term"]), esc(c["key_passed"])),
        ("fail", esc(c["key_failed_term"]), failed),
        ("incon", esc(c["key_incon_term"]), esc(c["key_incon"])),
    ]
    if key["show_blocked"]:
        items.append(("blocked", f'{esc(c["key_blocked_term"])}</strong> {esc(c["key_or"])} '
                                 f'<strong>{esc(c["key_undelivered_term"])}',
                      esc(vocab["blocked"]["key_text"])))
    if key["show_not_counted"]:
        items.append(("uncounted", esc(c["key_uncounted_term"]), esc(c["key_uncounted"])))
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
    return f'<div class="key-block"><ul class="key">{"".join(lis)}</ul>{changes}{reasons}</div>'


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
            '</th>' + "".join(_wallet_th(col, ctx) for col in m["columns"])
            + f'<th scope="col" class="rt-head"><span>{esc(c["passed_head"])}</span></th></tr>')
    fit = " ".join(cls for cls, on in (("fit-desktop", m["fit"]["desktop"]),
                                       ("fit-mobile", m["fit"]["mobile"])) if on)
    ncols = len(m["columns"])
    bodies = "".join(_collection_body(coll, ncols, report, ctx) for coll in m["collections"])
    note = ""
    if report.get("devices"):
        note = (f'<p class="caption devices-note detail-only">'
                f'{esc(_devices_note(report["devices"], ctx))}</p>')
    return (
        f'<section class="sec" id="results"><h2>{esc(c["results_heading"])}</h2>'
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

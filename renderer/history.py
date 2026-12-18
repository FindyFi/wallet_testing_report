"""The History section: count bars, testing-tool changelog, run table.

Renders report["history"], report["changelog"] and the since-block the matrix module passes in.
It formats (dates, plurals, joining names) and lays out (a precomputed count times the view's
scale, slot index to x, label thinning, the bracket, the strip's lanes); it never counts, selects
or decides. All wording is in template/text.json ("history_text" holds the sentences with
holes, "why" the reasons a run is in the chart)."""

from __future__ import annotations

from .common import (BAR_GEOMETRY, esc, fill, fmt_date, join_names, nb_day, plural, run_date,
                     run_dt, day, date_range, slugify, stat)

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


# ---------------------------------------------------------------------------
# sentences
# ---------------------------------------------------------------------------

def _t(ctx) -> dict:
    return ctx.copy["history_text"]


def _cases(ctx, n: int) -> str:
    return plural(n, _t(ctx)["unit_case"])


def _why_text(ctx, why: list) -> str:
    """The reasons a run is in the chart, from their codes, joined with semicolons."""
    out = []
    for item in why:
        text = ctx.copy["why"][item["kind"]]
        values = {"names": join_names(item["names"], ctx)} if "names" in item else {}
        values.update({k: item[k] for k in ("from", "to") if k in item})
        out.append(fill(text, **values))
    return "; ".join(out)


def _split(ctx, passed, failed, no_verdict) -> str:
    return _t(ctx)["split"].format(passed=passed, failed=failed, no_verdict=no_verdict)


def _gap_text(ctx, gap: dict) -> str:
    t = _t(ctx)
    if gap["kind"] == "nothing_passed":
        return t["gap_nothing_passed"].format(cases=_cases(ctx, gap["n"]))
    n = gap["n"]
    return t["gap_no_result_skipped"].format(n=n) if n else t["gap_no_result"]


def _bar_title(ctx, slot: dict, label: str, cell: dict, drop, week: bool) -> str:
    t = _t(ctx)
    text = t["bar_title"].format(
        date=run_date(slot["ts"]), label=label,
        split=_split(ctx, cell["passed"], cell["failed"], cell["no_verdict"]),
        cases=_cases(ctx, cell["total"]), pct=cell["pct"])
    if cell["not_counted"]:
        text += t["bar_not_counted"].format(n=cell["not_counted"])
    if drop and drop["out"]:
        text += t["bar_dropped_out"].format(names=", ".join(drop["out"]))
    if drop and drop["back"]:
        text += t["bar_back"].format(names=", ".join(drop["back"]))
    if drop and drop["joined"]:
        text += t["bar_joined"].format(names=", ".join(drop["joined"]))
    if slot["why"]:
        why = _why_text(ctx, slot["why"])
        text += (t["bar_week_why"] if week else t["bar_earlier_why"]).format(why=why)
    return text


def _glyph_title(ctx, slot: dict) -> str:
    t = _t(ctx)
    date = run_date(slot["ts"])
    if slot["outage"]:
        return t["glyph_outage"].format(date=date, errors=slot["outage"]["errors"],
                                        ran=slot["outage"]["ran"])
    gap = slot["gap"]
    if gap["kind"] == "nothing_passed":
        return t["glyph_nothing_passed"].format(date=date, cases=_cases(ctx, gap["n"]))
    tail = (t["glyph_no_result_skipped"].format(n=gap["n"]) if gap["n"]
            else t["glyph_no_result_plain"])
    return t["glyph_no_result"].format(date=date, tail=tail)


def _break_title(ctx, slot: dict) -> str:
    t = _t(ctx)
    first, last = slot["first"], slot["last"]
    where = day(first) if first[:10] == last[:10] else date_range(first, last)
    text = t["break_title"].format(runs=plural(slot["runs"], t["unit_run"]), where=where)
    kinds = []
    if slot["no_result"]:
        kinds.append(t["break_no_result"].format(n=slot["no_result"]))
    if slot["nothing_passed"]:
        kinds.append(t["break_nothing_passed"].format(n=slot["nothing_passed"]))
    if slot["outages"]:
        kinds.append(plural(slot["outages"], t["unit_outage"]))
    if kinds:
        text += t["break_including"] + t["break_and"].join(kinds)
    return text


# ---------------------------------------------------------------------------
# bar panels
# ---------------------------------------------------------------------------

def _slot_x(i: int, n: int) -> str:
    return f"{(i + 0.5) / n * 100:.2f}%"


def _glyph(kind: str, x: str, y: float, title: str) -> str:
    """A baseline glyph in a slot with no bar: no result, nothing passed, outage."""
    if kind == "outage":
        shape = ('<path d="M0 -5L5 0L0 5L-5 0Z" fill="none" stroke="var(--incon)" '
                 'stroke-width="1.5"/>')
    elif kind == "nothing_passed":
        shape = ('<path d="M-4 -4L4 4M4 -4L-4 4" fill="none" stroke="var(--muted)" '
                 'stroke-width="1.5" stroke-linecap="round"/>')
    else:
        shape = '<circle r="4.5" fill="none" stroke="var(--muted)" stroke-width="1.5"/>'
    return (f'<svg class="gl gl-{slugify(kind)}" x="{x}" y="{y:.1f}" width="1" height="1" '
            f'overflow="visible"><title>{esc(title)}</title>{shape}</svg>')


def _panel(ctx, panel: dict, view: dict, current_ts: str, k: float, detailed: bool,
           view_key: str, strip: str) -> str:
    t, geo = _t(ctx), BAR_GEOMETRY
    slots = view["slots"]
    step = view["scale"]["step"]
    is_all = panel["key"] == "all"
    name = panel["name"]
    n = len(slots)
    name = ctx.copy["hist_trend_all"] if is_all else name
    label = t["label_all"] if is_all else name
    nice = panel["nice"]
    steps = nice // step
    height = k * nice
    bracket = is_all and detailed
    top = geo["top"] + (geo["bracket_pad"] if bracket else 0)

    def y(v: float) -> float:
        return top + k * (nice - v)

    grid, ylabels = [], []
    for j in range(steps + 1):
        v = j * step
        cls = ' class="base"' if j == 0 else ""
        grid.append(f'<line{cls} x1="0" x2="100%" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        if steps <= 4 or j % 2 == 0:
            ylabels.append(f'<span style="top:{y(v) - 6:.1f}px">{v}</span>')

    dts = {i: run_dt(s["ts"]) for i, s in enumerate(slots) if s["kind"] == "run"}
    # On a phone about 18px per slot is the narrowest that holds a two-digit day, so a label is
    # placed greedily by priority (this run, the first run of each month, the break labels, then
    # the rest left to right) and only when no placed label sits in the next slot either side.
    order, seen_months = [], set()
    firsts = []
    for i, s in enumerate(slots):
        if s["kind"] == "run" and (dts[i].year, dts[i].month) not in seen_months:
            seen_months.add((dts[i].year, dts[i].month))
            firsts.append(i)
    order += [i for i, s in enumerate(slots) if s["kind"] == "run" and s["current"]]
    order += firsts
    order += [i for i, s in enumerate(slots) if s["kind"] == "break"]
    order += range(n)
    placed = set(range(n)) if n <= 13 else set()    # 13 slots of 18px fit on a phone
    for i in order:
        if i not in placed and i - 1 not in placed and i + 1 not in placed:
            placed.add(i)

    def keep_m(i: int) -> str:
        return "" if i in placed else " x-skip"

    bars, labels, glyphs, hits, xlabels = [], [], [], [], []
    month_seen, after_break = None, True
    phone_months = {}
    for i, (slot, cell) in enumerate(zip(slots, panel["cells"])):
        cx = _slot_x(i, n)
        left, width = f"{i / n * 100:.2f}%", f"{100 / n:.2f}%"
        if slot["kind"] == "break":
            k_runs = slot["runs"]
            title = _break_title(ctx, slot)
            glyphs.append(
                f'<svg class="gl gl-break" x="{cx}" y="{top + height:.1f}" width="1" height="1" '
                f'overflow="visible"><title>{esc(title)}</title>'
                '<path d="M-5 4L-1 -4M1 4L5 -4" fill="none" stroke="var(--muted)" '
                'stroke-width="1.5"/></svg>')
            hits.append(f'<rect class="hit" x="{left}" y="{top - 4}" width="{width}" '
                        f'height="{height + 8:.1f}"><title>{esc(title)}</title></rect>')
            xlabels.append(f'<span class="bk{keep_m(i)}" style="left:{(i + .5) / n * 100:.2f}%">'
                           f'<span class="bk-d">+{plural(k_runs, t["unit_run"])}</span>'
                           f'<span class="bk-m">+{k_runs}</span></span>')
            after_break = True
            continue
        dt = dts[i]
        month = (dt.year, dt.month)
        show_month = after_break or month != month_seen
        month_seen, after_break = month, False
        xlabels.append((i, dt, show_month, keep_m(i)))
        if cell is None:
            continue
        if "glyph" in cell:
            gk = cell["glyph"]
            gt = _glyph_title(ctx, slot)
            hits.append(f'<rect class="hit" x="{left}" y="{top - 4}" width="{width}" '
                        f'height="{height + 8:.1f}"><title>{esc(gt)}</title></rect>')
            glyphs.append(_glyph(gk, cx, top + height - 9, gt))
            if is_all:
                text = ctx.copy["glyph_label"][gk]
                cls = "bl bl-x bl-w" + (" bl-out" if gk == "outage" else "")
                labels.append(f'<text class="{cls}" x="{cx}" y="{top + height - 22:.1f}" '
                              f'text-anchor="middle">{esc(text)}</text>')
            continue
        passed, total = cell["passed"], cell["total"]
        in_week = slot["in_week"]
        title = _bar_title(ctx, slot, label, cell, slot["drop"] if is_all else None, in_week)
        hits.append(f'<rect class="hit" x="{left}" y="{top - 4}" width="{width}" '
                    f'height="{height + 8:.1f}"><title>{esc(title)}</title></rect>')
        lo = 0
        for amount, cls in zip((cell["passed"], cell["failed"], cell["no_verdict"]),
                               ("pass", "fail", "none")):
            hi = lo + amount
            if amount:
                y1, y2 = y(hi), y(lo)
                if y2 - y1 > 2:
                    y1 += 1
                bars.append(f'<line class="seg seg-{cls}" x1="{cx}" x2="{cx}" y1="{y1:.1f}" '
                            f'y2="{y2:.1f}"/>')
            lo = hi
        text_y = y(total) - 4
        extra = ""
        if slot["outage"]:
            ot = _glyph_title(ctx, slot)
            glyphs.append(_glyph("outage", cx, y(total) - 9, ot))
            text_y = y(total) - 18
            if is_all:
                extra = (f'<text class="bl bl-x bl-w bl-out" x="{cx}" y="{text_y - 12:.1f}" '
                         f'text-anchor="middle">{esc(ctx.copy["glyph_label"]["outage"])}</text>')
        cls = ("bl bl-now" if slot["current"] else
               ("bl bl-d bl-x" if n <= 12 else ("bl bl-x" if n <= 22 else "bl bl-none")))
        if i == n - 1:
            # The last slot's label would run past the plot: end it at the bar's centre (always
            # when slots are narrow, and on phones).
            cls += " bl-end" if n > 12 else " bl-endm"
        labels.append(f'<text class="{cls}" x="{cx}" y="{text_y:.1f}" text-anchor="middle">'
                      f'{passed}/{total}</text>' + extra)

    # Desktop: the month on the first run of each month and after each break. Phone: after the
    # thinning, on the first label still visible of each month and the first visible after a
    # break; of two labels one slot apart that both show one, the earlier drops it.
    seen_m, fresh, last_vis = None, True, None
    for pos, item in enumerate(xlabels):
        if isinstance(item, str):
            fresh = True
            continue
        i, dt, show_month, skip = item
        if skip:
            continue
        month = (dt.year, dt.month)
        phone_months[pos] = fresh or month != seen_m
        seen_m, fresh = month, False
        if (last_vis is not None and phone_months[last_vis] and phone_months[pos]
                and i - xlabels[last_vis][0] < 2):
            phone_months[last_vis] = False
        last_vis = pos
    final = []
    for pos, item in enumerate(xlabels):
        if isinstance(item, str):
            final.append(item)
            continue
        i, dt, show_month, skip = item
        mon = esc(MONTHS[dt.month - 1])
        d2 = (f'<span class="d2 d2-d">{mon if show_month else ""}</span>'
              f'<span class="d2 d2-p">{mon if phone_months.get(pos) else ""}</span>')
        final.append(f'<span class="dl{skip}" style="left:{(i + .5) / n * 100:.2f}%">'
                     f'<span class="d1">{dt.day}</span>{d2}</span>')
    xlabels = final

    bracket_svg = ""
    week = view.get("week")
    if bracket and week:
        x0, x1 = week[0] / n * 100, (week[1] + 1) / n * 100
        # A short week cannot hold the words: end them at the bracket's right edge.
        mid, anchor = ((x0 + x1) / 2, "middle") if x1 - x0 >= 40 else (x1, "end")
        bracket_svg = (f'<g class="week" aria-hidden="true"><line x1="{x0:.2f}%" x2="{x1:.2f}%" '
                       f'y1="14" y2="14"/><line x1="{x0:.2f}%" x2="{x0:.2f}%" y1="14" y2="18"/>'
                       f'<line x1="{x1:.2f}%" x2="{x1:.2f}%" y1="14" y2="18"/>'
                       f'<text x="{mid:.2f}%" y="9" text-anchor="{anchor}">{esc(t["bracket"])}'
                       '</text></g>')

    # Heading: this run's split, count first as a bar reads.
    now, absent, gap = panel["now"], panel["absent"], panel["gap"]
    clauses = []
    if now:
        clauses = [t["clause_passed"].format(passed=now["passed"]),
                   t["clause_failed"].format(failed=now["failed"]),
                   t["clause_no_verdict_total"].format(no_verdict=now["no_verdict"],
                                                       total=now["total"])]
        if now["not_counted"]:
            clauses.append(t["clause_not_counted"].format(n=now["not_counted"]))
    elif absent:
        clauses = [t["clause_absent"], t["clause_last_run"].format(date=nb_day(absent["last"])),
                   t["clause_passed"].format(passed=absent["passed"]),
                   t["clause_failed"].format(failed=absent["failed"]),
                   t["clause_no_verdict"].format(no_verdict=absent["no_verdict"])]
    elif gap:
        clauses = [_gap_text(ctx, gap)]
    # Clauses never break inside; the line breaks only in the plain spaces between them.
    note = " ".join(f'<span class="tr-clause">{esc(c)}</span>' for c in clauses)
    if panel["other"]:
        note += f'<span> · {esc(ctx.copy["hist_other_caption"])}</span>'
    key = t["panel_key_html"] if is_all else ""
    head = (f'<p class="tr-head"><span class="tr-name">{esc(name)}</span> '
            f'<span class="tr-note">{note}</span>{key}</p>')
    slug = ("all" if is_all else slugify(name)) + f"-{view_key}"
    counts = view["counts"]
    runs_text = plural(counts["runs"], t["unit_run"])
    where = (t["desc_week"].format(runs=runs_text) if not counts["earlier"] and not detailed else
             t["desc_mixed"].format(runs=runs_text, week=counts["week"],
                                    earlier=plural(counts["earlier"], t["unit_earlier_run"])))
    if is_all:
        tail = (t["desc_this_run"].format(split=_split(ctx, now["passed"], now["failed"],
                                                       now["no_verdict"]),
                                          cases=_cases(ctx, now["total"])) if now else "")
        desc = f"{where}. {tail}"
    elif now:
        desc = f"{where}. " + t["desc_this_run"].format(
            split=_split(ctx, now["passed"], now["failed"], now["no_verdict"]),
            cases=_cases(ctx, now["total"]))
    else:
        desc = f"{where}."
    title_text = t["plot_title"].format(label=label)
    svg_h = top + height + 12
    thin = " thin" if n > 15 else ""
    return (
        f'<div class="tr-panel">{head}<div class="tr-row">'
        f'<div class="tr-y" aria-hidden="true" style="height:{svg_h:.1f}px">{"".join(ylabels)}'
        '</div>'
        f'<svg class="tr-plot{thin}" width="100%" height="{svg_h:.1f}" role="img" '
        f'aria-labelledby="tb-{slug}-t tb-{slug}-d">'
        f'<title id="tb-{slug}-t">{esc(title_text)}</title>'
        f'<desc id="tb-{slug}-d">{esc(desc)}</desc>'
        f'<g class="grid" aria-hidden="true">{"".join(grid)}</g>{bracket_svg}'
        f'<g class="hits">{"".join(hits)}</g>'
        f'<g class="bars">{"".join(bars)}</g>'
        f'<g class="blabels" aria-hidden="true">{"".join(labels)}</g>'
        f'<g class="glyphs">{"".join(glyphs)}</g></svg></div>'
        f'<div class="tr-row tr-xaxis" aria-hidden="true"><span></span>'
        f'<div class="tr-x">{"".join(xlabels)}</div></div>{strip}</div>'
    )


def _strip(ctx, changelog: dict) -> str:
    """The numbered marks of testing-tool updates under the All panel."""
    t, lane_px = _t(ctx), BAR_GEOMETRY["note_lane"]
    marks = sorted((e for e in changelog.get("entries") or [] if e.get("strip")),
                   key=lambda e: e["n"])
    if not marks:
        return ""
    parts = []
    for e in marks:
        s = e["strip"]
        ps, pd, lane = s["from"], s["to"], s["lane"]
        top = lane * lane_px
        date = fmt_date(e["date"])
        w = e["wallet"]
        if ps < pd:
            a = e["affected"]
            what = t["affected_given" if a["given"] else "affected_first_run"].format(
                date=fmt_date(a["from"]))
            title = t["strip_range"].format(n=e["n"], wallet=w["name"], version=w["version"],
                                            what=what, date=date, tag=e["tag"])
        else:
            title = t["strip_point"].format(n=e["n"], wallet=w["name"], version=w["version"],
                                            date=date, tag=e["tag"])
        line = (f'<line class="nl" x1="{ps:.2f}%" x2="{pd:.2f}%" y1="{top + 6}" y2="{top + 6}"/>'
                f'<line class="nh" x1="{ps:.2f}%" x2="{pd:.2f}%" y1="{top + 6}" y2="{top + 6}"/>'
                if ps < pd else f'<line class="nh" x1="{pd:.2f}%" x2="{pd:.2f}%" '
                                f'y1="{top + 6}" y2="{top + 6}"/>')
        end = pd > 90
        parts.append(
            f'<g><title>{esc(title)}</title>{line}'
            f'<line class="nt" x1="{pd:.2f}%" x2="{pd:.2f}%" y1="{top + 2}" y2="{top + 10}"/>'
            f'<text x="{pd:.2f}%" dx="{-3 if end else 3}" y="{top + 8}" '
            f'text-anchor="{"end" if end else "start"}">{e["n"]}</text></g>')
    height = lane_px * (max(e["strip"]["lane"] for e in marks) + 1)
    return (f'<div class="tr-row tr-notes"><span></span><svg width="100%" height="{height}" '
            f'role="img" aria-label="{esc(t["strip_label"])}">{"".join(parts)}</svg></div>')


def render_bars(ctx, view, changelog: dict, detailed: bool, current_ts: str) -> str:
    """The count bars of one view (`view` is history.summary or history.detailed)."""
    if not view:
        return ""
    if view.get("note"):
        return f'<p class="caption tr-none">{esc(ctx.copy["no_week_note"])}</p>'
    t = _t(ctx)
    slots = view["slots"]
    k = BAR_GEOMETRY["all_plot"] / view["scale"]["nice_all"]
    view_key = "d" if detailed else "s"
    strip = _strip(ctx, changelog) if detailed else ""
    panels = "".join(_panel(ctx, p, view, current_ts, k, detailed, view_key,
                            strip if p["key"] == "all" else "") for p in view["panels"])
    caption = ctx.copy["chart_caption_detailed" if detailed else "chart_caption_summary"]
    sentences = [ctx.copy["glyph_sentence"][g] for g in view["glyphs"]]
    extra = " ".join(sentences)
    if detailed:
        caption += t["runs_of"].format(years=t["years_and"].join(str(y) for y in view["years"]))
        caption += f" {extra}" if extra else ""
        caption += ctx.copy["notes_caption"] if changelog.get("strip_drawn") else ""
    elif extra:
        caption += " " + extra
    return (f'<figure class="trend" aria-describedby="trend-cap-{view_key}">'
            f'<p class="caption" id="trend-cap-{view_key}">{esc(caption)}</p>{panels}'
            '</figure>')


# ---------------------------------------------------------------------------
# testing-tool changelog
# ---------------------------------------------------------------------------

def render_tool_changelog(ctx, changelog: dict) -> str:
    """The "Testing tool changelog" table (Detailed view); "" with no entries."""
    t = _t(ctx)
    entries = changelog.get("entries") or []
    if not entries:
        return ""
    body = []
    for e in entries:
        if e["wallet"]:
            line = ""
            if e["affected"]:
                a = e["affected"]
                line = t["affected_given" if a["given"] else "affected_first_run"].format(
                    date=fmt_date(a["from"]))
            if not e["strip"]:
                line += (" · " if line else "") + t["not_drawn"]
            sub = f'<span class="tl-sub">{esc(line)}</span>' if line else ""
            who = (f'<span class="tl-name">{esc(e["wallet"]["name"])}</span> '
                   f'<span class="tl-ver mono">{esc(e["wallet"]["version"])}</span>{sub}')
            num = str(e["n"])
        else:
            who, num = f'<span class="tl-all">{esc(t["all_wallets"])}</span>', ""
        body.append(f'<tr><td class="tl-n">{num}</td><td class="tl-date">{fmt_date(e["date"])}</td>'
                    f'<td class="tl-who">{who}</td>'
                    f'<td class="tl-note">{esc(e["note"])}</td></tr>')
    intro = ctx.copy["tool_intro"] + (ctx.copy["tool_intro_strip"]
                                      if changelog.get("strip_drawn") else "")
    updated, wallet, change = t["changelog_head"]
    head = ('<tr><th scope="col" class="tl-n"><span aria-hidden="true">#</span>'
            f'<span class="sr-only">{esc(t["changelog_number"])}</span></th>'
            f'<th scope="col" class="tl-date">{esc(updated)}</th>'
            f'<th scope="col" class="tl-who">{esc(wallet)}</th><th scope="col">{esc(change)}'
            '</th></tr>')
    return (f'<div class="hist-part detail-only"><h3>{esc(t["changelog_heading"])}</h3>'
            f'<p class="tool-intro">{esc(intro)}</p>'
            f'<table class="tool-log"><thead>{head}</thead><tbody>{"".join(body)}</tbody>'
            '</table></div>')


# ---------------------------------------------------------------------------
# run table
# ---------------------------------------------------------------------------

def render_run_table(ctx, table) -> str:
    """"Run history": the listed runs, newest first, with the chart's figures as text."""
    if not table:
        return ""
    t = _t(ctx)
    names = table["collections"]
    run_h, why_h, builds_h, drop_h = t["run_table_head"]
    all_name = ctx.copy["hist_trend_all"]
    head = (f"<tr><th scope='col'>{esc(run_h)}</th><th scope='col'>{esc(all_name)}</th>"
            + "".join(f"<th scope='col'>{esc(g)}</th>" for g in names)
            + f"<th scope='col'>{esc(why_h)}</th><th scope='col'>{esc(builds_h)}</th>"
            f"<th scope='col'>{esc(drop_h)}</th></tr>")
    rows = []
    for run in table["rows"]:
        now = f'<span class="now">{esc(t["this_run"])}</span>' if run["current"] else ""
        outage = (f'<span class="rh-out">{esc(t["outage_line"].format(**run["outage"]))}</span>'
                  if run["outage"] else "")

        def cell(label, fig, extra=""):
            if not fig:
                return f"<td class='none' data-label='{esc(label)}'>&mdash;</td>"
            sub = t["row_sub"].format(**fig) + extra
            return (f"<td data-label='{esc(label)}'>{stat(fig['passed'], fig['total'], fig['pct'])}"
                    f"<span class='rh-sub'>{esc(sub)}</span></td>")

        def unc(fig):
            return t["row_not_counted"].format(n=fig["not_counted"]) \
                if fig and fig["not_counted"] else ""

        if run["all"]:
            cells = [cell(all_name, run["all"], unc(run["all"])).replace("</td>", outage + "</td>")]
            cells += [cell(g, run["collections"][g], unc(run["collections"][g])) for g in names]
        else:
            text = (f'<span class="rh-out">{esc(t["outage_line"].format(**run["outage"]))}</span>'
                    if run["outage"] else esc(_gap_text(ctx, run["gap"])))
            cells = [f"<td class='nil' data-label='{all_name}'>{text}</td>"]
            cells += [f"<td class='none' data-label='{esc(g)}'>&mdash;</td>" for g in names]
        chart = run["chart"]
        if chart["in_week"]:
            why = " · ".join([t["why_week"]]
                             + ([_why_text(ctx, chart["why"])] if chart["why"] else []))
        else:
            why = _why_text(ctx, chart["why"])
        builds = ", ".join(
            f'{b["wallet"]} ' + (t["build_code"].format(version=b["version"], code=b["code"])
                                 if b["code"] is not None else b["version"])
            for b in run["builds"])
        tool_html = "".join(
            f'<span class="rh-tool">{esc(_tool_line(ctx, u))}</span>' for u in run["tool_updates"])
        drop = run["drop"]
        drop_html = "".join(f'<span class="rh-drop-l">{t["drop_labels"][key]}: '
                            f'{esc(", ".join(drop[key]))}</span>'
                            for key in ("out", "back", "joined") if drop[key])
        rows.append(
            f'<tr class="{"current" if run["current"] else ""}"><th scope="row" class="when">'
            f'{esc(run_date(run["ts"]))}{now}</th>{"".join(cells)}'
            f'<td class="rh-why" data-label="{esc(why_h)}">{esc(why)}</td>'
            f'<td class="rh-builds" data-label="{esc(builds_h)}">{esc(builds)}'
            f'{tool_html}</td>'
            f'<td class="rh-drop" data-label="{esc(drop_h)}">{drop_html}</td>'
            '</tr>')
    if table["listed"] < table["of"]:
        caption = ctx.copy["run_table_caption_limited"].format(n=table["listed"], of=table["of"])
    else:
        caption = ctx.copy["run_table_caption"]
    return (f'<div class="hist-part run-table detail-only"><h3>{esc(t["run_table_heading"])}</h3>'
            f'<p class="caption">{caption}</p>'
            f'<div class="table-wrap"><table class="hist rh"><thead>{head}</thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div></div>')


def _tool_line(ctx, update: dict) -> str:
    t = _t(ctx)
    if update["n"] is None:
        return t["tool_wide"]
    return t["tool_wallet"].format(wallet=update["wallet"], version=update["version"],
                                   n=update["n"])


# ---------------------------------------------------------------------------
# the section
# ---------------------------------------------------------------------------

def render_history(report: dict, ctx, since_html: str) -> str:
    """The whole <section id="history">, or "" when there is nothing to show. `since_html` is
    the "Since the run of" block (rendered by the matrix module)."""
    hist = report.get("history") or {}
    changelog = report.get("changelog") or {"entries": []}
    current = report["run"]["ts"]
    summary = render_bars(ctx, hist.get("summary"), changelog, False, current)
    detailed = render_bars(ctx, hist.get("detailed"), changelog, True, current)
    parts = []
    if summary:
        parts.append(f'<div class="hist-part summary-only"><h3>'
                     f'{esc(ctx.copy["history_heading_summary"])}</h3>{summary}</div>')
    if detailed:
        parts.append(f'<div class="hist-part detail-only"><h3>'
                     f'{esc(ctx.copy["history_heading_detailed"])}</h3>{detailed}</div>')
    updates = render_tool_changelog(ctx, changelog)
    if updates:
        parts.append(updates)
    if since_html:
        parts.append(since_html)
    table = render_run_table(ctx, hist.get("run_table"))
    if table:
        parts.append(table)
    if not any(parts):
        return ""
    return f'<section class="sec detail-only" id="history"><h2>History</h2>{"".join(parts)}</section>'

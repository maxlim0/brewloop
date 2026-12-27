"""Journal report: one self-contained HTML page for people, built from data/journal.jsonl.

What is in stock and the recipe for the next brew of each lot and method, where the grinders
stand, the brews of each lot with their verdicts, the recipe history and the findings. A brew
with a recording links to the brew viewer (`coffee plot`), written next to the report.
"""
from __future__ import annotations

import html
import tempfile
import webbrowser
from datetime import date
from pathlib import Path
from urllib.parse import quote

from . import journal as J
from .plot import build_html, collect

METHOD = {"v60": "V60", "espresso": "Эспрессо", "dzezva": "Джезва", "mokka": "Мока"}
GRINDER = {"comandante": "Comandante", "j-ultra": "J-Ultra"}
e = html.escape


def ddmm(d: str | None) -> str:
    return f"{d[8:10]}-{d[5:7]}" if d else ""


def mmss(s) -> str:
    return "" if s is None else f"{int(s) // 60}:{int(s) % 60:02d}"


def num(v) -> str:
    return "" if v is None else str(v).replace(".", ",")


def params(b: dict, waters: dict) -> str:
    """The brew's settings in one line, by method."""
    p = []
    if b.get("dose_g") is not None:
        p.append(f"{num(b['dose_g'])} г")
    if b.get("grind") is not None:
        p.append(f"{GRINDER.get(b.get('grinder'), '')} {b['grind']}".strip())
    if b.get("temp_c") is not None:
        p.append(f"{b['temp_c']} °C")
    m = b.get("machine")
    if m:
        p.append(f"поток {m.get('flow')}, {m.get('soak_s')} + {m.get('pause_s')}, extr. {m.get('extraction')}")
    if b.get("water_g"):
        p.append(f"{b['water_g']} г воды")
    if b.get("water_ml"):
        p.append(f"{b['water_ml']} мл")
    if b.get("start_temp_c") is not None:
        p.append(f"старт {b['start_temp_c']} °C")
    if b.get("pours"):
        p.append(" → ".join(f"{mmss(t)} {g}" if t is not None else f"{g}" for t, g in b["pours"]))
    w = waters.get(b.get("water"), {}).get("name")
    if w:
        p.append(w)
    return " · ".join(p)


def result(b: dict) -> str:
    r = []
    if b.get("drawdown_s"):
        r.append(f"стекло {mmss(b['drawdown_s'])}")
    if b.get("off_at_s"):
        r.append(f"снял {mmss(b['off_at_s'])}")
    if b.get("main_flow_gs"):
        r.append(f"{num(b['main_flow_gs'])} г/с")
    if b.get("stop_at_g"):
        r.append(f"стоп {num(b['stop_at_g'])} → {num(b.get('pump_stop_g'))} г")
    elif b.get("pump_stop_g"):
        r.append(f"насос встал {num(b['pump_stop_g'])} г")
    if b.get("yield_g"):
        r.append(f"выход ≈{num(b['yield_g'])} г")
    if b.get("cup_g"):
        r.append(f"в чашке {num(b['cup_g'])} г")
    if b.get("drink"):
        r.append(b["drink"])
    a = b.get("add_ins") or {}
    if "sugar_g" in a or "juice_g" in a:
        r.append(f"сахар {num(a.get('sugar_g'))}, сок {num(a.get('juice_g'))}")
    return " · ".join(r)


def taste(b: dict) -> str:
    t = b.get("taste") or {}
    parts = [f"{lbl} {t[k]}" for k, lbl in (("acidity", "К"), ("bitterness", "Г"), ("sweetness", "С"), ("body", "Т")) if k in t]
    if "score" in t:
        parts.append(f"<b>{t['score']}/10</b>")
    return " ".join(parts)


def recipe_block(r: dict | None) -> str:
    if not r:
        return '<p class="muted">Рецепта нет.</p>'
    args = f'<div class="args"><code>{e(r["args"])}</code></div>' if r.get("args") else ""
    since = f'после варки {ddmm(r["date"])}' if r.get("after") else f'с {ddmm(r["date"])}'
    return f'<div class="recipe"><div class="since">{since}</div>{e(r["text"])}{args}</div>'


def lot_section(s: J.State, lot_id: str) -> str:
    lot = s.lots[lot_id]
    facts = [(k, lot.get(f)) for k, f in (("Обжарщик", "roaster"), ("Происхождение", "origin"), ("Обработка", "process"),
                                          ("Высота", "altitude_m"), ("Сорт", "variety"), ("Обжарка", "roast"),
                                          ("Дескрипторы", "descriptors"), ("Рецепт обжарщика", "roaster_recipe"))]
    out = [f'<section class="lot" id="{e(lot_id)}"><h2>{e(lot["name"])}'
           + ("" if lot.get("in_stock") else ' <span class="muted">(закончилось)</span>') + "</h2>",
           "<dl>" + "".join(f"<dt>{k}</dt><dd>{e(str(v))}</dd>" for k, v in facts if v) + "</dl>"]
    if lot.get("about"):
        out.append(f'<p class="about">{e(lot["about"])}</p>')
    if lot.get("verdict"):
        out.append(f'<p class="about"><b>Оценка лота.</b> {e(lot["verdict"])}</p>')
    for m in s.methods_of(lot_id):
        mark = (lot.get("methods") or {}).get(m, {})
        head = f'{METHOD[m]} <span class="mark">{e(mark.get("mark", ""))}</span>'
        if mark.get("text"):
            head += f' <span class="muted">{e(mark["text"])}</span>'
        out.append(f"<h3>{head}</h3>")
        out.append("<h4>Рецепт на следующий раз</h4>" + recipe_block(s.recipe(lot_id, m)))
        brews = list(reversed(s.brews_of(lot_id, m)))
        if brews:
            rows = []
            for b in brews:
                link = (f'<a href="index.html#{quote(b["recording"].removeprefix("recordings/"))}">график</a>'
                        if b.get("recording") else "")
                ref = ' <span class="muted">не эталон</span>' if b.get("reference") is False else ""
                changed = f'<div class="changed">Изменено: {e(b["changed"])}</div>' if b.get("changed") else ""
                rows.append(f"<tr><td class=\"d\">{ddmm(b['date'])}{ref}</td><td>{e(params(b, s.waters))}</td>"
                            f"<td>{e(result(b))}</td><td class=\"t\">{taste(b)}</td><td>{link}</td></tr>"
                            f"<tr class=\"note\"><td></td><td colspan=\"4\">{changed}{e(b.get('notes', ''))}</td></tr>")
            out.append("<h4>Варки</h4><table><tr><th>Дата</th><th>Настройки</th><th>Итог</th><th>Вкус</th><th></th></tr>"
                       + "".join(rows) + "</table>")
        hist = list(reversed(s.recipes.get((lot_id, m), [])))[1:]
        if hist:
            out.append(f"<details><summary>История рецепта ({len(hist)})</summary><ul>"
                       + "".join(f"<li><span class=\"d\">{ddmm(r['date'])}</span> {e(r['text'])}</li>" for r in hist)
                       + "</ul></details>")
        notes = s.notes.get((lot_id, m), [])
        if notes:
            dated = sorted([n for n in notes if n.get("date")], key=lambda n: n["date"], reverse=True)
            items = [n for n in notes if not n.get("date")] + dated
            out.append(f"<details open><summary>Выводы ({len(items)})</summary><ul>"
                       + "".join(f"<li>{('<span class=d>' + ddmm(n['date']) + '</span> ') if n.get('date') else ''}{e(n['text'])}</li>"
                                 for n in items) + "</ul></details>")
    out.append("</section>")
    return "\n".join(out)


def build(s: J.State) -> str:
    in_stock = [k for k, v in s.lots.items() if v.get("in_stock")]
    gone = [k for k, v in s.lots.items() if not v.get("in_stock")]
    grinders = "".join(f"<li><b>{GRINDER.get(g, g)}</b>: {v['grind']} "
                       f"<span class=\"muted\">({METHOD.get(v.get('method'), '')}, {ddmm(v.get('date'))}, "
                       f"{e(s.lots.get(v.get('lot'), {}).get('name', ''))})</span></li>"
                       for g, v in s.grinders.items())
    cards = []
    for k in in_stock:
        lot = s.lots[k]
        rows = []
        for m in s.methods_of(k):
            mark = (lot.get("methods") or {}).get(m, {}).get("mark", "")
            r = s.recipe(k, m)
            last = (s.brews_of(k, m) or [None])[-1]
            lastt = f"последняя {ddmm(last['date'])}" + (f", {last['taste']['score']}/10" if (last or {}).get("taste", {}).get("score") is not None else "") if last else "варок нет"
            rows.append(f"<tr><td>{METHOD[m]} <span class=\"mark\">{e(mark)}</span></td>"
                        f"<td>{e(r['text']) if r else ''}</td><td class=\"muted\">{lastt}</td></tr>")
        cards.append(f'<div class="card"><h3><a href="#{e(k)}">{e(lot["name"])}</a></h3><table>{"".join(rows)}</table></div>')
    waters = "".join(
        f"<tr><td>{e(w['name'])}{'' if w.get('in_stock') else ' <span class=muted>(нет)</span>'}</td>"
        f"<td class=num>{num(w.get('minerals_mg_l'))}</td><td class=num>{num(w.get('hardness'))}</td>"
        f"<td class=num>{num(w.get('alkalinity'))}</td><td>{e(w.get('notes', ''))}</td></tr>" for w in s.waters.values())
    body = (f"<h1>Кофе</h1><div class=\"muted\">журнал на {date.today():%d-%m-%Y} · {len(s.brews)} варок</div>"
            f"<h2>Сейчас</h2><h4>Кофемолки</h4><ul>{grinders}</ul>"
            f"<h4>В наличии: рецепт на следующий раз</h4>{''.join(cards)}"
            + "".join(lot_section(s, k) for k in in_stock)
            + (f"<details><summary>Закончилось ({len(gone)})</summary>{''.join(lot_section(s, k) for k in gone)}</details>" if gone else "")
            + f"<h2>Вода</h2><table><tr><th></th><th>Минералы</th><th>Жёсткость</th><th>Щёлочность</th><th></th></tr>{waters}</table>")
    return TEMPLATE.replace("__BODY__", body)


def report(path: Path, out: Path | None, open_browser: bool) -> Path:
    recs = J.load(path)
    errs = J.check(recs, path.resolve().parent.parent)
    for msg in errs:
        print("journal:", msg)
    s = J.state(recs)
    if out is None:
        out = Path(tempfile.gettempdir()) / "coffee-plots" / "report.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(s))
    rec_root = path.resolve().parent.parent / "recordings"
    if rec_root.is_dir():  # the viewer the brew links point to, next to the report
        recs_w = collect(rec_root)
        if recs_w:
            (out.parent / "index.html").write_text(build_html(recs_w, recs_w[0]["id"]))
    print(f"Report: {out}")
    if open_browser:
        webbrowser.open(out.resolve().as_uri())
    return out


TEMPLATE = r"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Кофе: журнал</title>
<style>
:root { color-scheme: light dark; --bg: #ffffff; --bg2: #f6f6f6; --fg: #191919; --muted: #666666; --line: #e6e6e6; --accent: #257de0; }
@media (prefers-color-scheme: dark) { :root { --bg: #191919; --bg2: #222222; --fg: #efefef; --muted: #9c9c9c; --line: #2c2c2c; --accent: #338ced; } }
body { margin: 0; background: var(--bg); color: var(--fg); font: 14px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
main { max-width: 1100px; margin: 0 auto; padding: 20px 20px 60px; }
h1 { font-size: 22px; margin: 0 0 2px; } h2 { font-size: 18px; margin: 34px 0 8px; border-bottom: 1px solid var(--line); padding-bottom: 4px; }
h3 { font-size: 15px; margin: 22px 0 6px; } h4 { font-size: 13px; color: var(--muted); font-weight: 500; margin: 14px 0 6px; }
a { color: var(--accent); text-decoration: none; } .muted { color: var(--muted); font-weight: normal; }
.mark { color: var(--accent); }
.card { background: var(--bg2); border: 1px solid var(--line); border-radius: 8px; padding: 4px 14px 10px; margin: 10px 0; }
.card h3 { margin: 10px 0 4px; } .card td { border: 0; padding: 3px 14px 3px 0; }
.recipe { background: var(--bg2); border-left: 3px solid var(--accent); padding: 8px 12px; border-radius: 4px; }
.recipe .since { font-size: 12px; color: var(--muted); } .args { margin-top: 6px; font-size: 12px; color: var(--muted); }
dl { display: grid; grid-template-columns: max-content 1fr; gap: 2px 14px; margin: 6px 0; } dt { color: var(--muted); } dd { margin: 0; }
.about { max-width: 800px; }
table { border-collapse: collapse; width: 100%; font-size: 13px; }
th, td { text-align: left; padding: 4px 12px 4px 0; border-bottom: 1px solid var(--line); vertical-align: top; }
th { color: var(--muted); font-weight: 500; } td.num { text-align: right; font-variant-numeric: tabular-nums; }
td.d, span.d { white-space: nowrap; font-variant-numeric: tabular-nums; color: var(--muted); } td.t { white-space: nowrap; }
tr.note td { color: var(--muted); font-size: 12px; border-bottom: 1px solid var(--line); padding-top: 0; }
tr:has(+ tr.note) td { border-bottom: 0; }
.changed { color: var(--fg); }
details summary { cursor: pointer; color: var(--muted); margin: 12px 0 4px; } ul { margin: 4px 0; padding-left: 20px; } li { margin: 3px 0; }
</style>
</head>
<body><main>
__BODY__
</main></body>
</html>
"""

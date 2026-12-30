"""Journal report: one self-contained HTML page for people, built from data/journal.jsonl.

Left: every lot (in stock, finished) with a search. Right: one view at a time, chosen by the URL hash:
`#now` (grinders and the next recipe of each lot in stock), `#lot/<id>` (one lot: short header, a tab
per method with the recipe for the next brew, the brews as a compact table whose rows open the
person's words, then the findings and the recipe history, folded), `#water`. A brew with a recording
links to the brew viewer (`coffee plot`), written next to the report. No dependencies, works offline.
"""
from __future__ import annotations

import html
import json
import re
import tempfile
import webbrowser
from dataclasses import asdict
from datetime import date
from pathlib import Path

from . import journal as J
from .plot import build_html, collect


def md(text: str) -> str:
    """A small Markdown subset to HTML: headings, lists (two levels), tables, paragraphs, **bold**, `code`, links."""
    def inline(t: str) -> str:
        t = html.escape(t, quote=False)
        t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
        t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
        return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{m[2]}">{m[1]}</a>' if m[2].startswith("http") else m[1], t)
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if m := re.match(r"(#{1,4}) (.*)", ln):
            n = len(m[1]) + 1
            out.append(f"<h{n}>{inline(m[2])}</h{n}>"); i += 1
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"\|[-| :]+\|$", lines[i]):
                    rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            head, *body = rows
            out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>" +
                       "".join("<tr>" + "".join(f'<td class="wrap">{inline(c)}</td>' for c in r) + "</tr>" for r in body) + "</table>")
        elif re.match(r"\s*(- |\d+\. )", ln):
            items = []
            while i < len(lines) and (re.match(r"\s*(- |\d+\. )", lines[i]) or (lines[i].startswith("  ") and items)):
                l = lines[i]
                if re.match(r"  +(- |\d+\. )", l):
                    items.append(("sub", re.sub(r"^\s*(- |\d+\. )", "", l)))
                elif re.match(r"(- |\d+\. )", l):
                    items.append(("top", re.sub(r"^(- |\d+\. )", "", l)))
                else:
                    items[-1] = (items[-1][0], items[-1][1] + " " + l.strip())
                i += 1
            h, open_sub = "<ul>", False
            for kind, t in items:
                if kind == "sub" and not open_sub: h += "<ul>"; open_sub = True
                if kind == "top" and open_sub: h += "</ul>"; open_sub = False
                h += f"<li>{inline(t)}</li>"
            out.append(h + ("</ul>" if open_sub else "") + "</ul>")
        elif ln.strip():
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||\s*- |\d+\. )", lines[i]):
                para.append(lines[i].strip()); i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>")
        else:
            i += 1
    return "\n".join(out)


def payload(s: J.State, root: Path | None = None) -> dict:
    d = asdict(s)
    d["recipes"] = {f"{l}|{m}": v for (l, m), v in s.recipes.items()}
    d["notes"] = {f"{l}|{m}": v for (l, m), v in s.notes.items()}
    d["today"] = date.today().isoformat()
    eq = (root / "docs" / "equipment.md") if root else None
    d["equipment"] = md(eq.read_text()) if eq and eq.exists() else ""
    return d


def stamp(path: Path) -> str:
    """Changes when the journal or the equipment page changes."""
    files = [path, path.resolve().parent.parent / "docs" / "equipment.md"]
    return "-".join(str(f.stat().st_mtime_ns) for f in files if f.exists())


def build(s: J.State, root: Path | None = None, st: str = "") -> str:
    data = json.dumps({**payload(s, root), "stamp": st}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", data)


def report(path: Path, out: Path | None, open_browser: bool) -> Path:
    recs = J.load(path)
    root = path.resolve().parent.parent
    for msg in J.check(recs, root):
        print("journal:", msg)
    if out is None:
        out = Path(tempfile.gettempdir()) / "coffee-plots" / "report.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(J.state(recs), root, stamp(path)))
    if (root / "recordings").is_dir():  # the viewer the brew links point to, next to the report
        recs_w = collect(root / "recordings")
        if recs_w:
            (out.parent / "plot.html").write_text(build_html(recs_w, recs_w[0]["id"], out.name + "#now"))
    print(f"Report: {out}")
    if open_browser:
        webbrowser.open(out.resolve().as_uri())
    return out


def serve(path: Path, port: int, open_browser: bool) -> None:
    """The report and the brew viewer over http://127.0.0.1:<port>, read from the journal on every request;
    the page polls data.json and redraws itself when the journal changes. Nothing is written to disk."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    root = path.resolve().parent.parent

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            route = self.path.split("?")[0].split("#")[0]
            try:
                if route in ("/", "/report.html"):
                    body, kind = build(J.state(J.load(path)), root, stamp(path)), "text/html"
                elif route == "/data.json":
                    body = json.dumps({**payload(J.state(J.load(path)), root), "stamp": stamp(path)}, ensure_ascii=False)
                    kind = "application/json"
                elif route == "/plot.html":
                    recs_w = collect(root / "recordings")
                    body, kind = build_html(recs_w, recs_w[0]["id"] if recs_w else "", "/#now", live=True), "text/html"
                elif route == "/plot.stamp":
                    files = (root / "recordings").rglob("*.jsonl")
                    body, kind = str(max((f.stat().st_mtime_ns for f in files), default=0)), "text/plain"
                else:
                    self.send_error(404)
                    return
            except ValueError as err:  # a broken journal line: say which, keep serving
                body, kind = f"<pre>journal: {html.escape(str(err))}</pre>", "text/html"
            data = body.encode()
            self.send_response(200)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Journal: {url} (Ctrl-C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


TEMPLATE = r"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Кофе</title>
<style>
:root { color-scheme: light dark; --bg: #fff; --bg2: #f5f5f4; --bg3: #ebebea; --fg: #1a1a1a; --muted: #6b6b6b;
  --line: #e5e5e3; --accent: #2f6fd0; --good: #2e8a4e; --bad: #c4452c; }
@media (prefers-color-scheme: dark) { :root { --bg: #18181a; --bg2: #212124; --bg3: #2b2b2f; --fg: #ececec; --muted: #9a9a9a;
  --line: #2e2e32; --accent: #5b93e6; --good: #4fb06e; --bad: #e0694f; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
a { color: var(--accent); text-decoration: none; }
.app { display: grid; grid-template-columns: 290px 1fr; min-height: 100vh; }
nav { background: var(--bg2); border-right: 1px solid var(--line); padding: 14px 10px; position: sticky; top: 0; height: 100vh; overflow-y: auto; }
nav input { width: 100%; font: inherit; padding: 6px 8px; border: 1px solid var(--line); border-radius: 6px; background: var(--bg); color: var(--fg); margin-bottom: 10px; }
nav .grp { font-size: 13px; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); margin: 14px 6px 4px; }
nav a { display: flex; justify-content: space-between; gap: 6px; padding: 5px 8px; border-radius: 6px; color: var(--fg); }
nav a:hover { background: var(--bg3); } nav a.on { background: var(--bg3); font-weight: 600; }
nav a .n { color: var(--muted); font-weight: normal; font-size: 14px; }
main { padding: 22px 30px 60px; max-width: 1300px; }
h1 { font-size: 26px; margin: 0; } h2 { font-size: 17px; margin: 26px 0 8px; }
.sub { color: var(--muted); margin: 2px 0 0; }
.muted { color: var(--muted); }
.tabs { display: flex; gap: 4px; border-bottom: 1px solid var(--line); margin: 18px 0 14px; }
.tabs button { font: inherit; background: none; border: 0; border-bottom: 2px solid transparent; padding: 7px 12px; color: var(--muted); cursor: pointer; }
.tabs button.on { color: var(--fg); border-bottom-color: var(--accent); font-weight: 600; }
.mark { color: var(--accent); margin-left: 3px; }
.card { background: var(--bg2); border: 1px solid var(--line); border-radius: 10px; padding: 12px 16px; }
.fields { display: flex; flex-wrap: wrap; gap: 8px 26px; }
.f .k { font-size: 13px; color: var(--muted); } .f .v { font-size: 17px; font-weight: 600; font-variant-numeric: tabular-nums; }
.rtext { margin-top: 10px; color: var(--muted); font-size: 15px; } .rtext summary { font-size: 14px; font-weight: 500; color: var(--muted); }
.since { font-size: 14px; color: var(--muted); margin-bottom: 8px; }
table { border-collapse: collapse; width: 100%; font-size: 15px; }
th { text-align: left; font-weight: 500; color: var(--muted); font-size: 14px; padding: 6px 10px 6px 0; border-bottom: 1px solid var(--line); white-space: nowrap; }
td { padding: 7px 10px 7px 0; border-bottom: 1px solid var(--line); vertical-align: top; font-variant-numeric: tabular-nums; white-space: nowrap; }
tr.b { cursor: pointer; } tr.b:hover td { background: var(--bg2); }
tr.open td { border-bottom: 0; background: var(--bg2); }
tr.more td { white-space: normal; background: var(--bg2); color: var(--fg); padding: 2px 12px 12px; font-size: 15px; }
tr.more .chg { color: var(--accent); margin-bottom: 4px; }
tr.gap td { color: var(--muted); font-size: 14px; text-align: center; background: var(--bg2); padding: 4px; }
td.wrap { white-space: normal; min-width: 160px; }
.score { display: inline-block; min-width: 34px; text-align: center; border-radius: 10px; padding: 1px 7px; font-weight: 600; background: var(--bg3); }
.s-hi { background: color-mix(in srgb, var(--good) 22%, transparent); } .s-lo { background: color-mix(in srgb, var(--bad) 20%, transparent); }
.tag { font-size: 13px; color: var(--muted); border: 1px solid var(--line); border-radius: 8px; padding: 0 6px; margin-left: 4px; }
details { margin-top: 16px; } summary { cursor: pointer; font-weight: 600; font-size: 17px; }
details ul { margin: 8px 0; padding-left: 20px; } details li { margin: 5px 0; max-width: 900px; }
.d { color: var(--muted); font-variant-numeric: tabular-nums; margin-right: 6px; }
.facts { display: flex; flex-wrap: wrap; gap: 4px 18px; margin-top: 10px; font-size: 15px; }
.facts span b { font-weight: 500; color: var(--muted); margin-right: 4px; }
.now td { white-space: normal; }
.grind { display: flex; flex-wrap: wrap; gap: 12px; margin: 6px 0 4px; } .grind .card { padding: 8px 14px; }
.doc { max-width: 900px; } .doc h2 { font-size: 22px; margin-top: 0; } .doc h3 { font-size: 18px; margin: 26px 0 8px; } .doc h4 { font-size: 16px; margin: 18px 0 6px; }
.doc li { margin: 4px 0; } .doc table { margin: 8px 0 14px; } .doc code { font-size: 14px; }
.stat { position: relative; margin: 16px 0 6px; }
.ctl { display: flex; gap: 16px; margin-bottom: 10px; color: var(--muted); font-size: 14px; }
.ctl select { font: inherit; color: var(--fg); background: var(--bg); border: 1px solid var(--line); border-radius: 6px; padding: 3px 6px; margin-left: 6px; }
.tiles { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 8px; }
.tile { background: var(--bg2); border: 1px solid var(--line); border-radius: 10px; padding: 8px 14px; min-width: 150px; }
.tile .k { font-size: 13px; color: var(--muted); } .tile .v { font-size: 22px; font-weight: 600; font-variant-numeric: tabular-nums; }
.chart { width: 100%; } .chart svg { display: block; }
.chart .bar { fill: var(--accent); } .chart .grid { stroke: var(--line); } .chart .base { stroke: var(--muted); stroke-width: 1; }
.chart .ax { fill: var(--muted); font-size: 12px; } .chart .cap { fill: var(--fg); font-size: 12px; font-weight: 600; }
.chart .hit { fill: transparent; cursor: default; outline: none; } .chart .hit:hover, .chart .hit:focus { fill: color-mix(in srgb, var(--fg) 5%, transparent); }
.tip { position: absolute; bottom: 200px; transform: translateX(-50%); background: var(--bg); border: 1px solid var(--line); border-radius: 8px; padding: 6px 10px; font-size: 14px; box-shadow: 0 2px 8px rgba(0,0,0,.12); pointer-events: none; white-space: nowrap; }
.tip .tv { font-weight: 600; }
.lang { display: flex; gap: 4px; margin-bottom: 10px; } .lang button { font: inherit; font-size: 13px; padding: 2px 10px; border: 1px solid var(--line); border-radius: 6px; background: var(--bg); color: var(--muted); cursor: pointer; }
.lang button.on { color: var(--fg); border-color: var(--accent); font-weight: 600; }
@media (max-width: 800px) { .app { grid-template-columns: 1fr; } nav { position: static; height: auto; } main { padding: 16px; } }
</style>
</head>
<body>
<div class="app"><nav id="nav"></nav><main id="main"></main></div>
<script>
let S = __DATA__;
// ?lang=en in the address wins (for links), then the last choice in this browser
let LANG = new URLSearchParams(location.search).get("lang") || (() => { try { return localStorage.getItem("lang") || "ru"; } catch (e) { return "ru"; } })();
const EN = {
  "Эспрессо": "Espresso", "Джезва": "Dzezva", "Мока": "Mokka", "другое": "other",
  "г": "g", "мл": "ml", "л": "L", "кг": "kg", "мес.": "mo", "порц.": "serv.",
  "К": "Ac", "Г": "Bi", "С": "Sw", "Т": "Bo", "сахар": "sugar", "сок": "juice", "молоко": "milk",
  "Доза": "Dose", "Помол": "Grind", "Вода": "Water", "Проливы": "Pours", "Стекло": "Drawdown",
  "Поток · пред+пауза · extr": "Flow · soak+pause · extr", "Г/с": "g/s", "Стоп → встал": "Stop → stopped", "сам": "self",
  "Выход": "Output", "Напиток": "Drink", "Объём": "Volume", "Старт": "Start", "Снял": "Off", "Плита": "Heat", "Пошёл": "Flow start",
  "Стоп насоса": "Pump stop", "Снять чашку": "Lift the cup", "Воронку снять": "Dripper off", "Снять": "Take off",
  "Поиск лота": "Search lots", "Дашборд": "Dashboard", "Техника": "Equipment", "В наличии": "In stock", "нет": "none", "Закончились": "Finished",
  "Рецепта нет": "No recipe", "после варки": "after the brew of", "стартовый": "starting", "Весь рецепт": "Full recipe",
  "Варок нет.": "No brews.", "перерыв": "gap", "не эталон": "not a reference", "запись": "recording",
  "Изменено": "Changed", "Добавки": "Add-ins", "открыть график →": "open the chart →",
  "Дата": "Date", "Вкус": "Taste", "Оценка": "Score",
  "Обжарщик": "Roaster", "Происхождение": "Origin", "Обработка": "Process", "Обжарка": "Roast", "Ноты": "Flavour notes",
  "Моя оценка лота.": "My verdict on the lot.", "Рецепт обжарщика.": "Roaster's recipe.", "Состав.": "Blend.", "м": "m",
  "Рецепт на следующий раз": "Recipe for the next brew", "Варки": "Brews", "· нажми на строку, чтобы прочитать": "· click a row to read it",
  "Выводы": "Findings", "История рецепта": "Recipe history", "закончился": "finished", "О лоте": "About the lot",
  "смолото": "ground", "с": "since", "Машина: t° · поток · пред+пауза · extr": "Machine: t° · flow · soak+pause · extr", "Чайник (V60)": "Kettle (V60)",
  "не варил": "not brewed", "журнал на": "journal as of", "кофе смолото": "coffee ground", "выпито": "drunk",
  "Период": "Period", "Шаг": "Step", "Как стоит техника": "Equipment settings now", "В наличии: рецепт на следующий раз": "In stock: recipe for the next brew",
  "Лот": "Lot", "Метод": "Method", "Рецепт": "Recipe", "Последняя": "Last",
  "2 недели": "2 weeks", "месяц": "month", "3 месяца": "3 months", "год": "year", "всё время": "all time",
  "по дням": "by day", "по неделям": "by week", "по месяцам": "by month",
  "Порций за период": "Servings in period", "Кофе за период": "Coffee in period", "Выпито за период": "Drunk in period",
  "В среднем в день": "Average per day", "Всего порций": "Servings in total", "Порции": "Servings", "кофе": "coffee", "неделя с": "week of",
  "Минералы": "Minerals", "Жёсткость": "Hardness", "Щёлочность": "Alkalinity",
  "мг/л; жёсткость и щёлочность как CaCO₃. Ориентир SCA: минералы ≈150, жёсткость ≈68, щёлочность ≈40": "mg/l; hardness and alkalinity as CaCO₃. SCA target: minerals ≈150, hardness ≈68, alkalinity ≈40",
  "Текст справочника на русском.": "The equipment notes are in Russian.",
};
const T = s => LANG === "en" ? (EN[s] ?? s) : s;
const plural = (n, one, few, many, en1, en2) => {
  if (LANG === "en") return n === 1 ? en1 : en2;
  const a = n % 10, b = n % 100; return a === 1 && b !== 11 ? one : a >= 2 && a <= 4 && (b < 12 || b > 14) ? few : many;
};
const METHOD = {v60: "V60", espresso: "Эспрессо", dzezva: "Джезва", mokka: "Мока"};
const M = m => T(METHOD[m] || "другое");
const ORDER = ["v60", "espresso", "dzezva", "mokka"];
const GRINDER = {comandante: "Comandante", "j-ultra": "J-Ultra"};
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const num = v => v == null ? "" : Array.isArray(v) ? v.map(num).join("–") : LANG === "ru" ? String(v).replace(".", ",") : String(v);
const dmy = d => d ? `${d.slice(8, 10)}.${d.slice(5, 7)}.${d.slice(2, 4)}` : "";
const mmss = s => Array.isArray(s) ? s.map(mmss).join("–") : s == null ? "?" : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
const water = id => (S.waters[id] || {}).name || id || "";
const brewsOf = (lot, m) => S.brews.filter(b => b.lot === lot && (!m || b.method === m));
const recipes = (lot, m) => S.recipes[lot + "|" + m] || [];
const methodsOf = lot => ORDER.filter(m => recipes(lot, m).length || brewsOf(lot, m).length);
const lastDate = lot => brewsOf(lot).map(b => b.date).sort().pop() || "";
const lastUse = lot => S.brews.reduce((m, b, i) => b.lot === lot ? i : m, -1);
const byUse = (a, b) => lastUse(b.id) - lastUse(a.id) || a.name.localeCompare(b.name);
const scoreTag = v => v == null ? "" : `<span class="score ${v >= 5 ? "s-hi" : v <= 2 ? "s-lo" : ""}">${v}</span>`;
const taste = t => !t ? "" : [["acidity", "К"], ["bitterness", "Г"], ["sweetness", "С"], ["body", "Т"]].filter(([k]) => k in t).map(([k, l]) => T(l) + t[k]).join(" ");
const pours = p => !p ? "" : p.map(([t, g]) => t == null ? g : `${mmss(t)}→${g}`).join(" ");
const k2 = m => !m ? "" : `${m.flow} · ${m.soak_s}+${m.pause_s} · ${m.extraction ?? "—"}`;
const sugarJuice = a => !a ? "" : ["sugar_g", "juice_g"].some(k => k in a) ? `${T("сахар")} ${num(a.sugar_g)}, ${T("сок")} ${num(a.juice_g)}` : "milk_g" in a ? `${T("молоко")} ${num(a.milk_g)}` : Object.keys(a).join(", ");

// columns per method: [title, value(brew)]
const COLS = {
  v60: [["Доза", b => num(b.dose_g)], ["Помол", b => b.grind], ["t°", b => b.temp_c], ["Вода", b => water(b.water)],
        ["Проливы", b => pours(b.pours)], ["Стекло", b => b.drawdown_s ? mmss(b.drawdown_s) : ""]],
  espresso: [["Доза", b => num(b.dose_g)], ["Помол", b => b.grind], ["t°", b => b.temp_c],
             ["Поток · пред+пауза · extr", b => k2(b.machine)], ["Г/с", b => num(b.main_flow_gs)],
             ["Стоп → встал", b => b.stop_at_g ? `${num(b.stop_at_g)} → ${num(b.pump_stop_g)}` : b.pump_stop_g ? `${T("сам")} ${num(b.pump_stop_g)}` : ""],
             ["Выход", b => num(b.yield_g)], ["Напиток", b => esc(b.drink || "")]],
  dzezva: [["Доза", b => num(b.dose_g)], ["Помол", b => b.grind], ["Объём", b => b.water_ml ? num(b.water_ml) + " " + T("мл") : ""],
           ["Старт", b => b.start_temp_c != null ? b.start_temp_c + "°" : ""], ["Снял", b => b.off_at_s ? mmss(b.off_at_s) : ""],
           ["Вода", b => water(b.water)]],
};
COLS.mokka = [["Доза", b => num(b.dose_g)], ["Помол", b => b.grind], ["Вода", b => b.water_ml ? num(b.water_ml) + " " + T("мл") : ""],
  ["Плита", b => esc(b.heat ?? "")], ["Пошёл", b => b.flow_start_s ? mmss(b.flow_start_s) : ""], ["Снял", b => b.off_at_s ? mmss(b.off_at_s) : ""],
  ["Выход", b => b.yield_ml ? num(b.yield_ml) + " " + T("мл") : ""], ["Вода", b => water(b.water)]];
COLS.other = [["Доза", b => num(b.dose_g)], ["Помол", b => b.grind], ["t°", b => b.temp_c], ["Вода", b => water(b.water)]];
// recipe fields shown big, from recipe.params
const RFIELDS = [["Доза", p => p.dose_g != null && num(p.dose_g) + " " + T("г")], ["Помол", p => p.grind != null && `${GRINDER[p.grinder] || ""} ${p.grind}`],
  ["t°", p => p.temp_c != null && num(p.temp_c) + " °C"], ["Объём", p => p.water_g ? num(p.water_g) + " " + T("г") : p.water_ml ? num(p.water_ml) + " " + T("мл") : false],
  ["Вода", p => p.water && water(p.water)], ["Старт", p => p.start_temp_c != null && num(p.start_temp_c) + " °C"],
  ["Поток · пред+пауза · extr", p => p.machine && k2(p.machine)], ["Стоп насоса", p => p.stop_at_g && num(p.stop_at_g) + " " + T("г")],
  ["Снять чашку", p => p.cup_off_g && num(p.cup_off_g) + " " + T("г")], ["Выход", p => p.yield_g && num(p.yield_g) + " " + T("г")],
  ["Проливы", p => p.pours && pours(p.pours)], ["Воронку снять", p => p.dripper_off_s && mmss(p.dripper_off_s)],
  ["Снять", p => p.off_at_s && (Array.isArray(p.off_at_s) ? p.off_at_s.map(mmss).join("–") : mmss(p.off_at_s))]];

function nav(active, filter = "") {
  const f = filter.toLowerCase();
  const lots = Object.values(S.lots).filter(l => !f || l.name.toLowerCase().includes(f))
    .sort(byUse);
  const link = l => `<a href="#lot/${l.id}" class="${active === l.id ? "on" : ""}">${esc(l.name)}<span class="n">${brewsOf(l.id).length}</span></a>`;
  const ins = lots.filter(l => l.in_stock), outs = lots.filter(l => !l.in_stock);
  document.getElementById("nav").innerHTML =
    `<div class="lang">${["ru", "en"].map(x => `<button data-l="${x}" class="${x === LANG ? "on" : ""}">${x.toUpperCase()}</button>`).join("")}</div>` +
    `<input id="q" placeholder="${T("Поиск лота")}" value="${esc(filter)}">` +
    `<a href="#now" class="${active === "now" ? "on" : ""}">${T("Дашборд")}</a><a href="#water" class="${active === "water" ? "on" : ""}">${T("Вода")}</a>` +
    (S.equipment ? `<a href="#tools" class="${active === "tools" ? "on" : ""}">${T("Техника")}</a>` : "") +
    `<div class="grp">${T("В наличии")}</div>${ins.map(link).join("") || `<div class="muted" style="padding:4px 8px">${T("нет")}</div>`}` +
    (outs.length ? `<div class="grp">${T("Закончились")}</div>${outs.map(link).join("")}` : "");
  document.querySelectorAll(".lang button").forEach(b => b.onclick = () => {
    LANG = b.dataset.l; try { localStorage.setItem("lang", LANG); } catch (e) {}
    document.documentElement.lang = LANG; route(false);
  });
  const q = document.getElementById("q");
  q.oninput = () => { nav(active, q.value); const n = document.getElementById("q"); n.focus(); n.setSelectionRange(q.value.length, q.value.length); };
}

function recipeCard(r) {
  if (!r) return `<div class="card muted">${T("Рецепта нет")}</div>`;
  const p = r.params || {};
  const fields = RFIELDS.map(([k, fn]) => [k, fn(p)]).filter(([, v]) => v);
  const since = r.after ? `${T("после варки")} ${dmy(r.date)}` : `${T("стартовый")}, ${dmy(r.date)}`;
  return `<div class="card"><div class="since">${since}</div>` +
    (fields.length ? `<div class="fields">${fields.map(([k, v]) => `<div class="f"><div class="k">${T(k)}</div><div class="v">${esc(v)}</div></div>`).join("")}</div>
     <details class="rtext"><summary>${T("Весь рецепт")}</summary>${esc(r.text)}${r.args ? `<div><code>${esc(r.args)}</code></div>` : ""}</details>`
     : `<div>${esc(r.text)}</div>`) + `</div>`;
}

function brewTable(lot, m) {
  const bs = brewsOf(lot, m).slice().reverse();
  const cols = COLS[m].filter(([, fn]) => bs.some(b => { const v = fn(b); return v !== "" && v != null; }));
  if (!bs.length) return `<p class="muted">${T("Варок нет.")}</p>`;
  let rows = "", prev = null;
  bs.forEach((b, i) => {
    if (prev) {
      const days = (new Date(prev.date) - new Date(b.date)) / 864e5;
      if (days > 60) rows += `<tr class="gap"><td colspan="${cols.length + 4}">${T("перерыв")} ${Math.round(days / 30)} ${T("мес.")}</td></tr>`;
    }
    prev = b;
    const t = b.taste || {};
    const tags = (b.reference === false ? `<span class="tag">${T("не эталон")}</span>` : "") + (b.recording ? ` <span class="tag">${T("запись")}</span>` : "");
    rows += `<tr class="b" data-i="${i}"><td>${dmy(b.date)}</td>${cols.map(([, fn]) => `<td>${fn(b) ?? ""}</td>`).join("")}` +
      `<td>${taste(t)}</td><td>${scoreTag(t.score)}</td><td>${tags}</td></tr>` +
      `<tr class="more" data-i="${i}" hidden><td colspan="${cols.length + 4}">` +
      (b.changed ? `<div class="chg">${T("Изменено")}: ${esc(b.changed)}</div>` : "") + esc(b.notes || "") +
      (b.add_ins ? `<div class="muted">${T("Добавки")}: ${esc(sugarJuice(b.add_ins))}</div>` : "") +
      (b.recording ? ` <div><a href="plot.html#${encodeURIComponent(b.recording.replace(/^recordings\//, ""))}">${T("открыть график →")}</a></div>` : "") +
      `</td></tr>`;
  });
  return `<table><tr><th>${T("Дата")}</th>${cols.map(([h]) => `<th>${T(h)}</th>`).join("")}<th>${T("Вкус")}</th><th>${T("Оценка")}</th><th></th></tr>${rows}</table>`;
}

function lotView(id, tab) {
  const l = S.lots[id];
  if (!l) return now();
  nav(id);
  const ms = methodsOf(id);
  const m = ms.includes(tab) ? tab : ms[0];
  const n = brewsOf(id).length;
  const first = brewsOf(id).map(b => b.date).sort()[0];
  const facts = [["Обжарщик", l.roaster], ["Происхождение", l.origin], ["Обработка", l.process], ["Обжарка", l.roast], ["Ноты", l.descriptors]]
    .filter(([, v]) => v).map(([k, v]) => `<span><b>${T(k)}</b>${esc(v)}</span>`).join("");
  const about = [l.verdict && `<p><b>${T("Моя оценка лота.")}</b> ${esc(l.verdict)}</p>`, l.about && `<p>${esc(l.about)}</p>`,
    l.roaster_recipe && `<p><b>${T("Рецепт обжарщика.")}</b> ${esc(l.roaster_recipe)}</p>`,
    l.components && `<p><b>${T("Состав.")}</b> ${l.components.map(c => esc(`${c.name} (${c.process}, ${c.altitude_m} ${T("м")}, SCA ${c.sca})`)).join("; ")}</p>`,
    l.sources && `<p>${l.sources.map(u => `<a href="${esc(u)}">${esc(u)}</a>`).join(" · ")}</p>`].filter(Boolean).join("");
  const tabs = ms.map(x => { const mk = ((l.methods || {})[x] || {}).mark || "";
    return `<button class="${x === m ? "on" : ""}" data-m="${x}">${M(x)}<span class="mark">${esc(mk)}</span> <span class="muted">${brewsOf(id, x).length}</span></button>`; }).join("");
  let body = "";
  if (m) {
    const mt = ((l.methods || {})[m] || {}).text;
    const hist = recipes(id, m).slice(0, -1).reverse();
    const notes = (S.notes[id + "|" + m] || []).slice().sort((a, b) => (b.date || "9").localeCompare(a.date || "9"));
    body = (mt ? `<p class="muted" style="margin-top:0">${esc(mt)}</p>` : "") +
      `<h2>${T("Рецепт на следующий раз")}</h2>${recipeCard(recipes(id, m).slice(-1)[0])}` +
      `<h2>${T("Варки")} <span class="muted">${T("· нажми на строку, чтобы прочитать")}</span></h2>${brewTable(id, m)}` +
      (notes.length ? `<details><summary>${T("Выводы")} (${notes.length})</summary><ul>${notes.map(x => `<li>${x.date ? `<span class="d">${dmy(x.date)}</span>` : ""}${esc(x.text)}</li>`).join("")}</ul></details>` : "") +
      (hist.length ? `<details><summary>${T("История рецепта")} (${hist.length})</summary><ul>${hist.map(x => `<li><span class="d">${dmy(x.date)}</span>${esc(x.text)}</li>`).join("")}</ul></details>` : "");
  }
  document.getElementById("main").innerHTML =
    `<h1>${esc(l.name)}${l.in_stock ? "" : ` <span class="tag">${T("закончился")}</span>`}</h1>` +
    `<div class="sub">${n} ${plural(n, "варка", "варки", "варок", "brew", "brews")}${first ? `, ${dmy(first)} – ${dmy(lastDate(id))}` : ""}</div><div class="facts">${facts}</div>` +
    (about ? `<details><summary>${T("О лоте")}</summary>${about}</details>` : "") +
    `<div class="tabs">${tabs}</div>${body}`;
  document.querySelectorAll(".tabs button").forEach(b => b.onclick = () => { location.hash = `lot/${id}/${b.dataset.m}`; });
  document.querySelectorAll("tr.b").forEach(tr => tr.onclick = () => {
    const more = document.querySelector(`tr.more[data-i="${tr.dataset.i}"]`);
    more.hidden = !more.hidden; tr.classList.toggle("open", !more.hidden);
  });
}

function now() {
  nav("now");
  const card = (title, value, v) => `<div class="card"><div class="k muted" style="font-size:13px">${title}</div><div style="font-size:22px;font-weight:600">${esc(value)}</div>` +
    `<div class="muted" style="font-size:14px">${v.method ? M(v.method) : ""}, ${esc((S.lots[v.lot] || {}).name || "")}, ${dmy(v.date)}</div></div>`;
  // the latest brew that matches: by date, on the same date the later line
  const latest = ok => S.brews.reduce((a, b) => ok(b) && (!a || b.date >= a.date) ? b : a, null);
  const mach = latest(b => b.machine), kettle = latest(b => b.method === "v60" && b.temp_c != null);
  const ground = g => S.brews.filter(b => b.grinder === g).reduce((a, b) => a + dose(b), 0);
  const since = S.brews.length ? dmy(S.brews[0].date) : "";
  const gr = Object.entries(S.grinders).map(([g, v]) => card(GRINDER[g] || g, v.grind, v).replace(/<\/div>$/,
    `<div class="muted" style="font-size:14px;margin-top:4px">${T("смолото")} ${grams(ground(g))} ${T("с")} ${since}</div></div>`)).join("") +
    (mach ? card(T("Машина: t° · поток · пред+пауза · extr"), `${mach.temp_c ?? "?"}° · ${k2(mach.machine)}`, mach) : "") +
    (kettle ? card(T("Чайник (V60)"), `${kettle.temp_c} °C`, kettle) : "");
  const rows = Object.values(S.lots).filter(l => l.in_stock).sort(byUse).flatMap(l =>
    methodsOf(l.id).map((m, i) => {
      const r = recipes(l.id, m).slice(-1)[0], p = (r || {}).params || {};
      const short = RFIELDS.map(([k, fn]) => fn(p)).filter(Boolean).slice(0, 5).join(" · ") || (r ? esc(r.text).slice(0, 90) + "…" : "");
      const last = brewsOf(l.id, m).slice(-1)[0];
      const mk = ((l.methods || {})[m] || {}).mark || "";
      return `<tr><td>${i ? "" : `<a href="#lot/${l.id}">${esc(l.name)}</a>`}</td><td><a href="#lot/${l.id}/${m}">${M(m)}</a><span class="mark">${esc(mk)}</span></td>` +
        `<td>${esc(short)}</td><td>${last ? dmy(last.date) : `<span class="muted">${T("не варил")}</span>`}</td><td>${last ? scoreTag((last.taste || {}).score) : ""}</td></tr>`;
    })).join("");
  const total = S.brews.reduce((a, b) => a + dose(b), 0);
  document.getElementById("main").innerHTML =
    `<h1>${T("Дашборд")}</h1><div class="sub">${T("журнал на")} ${dmy(S.today)} · ${S.brews.length} ${plural(S.brews.length, "варка", "варки", "варок", "brew", "brews")} · ` +
    `${Object.keys(S.lots).length} ${plural(Object.keys(S.lots).length, "лот", "лота", "лотов", "lot", "lots")} · ${grams(total)} ${T("кофе смолото")} · ${litres(S.brews.reduce((a, b) => a + liquid(b), 0))} ${T("выпито")}</div>` +
    `<div class="stat">` +
    `<div class="ctl"><label>${T("Период")} <select id="per">${PERIODS.map(([v, t]) => `<option value="${v}"${v === CH.per ? " selected" : ""}>${T(t)}</option>`).join("")}</select></label>` +
    `<label>${T("Шаг")} <select id="step">${STEPS.map(([v, t]) => `<option value="${v}"${v === CH.step ? " selected" : ""}>${T(t)}</option>`).join("")}</select></label></div>` +
    `<div id="tiles" class="tiles"></div><div id="chart" class="chart"></div><div id="tip" class="tip" hidden></div></div>` +
    `<h2>${T("Как стоит техника")}</h2><div class="grind">${gr}</div>` +
    `<h2>${T("В наличии: рецепт на следующий раз")}</h2><table class="now"><tr><th>${T("Лот")}</th><th>${T("Метод")}</th><th>${T("Рецепт")}</th><th>${T("Последняя")}</th><th>${T("Оценка")}</th></tr>${rows}</table>`;
  document.getElementById("per").onchange = e => { CH.per = e.target.value; chart(); };
  document.getElementById("step").onchange = e => { CH.step = e.target.value; chart(); };
  chart();
}

// ---- servings per day / week / month ----
const PERIODS = [["14", "2 недели"], ["30", "месяц"], ["90", "3 месяца"], ["365", "год"], ["all", "всё время"]];
const STEPS = [["day", "по дням"], ["week", "по неделям"], ["month", "по месяцам"]];
const CH = {per: "30", step: "day"};
const dose = b => { const d = b.dose_g; return Array.isArray(d) ? (d[0] + d[d.length - 1]) / 2 : (+d || 0); };
// what ended up in the cup, ml (1 g = 1 ml): espresso output, V60 cup (or water minus ≈2.5 g per g of coffee left in the grounds), dzezva water, mokka output
const liquid = b => {
  const last = b.curve && b.curve.length ? b.curve[b.curve.length - 1][1] : null;
  if (b.method === "espresso") return b.yield_g ?? b.pump_stop_g ?? last ?? 0;
  if (b.method === "v60") return b.cup_g ?? (b.water_g ? Math.max(0, b.water_g - 2.5 * dose(b)) : 0);
  return b.yield_ml ?? b.water_ml ?? b.water_g ?? 0;
};
const litres = ml => ml >= 1000 ? `${num((ml / 1000).toFixed(1))} ${T("л")}` : `${Math.round(ml)} ${T("мл")}`;
const grams = g => g >= 1000 ? `${num((g / 1000).toFixed(2))} ${T("кг")}` : `${Math.round(g)} ${T("г")}`;
const iso = d => d.toISOString().slice(0, 10);
const day0 = s => new Date(s + "T00:00:00Z");
const MON = {ru: ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"],
  en: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]};
function binKey(d, step) {  // d: Date (UTC midnight)
  if (step === "month") return iso(d).slice(0, 7);
  if (step === "week") { const x = new Date(d); x.setUTCDate(x.getUTCDate() - (x.getUTCDay() + 6) % 7); return iso(x); }
  return iso(d);
}
function binLabel(k, step) {
  if (step === "month") return `${MON[LANG][+k.slice(5, 7) - 1]} ${k.slice(2, 4)}`;
  return `${k.slice(8, 10)}.${k.slice(5, 7)}`;
}
function chart() {
  const end = day0(S.today);
  const first = S.brews.length ? day0(S.brews.map(b => b.date).sort()[0]) : end;
  const start = CH.per === "all" ? first : new Date(end - (CH.per - 1) * 864e5);
  const inPer = S.brews.filter(b => day0(b.date) >= start && day0(b.date) <= end);
  // every bin in the period, empty ones too
  const bins = new Map();
  for (let d = new Date(start); d <= end; d.setUTCDate(d.getUTCDate() + 1)) {
    const k = binKey(d, CH.step);
    if (!bins.has(k)) bins.set(k, []);
  }
  inPer.forEach(b => bins.get(binKey(day0(b.date), CH.step))?.push(b));
  const days = Math.round((end - start) / 864e5) + 1;
  const g = inPer.reduce((a, b) => a + dose(b), 0);
  document.getElementById("tiles").innerHTML = [
    ["Порций за период", inPer.length], ["Кофе за период", grams(g)], ["Выпито за период", litres(inPer.reduce((a, b) => a + liquid(b), 0))],
    ["В среднем в день", num((inPer.length / days).toFixed(1)) + " " + T("порц.")],
    ["Всего порций", S.brews.length]].map(([k, v]) => `<div class="tile"><div class="k">${T(k)}</div><div class="v">${v}</div></div>`).join("");
  const keys = [...bins.keys()], vals = keys.map(k => bins.get(k).length);
  const W = Math.max(document.getElementById("chart").clientWidth, 400), H = 190, L = 28, B = 24, TOP = 18;
  const max = Math.max(2, ...vals), band = (W - L) / keys.length, bw = Math.min(24, band * 0.7);
  const y = v => TOP + (H - TOP - B) * (1 - v / max);
  const ticks = [...new Set([0, Math.round(max / 2), max])];
  const every = Math.ceil(keys.length / Math.floor((W - L) / 46));
  let svg = `<svg width="${W}" height="${H}" role="img" aria-label="${T("Порции")} ${T(STEPS.find(x => x[0] === CH.step)[1])}">`;
  ticks.forEach(t => svg += `<line x1="${L}" x2="${W}" y1="${y(t)}" y2="${y(t)}" class="grid"/><text x="${L - 6}" y="${y(t) + 4}" class="ax" text-anchor="end">${t}</text>`);
  keys.forEach((k, i) => {
    const v = vals[i], x = L + band * i + (band - bw) / 2, top = y(v), h = H - B - top;
    if (v) svg += `<path d="M${x},${H - B} V${top + 4} q0,-4 4,-4 h${bw - 8} q4,0 4,4 V${H - B} Z" class="bar"/>`;
    if (v && keys.length <= 31) svg += `<text x="${x + bw / 2}" y="${top - 5}" class="cap" text-anchor="middle">${v}</text>`;
    if (i % every === 0) svg += `<text x="${x + bw / 2}" y="${H - 6}" class="ax" text-anchor="middle">${binLabel(k, CH.step)}</text>`;
    svg += `<rect x="${L + band * i}" y="${TOP}" width="${band}" height="${H - TOP - B}" class="hit" data-i="${i}" tabindex="0"/>`;
  });
  svg += `<line x1="${L}" x2="${W}" y1="${H - B}" y2="${H - B}" class="base"/></svg>`;
  const el = document.getElementById("chart");
  el.innerHTML = svg;
  const tip = document.getElementById("tip");
  const show = (r, i) => {
    const bs = bins.get(keys[i]);
    const by = ORDER.concat("other").map(m => [m, bs.filter(b => b.method === m).length]).filter(([, n]) => n);
    tip.replaceChildren();
    const head = document.createElement("div"); head.className = "tv";
    head.textContent = `${bs.length} ${plural(bs.length, "порция", "порции", "порций", "serving", "servings")} · ${grams(bs.reduce((a, b) => a + dose(b), 0))} ${T("кофе")} · ${litres(bs.reduce((a, b) => a + liquid(b), 0))}`;
    const sub = document.createElement("div"); sub.className = "muted";
    sub.textContent = (CH.step === "day" ? dmy(keys[i]) : CH.step === "week" ? T("неделя с") + " " + dmy(keys[i]) : binLabel(keys[i], "month")) +
      (by.length ? " · " + by.map(([m, n]) => `${M(m)} ${n}`).join(", ") : "");
    tip.append(head, sub); tip.hidden = false;
    const box = el.getBoundingClientRect(), rr = r.getBoundingClientRect();
    tip.style.left = Math.min(rr.left - box.left + rr.width / 2, box.width - 200) + "px";
  };
  el.querySelectorAll(".hit").forEach(r => {
    r.onpointerenter = r.onfocus = () => show(r, +r.dataset.i);
    r.onpointerleave = r.onblur = () => { tip.hidden = true; };
  });
}

function waterView() {
  nav("water");
  const rows = Object.values(S.waters).map(w => `<tr><td>${esc(w.name)}${w.in_stock ? "" : ` <span class="tag">${T("нет")}</span>`}</td>` +
    `<td>${num(w.minerals_mg_l)}</td><td>${num(w.hardness)}</td><td>${num(w.alkalinity)}</td><td class="wrap">${esc(w.notes)}</td></tr>`).join("");
  document.getElementById("main").innerHTML = `<h1>${T("Вода")}</h1><div class="sub">${T("мг/л; жёсткость и щёлочность как CaCO₃. Ориентир SCA: минералы ≈150, жёсткость ≈68, щёлочность ≈40")}</div>` +
    `<table style="margin-top:14px"><tr><th>${T("Вода")}</th><th>${T("Минералы")}</th><th>${T("Жёсткость")}</th><th>${T("Щёлочность")}</th><th></th></tr>${rows}</table>`;
}

function toolsView() {
  nav("tools");
  document.getElementById("main").innerHTML = (LANG === "en" ? `<p class="muted">${T("Текст справочника на русском.")}</p>` : "") + `<div class="doc">${S.equipment}</div>`;
}

function route(top = true) {
  const [view, id, tab] = decodeURIComponent(location.hash.slice(1)).split("/");
  if (view === "lot") lotView(id, tab); else if (view === "water") waterView(); else if (view === "tools") toolsView(); else now();
  if (top) window.scrollTo(0, 0);
}
window.onhashchange = () => route();
document.documentElement.lang = LANG;
route();
// served by `coffee serve`: follow the journal, redraw in place when it changes
if (location.protocol.startsWith("http")) setInterval(async () => {
  try {
    const d = await (await fetch("data.json?" + Date.now())).json();
    if (d.stamp !== S.stamp && !document.querySelector("nav input:focus")) { S = d; route(false); }
  } catch (e) {}
}, 2000);
</script>
</body>
</html>
"""

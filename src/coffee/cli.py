"""One entry point for the brewing devices: use each alone, or record them together.

  coffee scan                      which known devices are nearby
  coffee record v60 --scale        record a brew (JSONL); add devices as needed:
  coffee record espresso --scale --machine
  coffee plot [file]               brew viewer: every recording, in the browser
  coffee report                    the journal for people: stock, next recipes, brews, findings
  coffee serve                     the same page live on http://127.0.0.1:8765, follows the journal
  coffee journal check             check data/journal.jsonl for broken records and references
  coffee scale <action>            the scale alone: watch, info, tare, timer, mode, ...
  coffee machine <action>          the espresso machine alone: status, set, start, stop

`coffee <command> --help` lists the options of each.
"""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from bleak import BleakScanner

from .devices import DEVICES
from . import bluetooth, journal
from .plot import plot
from .report import report, serve
from .record import record

RAW = argparse.RawDescriptionHelpFormatter


async def scan(timeout: float, all_devices: bool) -> None:
    print(f"Scanning {timeout:.0f}s...")
    found = await BleakScanner.discover(timeout=timeout, return_adv=True)
    shown = 0
    for dev, adv in sorted(found.values(), key=lambda x: x[1].rssi, reverse=True):
        known = next((d for d in DEVICES if d.matches(dev, adv)), None)
        if not (known or all_devices):
            continue
        shown += 1
        print(f"{known.kind if known else '-':<8} {adv.rssi:>4} dBm  {dev.address}  {adv.local_name or dev.name or '-'!r}"
              + (f"  {known.title}" if known else ""))
    if not shown:
        print("No known device found. Is it on, and not connected to its phone app?")
        print("Use --all to list every BLE device.")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="coffee", description=__doc__, formatter_class=RAW, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="command")

    s = sub.add_parser("scan", help="find the known devices nearby")
    s.add_argument("-t", "--timeout", type=float, default=10.0)
    s.add_argument("--all", action="store_true", help="show every BLE device")

    r = sub.add_parser("record", help="record a brew from one or several devices into one file",
                       allow_abbrev=False, formatter_class=RAW,
                       description="Record a brew into one JSONL file, all devices on one clock.\n"
                                   "Pick the devices with flags; without any, the scale. The options of a device\n"
                                   "start with its name and need its flag.")
    r.add_argument("label", nargs="?", default="session", help="e.g. v60, espresso, dzhezva")
    r.add_argument("-o", "--out", default="recordings", help="output directory")
    r.add_argument("--no-plot", action="store_true", help="do not open the brew viewer after the stop")
    r.add_argument("--yes", action="store_true", help="owner's yes for options that change a device")
    for d in DEVICES:
        g = r.add_argument_group(d.kind, d.title)
        g.add_argument(f"--{d.kind}", action="store_true", help=f"record the {d.kind}")
        d.add_record_args(g)

    p = sub.add_parser("plot", help="brew viewer: weight, flow, labelled events of every recording (HTML)")
    p.add_argument("file", nargs="?", help="recording .jsonl (default: the newest in recordings/)")
    p.add_argument("-o", "--out", help="output .html (default: a temp folder)")
    p.add_argument("--no-open", action="store_true", help="do not open the browser")

    j = sub.add_parser("report", help="the journal as one HTML page: stock, next recipes, brews, findings")
    j.add_argument("--journal", default=str(journal.DEFAULT), help="journal file (default: %(default)s)")
    j.add_argument("-o", "--out", help="output .html (default: a temp folder, next to the viewer)")
    j.add_argument("--no-open", action="store_true", help="do not open the browser")

    v = sub.add_parser("serve", help="the journal page live in the browser: rebuilt on every request, redraws when the journal changes")
    v.add_argument("--journal", default=str(journal.DEFAULT), help="journal file (default: %(default)s)")
    v.add_argument("--port", type=int, default=8765)
    v.add_argument("--no-open", action="store_true", help="do not open the browser")

    c = sub.add_parser("journal", help="the brew journal (data/journal.jsonl)")
    c.add_argument("action", choices=["check"])
    c.add_argument("--journal", default=str(journal.DEFAULT))

    for d in DEVICES:
        d.add_commands(sub.add_parser(d.kind, help=d.title, description=d.help,
                                      formatter_class=RAW, allow_abbrev=False))
    return ap


def selected(a: argparse.Namespace) -> list[tuple]:
    """[(device, follow options)] for `coffee record`; ValueError on bad combinations."""
    chosen = [d for d in DEVICES if getattr(a, d.kind)] or [DEVICES[0]]
    for d in DEVICES:
        given = [n for n, v in vars(a).items() if n.startswith(d.kind + "_") and v is not None]
        if given and d not in chosen:
            raise ValueError(f"--{given[0].replace('_', '-')} needs --{d.kind}")
    return [(d, d.record_opts(a)) for d in chosen]


def lot_folder_error(out: Path) -> str | None:
    """`recordings/<lot>/<method>` must name a lot of the journal by its `name` (a wrong folder
    on 29-12 put a brew beside the lot's archive). None when fine or when there is no journal."""
    parts = out.parts
    if "recordings" not in parts or not journal.DEFAULT.exists():
        return None
    i = parts.index("recordings")
    if len(parts) < i + 3:
        return None
    names = sorted(r["name"] for r in journal.load(journal.DEFAULT) if r.get("type") == "lot" and r.get("name"))
    if parts[i + 1] in names:
        return None
    return f"-o: lot folder {parts[i + 1]!r} is not a lot name in the journal; lots: " + ", ".join(names)


def main(argv: list[str] | None = None) -> None:
    ap = build_parser()
    a = ap.parse_args(argv)
    try:
        if a.cmd == "scan":
            asyncio.run(scan(a.timeout, a.all))
        elif a.cmd == "plot":
            plot(Path(a.file) if a.file else None, Path(a.out) if a.out else None, not a.no_open)
        elif a.cmd == "report":
            report(Path(a.journal), Path(a.out) if a.out else None, not a.no_open)
        elif a.cmd == "serve":
            serve(Path(a.journal).resolve(), a.port, not a.no_open)
        elif a.cmd == "journal":
            path = Path(a.journal)
            errs = journal.check(journal.load(path), path.resolve().parent.parent)
            print("\n".join(errs) if errs else f"{path}: ok")
            if errs:
                raise SystemExit(1)
        elif a.cmd == "record":
            try:
                devices = selected(a)
            except ValueError as e:
                ap.error(str(e))
            bad = lot_folder_error(Path(a.out))
            if bad:
                ap.error(bad)
            if not bluetooth.ensure_on():
                raise SystemExit("Bluetooth is off: nothing recorded")
            asyncio.run(record(a.label, Path(a.out), devices, show_plot=not a.no_plot))
        else:
            next(d for d in DEVICES if d.kind == a.cmd).run(a, ap.error)
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()

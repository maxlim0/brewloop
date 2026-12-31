# brewloop

Hub for coffee devices over BLE (bleak): one command, `coffee`, with a BOOKOO Themis Ultra scale and an iKape K2 Pro espresso machine; recording, labeling and viewing brews. uv project, `src/` layout, Python 3.12.

## Run
- macOS: `uv run coffee <command>`: `scan`, `record <label> [--scale] [--machine]`, `plot`, `serve`, `report`, `journal check`, `scale <action>`, `machine <action>`. See README.md.
- `coffee serve`: the journal page on http://127.0.0.1:8765 (only reads files, runs next to `coffee record`). Keep it running in the background during a coffee session; it loads its code once, so restart it after changing `report.py`.
- Checks without hardware: `uv run python -m unittest discover tests`.
- Docker works only on Linux (BlueZ over D-Bus).
- Each device accepts one BLE connection: its phone app must be disconnected.

## Where things are
- `src/coffee/`: the hub. `cli.py`: entry point. `record.py`: one recording file, one clock, any devices. `plot.py`: viewer. `device.py`: what a device must provide. The hub knows no device by name: they are listed in `devices/__init__.py`.
- `src/coffee/devices/bookoo/` (kind `scale`) and `devices/k2/` (kind `machine`): `protocol.py` packets, `cli.py` own commands, `follow.py` its part in a recording (JSONL line format in the docstring). The scale is the main device; the machine is optional next to it.
- Recording options of a device are named `--<kind>-<option>`, default None; the JSONL line types stay as they are, old recordings must keep opening.
- `docs/protocol-notes.md`: what was verified on hardware (V3.1.0 and V4.0.5), including undocumented packets.
- `data/journal.jsonl` + `src/coffee/journal.py` + `src/coffee/report.py`: the brew journal (lots, water, brews, recipe for the next brew, findings), format in `docs/journal.md`. `coffee journal check` after every edit; `coffee serve` shows it live for people at http://127.0.0.1:8765 (`coffee report` writes the same page to a file).
- `docs/labeling.md`: labeling standard for recordings (fields, event vocabulary, minimum set).
- `docs/equipment.md`: the owner's grinders, drippers, cups, kettle, scales and the K2 Pro: numbers and how settings work (for recipes).
- `docs/voice.md` + `experiments/predictor/`: V60 voice guide experiment (next step predicted from labeled brews; after labeling a V60 run `predict.py flow`).
- `docs/related-projects.md`: other open-source BOOKOO projects (brewd phase detection, Beanconqueror, pourover-wizard, libraries).
- `docs/ikape-k2/`: what was verified on the machine, plus the SproControl protocol reference the client was written from (MIT, unchanged copies, `sprocontrol-*`).
- `docs/firmware.md`: OTA server and firmware backup. `docs/firmware-re.md`: static analysis of the firmware, command table, risks.
- `tools/`: firmware fetch and DFU extraction; `tools/fw-re/`: reverse-engineering helpers.
- Official protocol: https://github.com/BooKooCode/OpenSource/blob/main/bookoo_ultra_scale/protocols.md
- `recordings/<lot>/<method>/` is the raw brew archive (lot = the lot's `name` in the journal; methods `espresso`, `v60`, `dzezva`, `mokka`). Record with `-o "recordings/<lot>/<method>"`. Tracked in git: commit new recordings after each brew. Recordings hold nothing that identifies the scale or the owner (no serial, no BLE address, no per-unit name suffix): keep it so.
- **Label every recording after the brew** (mandatory, unasked): labels appended to the same JSONL, standard and vocabulary in `docs/labeling.md`.

## Brewing with the owner
The owner (answer in Russian) brews V60 (Comandante, BOOKOO scale), espresso on the K2 Pro (J-Ultra) and dzezva / mokka (no device data, the verdict carries the brew). The journal is the only knowledge base; the old Obsidian notes are read-only history.

Before a recipe
- Offer only lots in stock (`in_stock`). Pick the method by what the roaster roasted the beans for and by the roast colour; another method is an experiment, say so. The lot's method marks (★ best, ○ fine, — not for it) record what was learned.
- Start from the current recipe of that lot and method, its last brews and findings. No brews yet: the roaster's recipe and similar lots; espresso on a new lot starts from J-Ultra 108 and one of the two K2 profiles in `docs/equipment.md`.
- Say each grinder's setting as a number and how far it is from where it stands now (the latest brew on that grinder, shown on the report's dashboard).

Writing a recipe
- Temperature is just a number (°C). Never write "actual" temperature or anything about the kettle's display.
- No WDT, tamping or distribution steps; no "pour slowly" for dzezva.
- V60: take the pour times of the last brew, unless the owner asks for earlier ones. The usual recipe is 200 g water.
- Espresso: next to extraction write the seconds of the main pour (extraction − soak − pause). Change one parameter at a time.
- Espresso on a new lot: keep the machine settings of the settled recipe (Black Art: 92 °C, flow 3, soak 8, pause 10) but extraction 80, and stop by weight (`--machine-stop-at`); calibrate from that recording, then set a short extraction (owner, 31-12).
- Scores are out of 10.
- Recipe first, discussion second. Never start a recording together with the recipe.

Recording
- Start only on the owner's separate command, in the background, `-o "recordings/<lot>/<method>"`; check the output says connected. No `--no-plot`: when the scale is switched off the recorder opens the brew graph by itself (the live viewer of `coffee serve`, which reloads when labels are appended and links back to the dashboard). The BOOKOO phone app must be disconnected.
  - V60: `uv run coffee record v60-<lot> --scale -o "recordings/<lot>/v60"`; start the voice guide first (`experiments/predictor/predict.py live --dir <folder> ... --confirm-only --pours ...`, `docs/voice.md`).
  - Espresso: start the voice guide first (`experiments/predictor/espresso.py live --dir "recordings/<lot>/espresso" --dose .. --grind .. --stop-at .. --yield .. --sugar .. --juice ..`, `docs/voice.md`), then `uv run coffee record espresso-<lot> --scale --machine --machine-set temp=..,flow=..,soak=..,pause=..,extraction=.. --machine-stop-at <g> --machine-auto-scale --yes -o "recordings/<lot>/espresso"`, machine settings only after the owner's yes for that brew. Extraction can be set in steps of 1 s over the protocol (the phone app only moves it by 10; 31 verified 28-12). With `--machine-auto-scale` the recorder tares the scale in the middle of the soak, starts its timer at the main pump, zeroes the timer when the cup comes off and tares the scale when the cup is back on it for the juice; otherwise send the scale nothing during a brew.
- Start `uv run coffee serve` in the background together with every recording (if it is not running), so the owner has the dashboard at http://127.0.0.1:8765; stop it only on the owner's word (owner, 31-12: it was stopped the day before and not started again).
- With Bluetooth off the recorder switches it on by itself; if that fails it says so aloud up to 3 times, 30 s apart, and records nothing until it is on (31-12).
- After "запускай" the machine must be on the link within 2 minutes: the espresso guide says so aloud by itself ("Машина не на связи уже две минуты…"); check the recorder output too and tell the owner.
- Stop when the owner switches the scale off (the recorder stops by itself), on the owner's command, or when the data shows the cup lifted. "Done" without a lifted cup: check the data first. Stop with SIGINT.

Voice and hints
- The Mac is in another room: silent by default. In headphones, on request: only confident scale events; confirm what was done with the grams at the lift, tare silently, each phrase once, name the grinder while the owner is at the scale; with the voice on the scale does not beep.
- Speech only with the built-in `say` and macOS voices, nothing installed (must work on the work Mac too).
- At the end of a brew (scale switched off) wish "Хорошие чашки" (the guides say it after "Запись закончилась"); after a dzezva, "Хорошие джезвы".
- Mid-brew hints through `~/.cache/coffee/say.txt`, useful ones only; a correction in the middle of a recipe is welcome.

After a brew, unasked
1. Label the recording (`docs/labeling.md`, English). Ask about anything unclear on the curve. The graph is already open (the recorder opened it) and picks the labels up by itself; open it only if the recorder did not (`uv run coffee plot <file>`).
2. Summarise the key points, not every point: dose, first drop, output at control seconds (espresso 10/15/20/25/30 s from the first drop; V60 at each pour), flow, pump stop, drip-through, cup and ratio.
3. Taste and score only in the owner's words. Drinks with milk or juice: do not ask about taste, record the process only. Black Art espresso on the settled recipe (12 g, J-Ultra 113): ask nothing after the shot, not even about the stream; the owner says it when something is off (30-12).
4. `git pull` first (the owner writes from two Macs). Append to the journal (one JSON object per line, `ensure_ascii=False`, fields as in `docs/journal.md`, with `time` (HH:MM: the recording's start; without a recording, the time the owner asked for the recipe, minutes do not matter); earlier lines are changed only to fix a mistake): the brew, the recipe for the next one, a finding if there is one; `reference: false` for a brew that must not guide the next recipe; a lot finished → `in_stock: false`. Then `coffee journal check`, the page `coffee serve` (http://127.0.0.1:8765) follows the journal by itself; if it is not running, start it in the background, commit and push (with the recording and labels).

## Rules
- Autonomy first (owner, 28-12): whatever the program can do by itself (open the graph, stop or reset the scale timer, speak a phrase) goes into the program, not into a rule for the agent.
- Public repository: nothing that narrows down where the owner lives beyond the country (no shop names, cities, addresses, water utility or water source well, delivery details). Taste verdicts are fine.
- Never send to the scale without an explicit request: `0x09` calibrate, `0x15` shutdown, `0x20`-`0x22` factory parameters / serial number. Never flash firmware.
- Machine: never send anything but read-only queries (`coffee machine status`, `coffee record --machine`) without the owner's explicit yes for that brew; `machine set`, `machine start`, `record --machine-set` and `record --machine-stop-at` need `--yes`. Pump or heater without water / holder can damage it. Never `0x20` reset or `0x06` with `isClear=1`.
- Commands are written with response to FF12; replies come on FF12 and FF11 (powder `0x0F` arrives on FF11).
- Mark protocol findings in docs as verified on hardware or inferred, with the firmware version.
- Firmware images are untrusted downloads: static analysis only, never execute them.

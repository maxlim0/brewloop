# brewloop

Each brew teaches the next one. A home coffee lab over Bluetooth LE: one command, `coffee`, records
every brew from a smart scale and an espresso machine into one file, shows it as a chart, and keeps a
labeled archive of real brews, so the next recipe can be chosen from the last ones. A home brewing
project, not affiliated with the vendors.

## Why

The point is the next recipe: which parameter to turn, and why. Taste alone does not say why a cup
came out the way it did. With the scale and the machine recorded on one clock, every brew leaves numbers
next to the tasting notes: dose, grind, when each pour started and how much went in, drawdown time,
yield, and for espresso the machine's phases and when the pump stopped. Comparing brews then becomes
comparing curves, and a good recipe can be repeated.

Every recording is labeled event by event (beans weighed, kettle on, cup on, pour 1, dripper off…).
The labeled archive is also the base for recognizing what happens on the scale by itself. The first use
of that is a voice guide that confirms each step as it is done.

## The loop: from the last brew to the next recipe

The recordings can say what happened, but only the person who drank the cup can say whether it was
good. So the next recipe is always built from the person's verdict on the last one, read against the
numbers of that brew and the earlier brews of the same beans:

- **A correction**: "too sour", "too bitter", "the water ran through too fast". The verdict is matched
  with what the recording shows (drawdown time, pour times, shot time from the first drop, yield), and
  one parameter is changed for the next brew: grind, temperature, pour times, dose or ratio.
- **A repeat**: "like yesterday". The parameters of that brew are taken as they are, pour times
  included, and the brews can be compared curve by curve afterwards.

Every brew gets a short tasting note: acidity and bitterness as numbers, descriptors, a score out of 10, and
whether it is a reference brew for these beans. A recipe for each lot of beans is kept next to its brews
and updated after each one.

**Status.** The loop is in daily use. Its knowledge base is the journal
[`data/journal.jsonl`](data/journal.jsonl): every lot of beans, every brew with its numbers and verdict, the
recipe for the next brew of each lot and method with its history, and the findings (format:
[docs/journal.md](docs/journal.md)). Next step: suggest the next recipe from the journal by itself. This needs
testing on real brews against the person's verdicts before it can be trusted.

## Setup it is used on

| Role | Gear | In this project |
|---|---|---|
| Scale | BOOKOO Themis Ultra (firmware V4.0.5) | recorded over BLE: weight, flow, timer; pour signals |
| Espresso machine | iKape K2 Pro (CERA+ PCM03S, HappyGo app) | recorded and controlled over BLE |
| Pour-over | Hario V60 01, paper filter, Comandante hand grinder | V60 brews on the scale |
| Kettle | gooseneck kettle with temperature control | weighed on the scale when the water is measured |
| Espresso grinder | J-Ultra | not connected |
| Computer | a Mac, macOS `say` for the voice guide | Linux works for recording too |

## What it does

- **Record a brew**: scale and machine into one JSONL file on one clock. Pour signals: the scale
  beeps at the planned pour times. The scale switched off ends the recording by itself.
- **Control the machine**: read its settings and state, set temperature, flow, pre-infusion and
  extraction, start and stop; stop the pump at a weight read from the scale.
- **View**: an offline HTML viewer of every recording: weight, flow, labeled events, machine phases.
- **Label**: a standard for event labels appended to the recording ([docs/labeling.md](docs/labeling.md)).
- **Journal**: every lot, brew, verdict and next recipe in one JSONL file, checked by `coffee journal check`;
  `coffee serve` shows it as a live page in the browser, see [Journal](#journal).
- **Voice guide** (experiment): the next step of a V60 brew predicted from the labeled brews,
  spoken in headphones ([docs/voice.md](docs/voice.md)).
- **Each device alone**: every documented scale command, machine commands, firmware backup.

| Device | Command | What works |
|---|---|---|
| **BOOKOO Themis Ultra** scale | `coffee scale` | live weight, flow and timer, recording, every documented command. [Official protocol](https://github.com/BooKooCode/OpenSource/blob/main/bookoo_ultra_scale/protocols.md) |
| **iKape K2 / K2 Pro** espresso machine (CERA+ PCM03S, HappyGo app) | `coffee machine` | read settings and state, set temperature, flow, pre-infusion and extraction, start and stop. [What was verified](docs/ikape-k2/README.md) |

Built on [bleak](https://github.com/hbldh/bleak). A new device is one more package, see
[Adding a device](#adding-a-device).

## Demo

Screenshots of the viewer (`coffee plot`) on real recordings from [`recordings/`](recordings). Weight on top,
flow below, labeled events as bands and lines with their names, all on one time axis (the scale timer).

**V60, whole recording**: everything the scale saw from switching on to switching off. Beans weighed in a
container, kettle on, tare, water poured (here once without a tare, so the water went back into the bottle and was
weighed again), cup, dripper with filter, grounds, bed leveled, timer, four pours, dripper off, cup off.

![V60: the whole recording with every labeled event](docs/img/v60-whole-recording.png)

**V60, the brew**: four pours with the weight each one reached, the drawdown, dripper off at 3:00, cup off.

![V60: four pours, drawdown, dripper off](docs/img/v60-brew.png)

**Espresso shot, scale and machine together**: the orange strip is the machine's pump, from its own log. The
recorder tared the scale and started its timer by itself (`--machine-auto-scale`), then come the first drop, the main
flow (about 1.8 g/s), the pump stopped by weight (stop sent at 15.3 g, the machine stopped at 18.5 g), the drip tail,
the cup lifted and the machine's lid put under the spout for the last drips.

![Espresso: auto timer, first drop, main pump, stop by weight, drip tail](docs/img/espresso-shot.png)

**Events labeled so far** (20 recordings: 9 V60, 11 espresso), full vocabulary in [docs/labeling.md](docs/labeling.md):

| Group | Events |
|---|---|
| Prep | `dose`, `container_on` / `container_off`, `kettle_on`, `kettle_lid_off`, `kettle_fill`, `kettle_off`, `tare`, `timer_start`, `bump`, `scale_moved`, `prep`, `scale_off` |
| Pour-over | `cup_on`, `dripper_on`, `filter_on`, `grounds_in`, `brush`, `level_bed`, `pour` (1 = bloom), `dripper_off`, `cup_off` |
| Espresso | `first_drop`, `flow_ramp`, `preinfusion_drip`, `pump_main`, `target`, `pump_stop`, `drip_tail`, `catch_cup_on`, `add_in` (sugar, juice) |

**What the voice guide said** during that shot, live in headphones (Russian; it confirms what was just done):

| Phrase | Meaning |
|---|---|
| Весы подключены. Мельница на 113, не менять. Взвесь зерно, 12 грамм. | scale connected; grinder stays at 113; weigh 12 g of beans |
| Машина настроена под рецепт: 92 градуса, поток 3, предсмачивание 8, пауза 10, экстракция 80. | machine set to the recipe |
| Зерно взвешено, 12,1 грамма. Смолите зерно. | beans weighed: 12.1 g; grind them |
| Чашка. / Сахар, 7,9 грамма. | cup on; sugar 7.9 g |
| Машина пошла. / Таймер. / Насос стоп. | machine started; scale timer started; pump stopped |
| 24, снимай чашку. / Сок, 112 грамм. | 24 g, take the cup; juice 112 g |

No hardware is needed to look around: after `uv sync`, `uv run coffee plot` opens the viewer on every recording
in this repository.

## Compared with Beanconqueror

[Beanconqueror](https://beanconqueror.com/) is the mature open-source brew journal for iOS and Android: beans,
grinders, water, ratings, and live charts from many Bluetooth scales (BOOKOO included), pressure sensors,
thermometers and a refractometer, with brew by weight on the machines it supports. For logging brews on a phone, use
it. This project is a different thing: a lab on a computer. It records the whole session, from weighing the beans to
lifting the cup, labels every event in it, learns to recognize those events from the scale alone, speaks a voice
guide, and keeps the labeled recordings open. It also drives the iKape K2 Pro, which Beanconqueror does not support.

## Install and run (uv: macOS / Linux / Windows)

```sh
uv sync
uv run coffee scan                             # which known devices are nearby
uv run coffee record v60 --scale               # record a brew; scale off (or Ctrl+C) stops it, the viewer opens
uv run coffee record espresso --scale --machine   # both into one file, on one clock
uv run coffee plot                             # viewer: weight, flow, labeled events, all recordings
uv run coffee serve                            # the journal: dashboard, lots, brews, next recipes (live)
uv run coffee scale watch                      # one device alone
uv run coffee machine status
```

The shape is always the same: `coffee <device> <action>` for one device, `coffee record` with one flag
per device for a brew. `--help` works at every level.

Each device accepts one BLE connection: close its phone app first. On macOS the terminal needs
Bluetooth permission (System Settings → Privacy & Security → Bluetooth).

## A brew, step by step

V60, 13 g, 200 g of water in four pours:

```sh
# 1. optional: the voice guide, started first; it waits for the new recording
python3 experiments/predictor/predict.py live --dir "recordings/<lot>/v60" --water bottled \
    --dose 13 --grind 21 --temp 93 --dripper-off 185

# 2. record; the scale beeps at 0:30, 1:07 and 1:55 of its timer
uv run coffee record v60-<lot> --scale --scale-beeps 30,67,115 -o "recordings/<lot>/v60"
```

3. Brew. Start the scale timer at the bloom. Switch the scale off at the end: the recording stops
   10 s later and opens its chart. With `coffee serve` running it is the live viewer: it reloads when
   the recording changes and links back to the dashboard.
4. Label the recording: `label` lines appended to the same file, then one `brew` line with the
   settings, pour times, yield and the taste notes ([docs/labeling.md](docs/labeling.md)).
5. The open chart shows the labels by itself (without `coffee serve`: `uv run coffee plot <file>`).
6. Commit the recording. After a labeled V60, `python3 experiments/predictor/predict.py flow`
   refreshes the voice guide's flow.

Espresso is the same with `--machine` next to `--scale`; see [Recording options](#recording-options) for changing the
machine's settings and stopping the pump by weight.

## Journal

`data/journal.jsonl` is plain text, one JSON object per line: lots, water, brews, recipes, findings. New lines
are appended after each brew; the current state (the recipe for today, where each grinder stands, what is in
stock) is what reading the file to the end gives. Format and privacy rules: [docs/journal.md](docs/journal.md).

```sh
uv run coffee journal check        # broken lines and references: unknown lot, water, method, grinder, duplicate ids
uv run coffee serve                # http://127.0.0.1:8765, redraws by itself when the journal changes
uv run coffee report -o page.html  # the same page as one offline file
```

`coffee serve` only reads files, so it runs next to `coffee record` without touching the devices. The interface is in
Russian and English (switch at the top left, or `?lang=en` in the address); what the person wrote stays as written.

![Journal: dashboard with servings per day, grinders and the next recipes](docs/img/journal-dashboard.png)

![Journal: one lot, its recipe for the next V60 and every brew](docs/img/journal-lot.png)

The page:

- **Dashboard**: totals (servings, grams of coffee ground, litres drunk), a bar chart of servings per day, week
  or month over a chosen period; where each grinder stands and how much it has ground, the machine's last
  settings, the last V60 temperature; the next recipe of every lot and method in stock.
- **A lot**: the bag (roaster, origin, process, roast), a tab per method with the recipe for the next brew,
  every brew as a table row that opens the person's words and a link to its chart, the findings and the recipe
  history. Lots are listed by last use; finished lots stay with their history, so a bag bought again a year
  later is compared with the old brews.
- **Water** and **Equipment** ([docs/equipment.md](docs/equipment.md)).

Litres are estimated with 1 g = 1 ml from what reached the cup: espresso output, V60 cup (or the water minus
about 2.5 g per gram of coffee left in the grounds), dzezva water, mokka output.

## Recordings

`recordings/<lot>/<method>/<date>_<time>_<label>.jsonl`: the raw archive, tracked in git. One JSON
object per line: `meta`, connection and firmware lines, scale samples (`w`, 10 per second), pour
signals, machine lines, then the labels and the `brew` summary. Nothing in a recording identifies the
scale or its owner (no serial number, no BLE address). Line format: `src/coffee/record.py` and the
`follow.py` of each device.

## Voice guide (experiment)

`experiments/predictor/predict.py` follows a live V60 recording and speaks in headphones (macOS `say`):
the next step ("Дальше: чашка"), a confirmation when the scale shows it, or its best guess when
something else happened; pours by target with the next pour time; drawdown marks. The flow of steps
and the weight of each step are learned from the labeled brews, per water (bottled water is measured
into the kettle on the scale, tap water is not). Replayed against the labeled V60 brews it gets
almost every step right with no wrong ones; rules and results in [docs/voice.md](docs/voice.md).
Phrases are in Russian.

## Recording options

```sh
coffee record v60 --scale --scale-beeps 25,55,1:30      # one beep when the scale timer passes each pour time
coffee record espresso --scale --machine \
    --machine-set temp=92,flow=3,soak=8,pause=8,extraction=40 --yes   # change the machine, then record
coffee record espresso --machine                        # the machine alone (until Ctrl+C, no viewer)
```

- Pick devices with `--scale`, `--machine`; without any, the scale is recorded.
- Options of a device start with its name (`--scale-beeps`, `--machine-set`) and need its flag.
- Anything that changes the machine needs `--yes`.
- The scale is the main device: switched off, it ends the recording (after `--scale-grace` seconds,
  default 10, to survive a dropped link). The machine is optional next to it: asleep or gone, the
  recording goes on and keeps looking for it.
- `--machine-stop-at 18` (needs `--scale` and `--yes`) stops the pump when the scale reads 18 g (`k2_stop` line). Coffee keeps
  running after it, so set it below the target yield, and stay near the machine's button. Worked on the K2 Pro on 2026-12-23: standby 1.1 s after the command.
- `--machine-set` is sent once, on the first connection, and read back (`k2_set` line: accepted or not).
- `--machine-auto-scale` (needs `--scale`) tares the cup 2 s after the machine starts brewing and starts the scale
  timer at the expected main pump (heat-up, soak, pause), so nothing is pressed during the shot (`scale_cmd`, `k2_auto` lines).
- The viewer draws a machine strip above the weight (heat-up, pre-infusion, pause, pump, inferred
  backwards from the end of `brewing`) and a dashed line at the pump stop.

Labels: [docs/labeling.md](docs/labeling.md).

## Scale alone

```sh
coffee scale watch | info | probe            # live values | firmware and serial | GATT dump (debugging)
coffee scale tare
coffee scale timer start|stop|reset|tare-start
coffee scale mode weight|timing|timing-auto|ratio|ratio-auto   # firmware V4.x
coffee scale mode auto --v3                                    # firmware V3.x format
coffee scale powder 18.5                     # dose in grams (V4)
coffee scale ready on|off                    # automatic submodes (V4.0.3+)
coffee scale autostop timing flow|filter|server   # automatic stop condition (V4)
coffee scale keepawake | shutdown            # V4.0.1+ / V4
coffee scale beep 0-3 | autooff 5-30 | smoothing on|off
```

Tested on firmware V3.1.0 and V4.0.5. V3 and V4 use different mode formats;
see [docs/protocol-notes.md](docs/protocol-notes.md).

## Espresso machine alone

```sh
coffee machine status                        # settings and live state (read-only)
coffee machine set --temp 92 --flow 3 --soak 8 --pause 8 --extraction 40 --yes
coffee machine start brew --yes              # heat + pre-infusion + pause + extraction
coffee machine stop
```

`set` and `start` heat or pump: check water, portafilter and cup before adding `--yes`. `set` of the
work parameters is verified on the K2 Pro (2026-12-21); temperature set and start/stop are not yet.
If the machine is not found, press its button: it sleeps with the radio off.

## Docs

- [docs/journal.md](docs/journal.md): the journal format and privacy rules.
- [docs/equipment.md](docs/equipment.md): the grinders, drippers, cups, kettle, scales and the K2 Pro (in Russian).
- [docs/labeling.md](docs/labeling.md): labeling standard and event vocabulary.
- [docs/voice.md](docs/voice.md): the V60 voice guide.
- [docs/protocol-notes.md](docs/protocol-notes.md): scale protocol details verified on hardware (V3.1.0, V4.0.5).
- [docs/ikape-k2/](docs/ikape-k2/README.md): the espresso machine: what was verified, protocol reference.
- [docs/firmware.md](docs/firmware.md), [docs/firmware-re.md](docs/firmware-re.md): scale OTA server, firmware backup, static analysis.
- [docs/related-projects.md](docs/related-projects.md): other open-source BOOKOO projects.

## Adding a device

1. Make a package in `src/coffee/devices/<name>/` that exports a `Device` (`src/coffee/device.py`
   describes every field): how to recognise it, its own commands, its `--<kind>-...` recording options
   and a `follow` coroutine that writes JSONL lines.
2. Add it to `DEVICES` in `src/coffee/devices/__init__.py`.

`coffee <kind>`, `coffee record --<kind>` and `coffee scan` pick it up from there. Each `kind` is one device
for now; a second scale model needs a way to choose between the two (by what `matches` finds nearby).

Checks without hardware: `uv run python -m unittest discover tests`.

## Run with Docker (Linux only)

Docker Desktop on macOS/Windows can't reach the host Bluetooth adapter, so use uv there.
On Linux the container talks to the host's BlueZ over D-Bus:

```sh
docker compose run --rm coffee scan
docker compose run --rm coffee scale watch
```

## Firmware backup

BOOKOO's OTA server only lists recent builds, and V3.x is already gone. To keep your own
copy of every build the server still offers (verified against the server's sha256):

```sh
python3 tools/fetch_firmware.py firmware   # firmware/ is git-ignored
```

Server addresses and API: [docs/firmware.md](docs/firmware.md).
Protocol details not covered by the official spec: [docs/protocol-notes.md](docs/protocol-notes.md).

## License

MIT. Not affiliated with BOOKOO, iKape or CERA+.

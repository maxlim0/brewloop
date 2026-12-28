# The brew journal

`data/journal.jsonl` is the knowledge base: every brew, the recipe for the next one, findings, lots and
water. One JSON object per line. New records are appended; nothing is rewritten, except to fix a
mistake. The current state (the recipe for today, where the grinders stand, what is in stock) is what
reading the file to the end gives (`src/coffee/journal.py`).

- `uv run coffee journal check`: broken records and references (unknown lot, water, method, grinder,
  duplicate brew id, a recipe pointing to a brew that is not earlier, a recording that does not exist).
- `uv run coffee serve`: the page live at http://127.0.0.1:8765, read from the journal on every request and
  redrawn when the file changes. `uv run coffee report` writes the same page to a file: one HTML page for people, next to the brew viewer, with links from brews to
  their recordings.

Field names are English. Text fields (`notes`, `text`, `changed`, `about` …) are in whatever language
the person writes. Numbers are numbers: grams, °C, seconds.

## Privacy

The file is public. Nothing that narrows down where the person lives beyond the country: no shop
names, cities, addresses, water utilities or water source wells, delivery details; no device serial
numbers or BLE addresses. Water is kept by its name and composition only. Taste verdicts are fine.

## Record types

Order in the file: `lot` and `water` first, then records in date order; a recipe written after a brew
comes after that brew.

### `lot`: a bag of beans

`id` (slug, e.g. `lacava-black-art`), `name` (as on the bag and in `recordings/<name>/`), `roaster`,
`origin`, `process`, `altitude_m`, `variety`, `roast`, `harvest`, `sca`, `descriptors`, `weight_g`, `components` (for
blends: list of `{name, process, altitude_m, variety, sca}`), `sources` (URLs), `roaster_recipe`,
`about` (roaster's description), `verdict` (the person's view of the lot), `in_stock` (default true),
`methods`: per method `{mark, text}` with mark `★` best, `○` fine, `—` not for this lot.

A later `lot` record with the same `id` updates the fields it carries, e.g. the bag is finished:
`{"type": "lot", "id": "lacava-black-art", "date": "2027-01-20", "in_stock": false}`.

### `water`

`id`, `name`, `kind` (`bottled`, `tap`), `minerals_mg_l`, `hardness`, `alkalinity` (as CaCO₃),
`composition_mg_l` (`HCO3`, `Ca`, `Mg`, `Na`, `K`, `SO4`, `Cl`, `F`), `notes`, `in_stock`.
Merged by `id` like lots.

### `brew`: one brew

Common: `id` (`<date>-<lot short>-<method>[-n]`), `date`, `time` (`HH:MM`, local: the recording's start; without a recording, when the owner asked for the recipe; required with a `recording`, `coffee journal check` says so), `lot`, `method` (`v60`, `espresso`, `other` for any other brewer, named in `notes`,
`dzezva`, `mokka`), `water`, `dose_g`, `grinder` (`comandante`, `j-ultra`), `grind`, `temp_c` (the
number on the kettle or the machine's setting), `taste` (`acidity`, `bitterness`, `sweetness`, `body`,
`score`, each 0–10, only what was given), `reference` (false when the brew went wrong and must not
guide the next recipe), `changed` (what was changed against the last brew and why), `notes` (what
the person said and saw), `recording` (path under `recordings/`), `drink`, `add_ins`.

By method, as far as it can be measured:

- `v60`: `water_g`, `pours` (`[[start s, up to g], …]`, the bloom first; unknown times as null),
  `drawdown_s` (dripper off), `cup_g`.
- `espresso`: `machine` (`flow`, `soak_s`, `pause_s`, `extraction`), `stop_at_g` (stop sent by the
  recorder), `pump_stop_g`, `main_flow_gs`, `yield_g` (weighed on the free scale), `curve`
  (`[[s from the first drop, g], …]` for brews timed by hand).
- `dzezva`, `mokka`: `water_ml`, `start_temp_c`, `heat`, `stir_at_s`, `off_at_s`; mokka also
  `flow_start_s` (coffee starts to come out) and `yield_ml`. Little can be
  measured here; the verdict in `notes` and `taste` carries the brew.

### `recipe`: the recipe for the next brew

`date`, `lot`, `method`, `after` (the brew it was written after, or null for a starting recipe),
`text` (the recipe as a person reads it), optional `params` (the same fields as a brew, for code)
and `args` (options for `coffee record` and the voice guide). The last recipe of a lot and method
is the current one; the earlier ones are its history.

### `note`: a finding

`lot`, `method`, `text`, optional `date` and `brews` (ids it came from). General rules for a lot
and method have no date.

### `grinder`: a grinder moved without a brew

`date`, `grinder`, `grind`, optional `lot`, `method`. Otherwise a grinder's position is taken from
the latest brew that used it.

# Equipment

The owner's coffee equipment: what each device is, its numbers and how its settings work. For writing
recipes. Brew results live in the journal (`docs/journal.md`), not here.

## Grinders

### Comandante C40
- Hand grinder, standard clicks (not Red Clix), ≈30 µm per click. Clicks are counted from zero (burrs closed).
- Used for V60 and mokka. All brews before 2026-12-02, of any method (dzezva and espresso included), were on it.

### 1Zpresso J-Ultra
- Hand grinder, external adjustment, 100 clicks per turn. The setting is written as clicks from zero:
  `132` = 1 turn + number 3 + 2 clicks.
- Zero: turn until the handle no longer spins freely under its own weight, scale on 0.
- Used for espresso and dzezva.
- Espresso on the K2 Pro: new beans start at **108**. 1 click ≈ ±2–3 g of output in 30 s (found on 5 + 5
  pre-infusion); the step gets much larger near the choke point.

Unverified, check by experiment:
- Counter-clockwise is finer, clockwise coarser.
- Zero floats within ±10 clicks.

### Manufacturer ranges

| Method | Comandante C40 | J-Ultra |
|---|---|---|
| Dzezva (Turkish) | 3–8 | 75–120 |
| Espresso | 7–13 | 100–170 |
| Mokka / AeroPress | 14–20 | 200–270 |
| Pour-over | 18–35 | 270–330 |

1 Comandante click ≈ 9–12 J-Ultra clicks. Use the conversion only as a starting point.

## Drippers
All Hario.
- **V60 01 clear** (V60-01 Clear, plastic, with handle): **75.7 g**. The main one, every V60 brew is on it.
  13 g of coffee fits easily.
- **V60 01 NEO Tritan** (VDN-01, amber, no handle): faster flow than the classic, grind and time do not
  transfer. Not used yet.
- **V60 02** (white plastic): for large brews, not used yet.
- Paper filter 01: **1.0 g**.

## Mokka pots
All three work on induction. Volumes from memory: check by weighing water up to the valve.

| Pot | Maker | Water |
|---|---|---|
| 2 tz | Bialetti New Moka Induction, red | ≈110 g (spec: 130 ml full, ≈100 ml coffee) |
| 4 tz | Bialetti | ≈140 g |
| 6 tz | unbranded | ≈180 g |

## Dzezva
- 140 ml, brewed at **110 ml**.

## Cups
Weights let a scale recording tell which cup was on it.

| Cup | Volume | Weight | Walls | Used for |
|---|---|---|---|---|
| Main (white, for black coffee) | 200 ml | **192.1 g** | medium | V60 (usual recipe 200 g water, fits), dzezva (rinse with cold water first), cappuccino (warm it first) |
| Thick-walled | 190 ml | ? | thick | — |
| Espresso ACF (Italy) | ≈50–60 ml | ? | thick | espresso |
| Espresso illy | ≈50 ml, a bit less than ACF | ? | thin | — |

## Water
- Tap water through a jug filter; cartridge changed 2026-12-20.

## Kettle
- **Fellow Stagg EKG Pro**, 900 ml, 40–100 °C in 0.5 °C steps. HOLD keeps the temperature 15/30/45/60 min;
  PRE-BOIL boils first, then cools to the set temperature.
- Empty weight **without lid 711–713 g** (usually put on the scale this way), **with lid ≈780 g**. Used to
  recognise the kettle on the scale.
- In recipes the temperature is just the number set on the kettle.

## Scales
- **BOOKOO Themis Ultra**, firmware V4.0.5: weight, flow (g/s), timer, auto-start/stop modes. Read and
  recorded by this repo: see the [README](../README.md) and [protocol-notes.md](protocol-notes.md). The scale
  holds one connection: close the BOOKOO phone app while the tool is connected.
- **Timemore Black Mirror Basic 3**: no Bluetooth.

## Espresso machine: iKape K2 Pro

Portable espresso machine, **58 mm holder** (the plain K2 has 51 mm: its reviews apply with caution).
Factory model CERA+ PCM03S-MAX, sold under the iKape name.

### Baskets (58 mm)
- **IMS 2T MB70, 12–18 g**: the main one, in use.
- **IMS T1T, 7–9 g**: single.
- Stock K2 basket: large, ≈18–24 g (unconfirmed), not used.

### App and Bluetooth
- iPhone app: HappyGo CERA. Same protocol as the plain K2 (SproControl, see [ikape-k2/](ikape-k2/README.md)
  for what was verified on hardware).
- **Sleeps with Bluetooth off**: while asleep it is not even advertising. Press the button on the machine to
  wake it, then it answers at once.
- **The app may lose the extraction and flow fields** (looks like a plain K2) if it connects right after our
  tool and misses the machine's full reply. Firmware is not changed. While the fields are missing, save
  nothing (the flow would be written on a 0–2 scale): close the app and open it again.
- While the tool is connected the phone cannot connect: start the shot with the machine's button.

### Settings

| Setting | Now | How it works |
|---|---|---|
| Tank | full, 75 ml | open tank, the whole water supply for one shot; empty after the shot |
| Flow | 3 (range 1–15) | pump speed. Higher = more output in the same time. All grind calibration is on 3 |
| Extraction | 40 (step 10, max 250) | how long the machine pumps, in seconds, **counted together with pre-infusion** |
| Pre-infusion | 5 + 5 standard; 10 + 10 on 16 g | soak + pause, step 1 s, **max 10 + 10**. Its water comes from the same tank |
| Temperature | 93–94 °C | barely changes the flow, changes taste: higher = fuller extraction, less acid, more bitterness |
| Manual stop | button on the machine | stops before extraction ends |

**Main pour = extraction − soak − pause.** Changing pre-infusion changes the main pour: recompute
extraction. In recipes write extraction plus the seconds of main pour it gives.
- 5 + 5: extraction 30 → 20 s, 40 → 30 s.
- 8 + 8: extraction 30 → 14 s, 40 → 24 s, 50 → 34 s.
- 10 + 10: extraction 40 → 20 s, 50 → 30 s.

### Two profiles
Before each shot check pre-infusion and temperature against the profile.

| Profile | For | Dose | Pre-infusion | Target | Start |
|---|---|---|---|---|---|
| **Espresso 1:2** | milk, cappuccino | 14 g | 5 + 5 | 28 g in 28–30 s | J-Ultra 108, 93 °C |
| **Lungo ≈1:2.5** | solo, americano | 16 g | 10 + 10 | ≈40 g (tank limit ≈42 g) | J-Ultra 108, 94 °C |

Pre-infusion is matched to the dose (10 + 10 found on 16 g); a smaller dose likely needs it tuned again.
The grind rule (1 click ≈ 2–3 g) was found on 5 + 5: do not compare 10 + 10 shots with it directly.

### Controlling output
- **Grind** sets the flow through the puck: ≈0.9 g/s at 108 with 14–16 g.
- **Careful with coarse:** the water runs through fast but the shot is under-extracted (sour, watery, empty).
  Change 1–2 clicks per shot and judge by taste, not only grams and time.
- **Flow** is the second lever (more grams in the same time). Change it only as a separate experiment, one
  parameter at a time.
- **With a full tank the shot ends when the water runs out**, not when extraction ends: two shots at
  extraction 60 and 80 both stopped at ≈32 g pumped, ≈43–44 g in the cup after the drip. Output is set by the
  water in the tank: full 75 ml gave 43.5 g; for 24 g try ≈55 ml (unchecked).
- **No 3-way valve:** it keeps dripping a few grams after the pump stops (+4.6 g to +11 g seen), the puck
  stays wet. Stop a few grams before the target or aim the recipe at the total with the drip.

### Water budget
75 ml in the tank → ≈42 g in the cup. The rest: the puck holds ≈1–1.2 g water per g of coffee (16 g → ≈16–20 g),
≈15–20 g stays in the machine (heater, tubes, above the puck) or goes as steam. The seller's product page says
the same (at least 50 ml in, the machine keeps 15–20 ml, 30–35 ml out): this is normal, not a fault.
Still unchecked: grams of water at the tank's MAX mark, and the wet-minus-dry puck weight.

### Pre-infusion finding
On 5 + 5 with 16 g the flow faded after ≈30 s, a puddle stayed on the puck and its bottom was dry (uneven
wetting); the practical ceiling was ≈33 g. **10 + 10 fixed it**: even flow, bottom evenly wet, no puddle,
42 g with the drip. With 10 + 10 the tank, not the pump, sets the ceiling.

### From owners and reviews
- Easy to choke with too fine a grind; leaks are cured by grind.
- "Dry heating" error below ≈30 % battery, even with a full tank.
- Light Ethiopians and naturals push the machine to its limit; temperature wanders, brightness suffers.
- Reviews suggest setting 1–2 °C higher and preheating; not applied here (the machine heats the water itself
  before extraction, the water path is short). Logs record the set temperature only.
- Other owners: 19 g → 38 g in 28 s; 18 g, tank to MAX, manual stop by weight.

### Commands
- `uv run coffee machine status`: read-only (settings, temperature, state). Safe any time.
- `uv run coffee machine set ...` and `uv run coffee machine start ...` only with the owner's yes, passed as
  `--yes`, after checking water, holder and cup. Setting extraction was verified 2026-12-21.

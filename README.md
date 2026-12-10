# Ender3 on Klipper

Klipper host on a Raspberry Pi 3 Model B.

Boards:
- **current** — [BigTreeTech SKR mini E3 v3](docs/boards/skr/skr-mini-e3-v3.md)
- **original** — [Creality 1.1.5 Melzi](docs/boards/creality-melzi/melzi-1.1.5.md), tmc2208 UART mod

Stack:
- [Klipper](https://github.com/Klipper3d/klipper) (3d-Printer firmware)
- [Moonraker](https://github.com/Arksine/moonraker) (Python 3 based web server. Exposes API of the printer with Klipper firmware which is commonly used by web interfaces like Fluidd and [Mainsail](https://github.com/mainsail-crew/mainsail))
- [Fluidd](https://github.com/fluidd-core/fluidd) (Web interface)

> **This repo is just a documentation and dump for myself on what I did. An easy way to recall and recover things. And maybe for someone else, who has stepped on same the road of customizing their old Ender.**

## Installation guide

WARNING: do not run your printer on my printer [config](config/) without reading and understanding it. I have several mods, which wont fit stock setup.

### 1. Install `Raspberry Pi OS Lite` (both 32 and 64 bit will work fine)
Use [raspberry Pi Imager](https://www.raspberrypi.com/software/) for installation.
Before installing, make sure that in settings ssh service is activated and add ssh key.

### 2. Start installation
`RPI_IP` comes from `group_vars/printer.yaml`, which is gitignored and auto-loaded by ansible.
Override it per run with `-e RPI_IP=<pi-ip>`.
```bash
cp group_vars/printer.yaml.example group_vars/printer.yaml  # then fill in RPI_IP
./install.sh
```

### 3. Install Klipper firmware to the printer board.
First installation is a bit tricky, but after that it is as easy as described in [Klipper Installation](https://www.klipper3d.org/Installation.html).
Flashing has nothing in common between the two boards — SD card versus ICSP and avrdude — so each
one's steps, references and board docs live with it:
- [**BigTreeTech SKR mini E3 v3**](docs/boards/skr/skr-mini-e3-v3.md) — current board
- [**Creality 1.1.5 Melzi**](docs/boards/creality-melzi/melzi-1.1.5.md) — the original, with the tmc2208 UART mod

## Utilities

### Update the printer config
Assembles one board's `config/<board>/` into a single `printer.cfg` on the printer and restarts
Klipper only if something changed. Klipper's `SAVE_CONFIG` refuses to overwrite a value that came
from an `[include]`, so the fragments are flattened on the way over. Anything `SAVE_CONFIG` writes
lives only on the pi — copy it back here or the next push drops it.
`BOARD` picks the directory. There is no default — leave it out and it lists the boards instead
of guessing, so a forgotten flag cannot push the wrong board's pins.
```bash
./push-config.sh -e BOARD=skr-mini-e3
./push-config.sh -e BOARD=skr-mini-e3 --check --diff       # preview
./push-config.sh --tags extras                             # only the klipper extras, no board needed
./push-config.sh -e BOARD=skr-mini-e3 --tags printer_cfg   # only printer.cfg, skips the klipper extras
```

## Known gotchas

### Pi freezes mid-print
The Pi 3B's default USB driver `dwc_otg` can lock up a CPU core on 6.6+ kernels and freeze the pi:
[raspberrypi/linux#6172](https://github.com/raspberrypi/linux/issues/6172).
[prepare.yaml](playbooks/prepare.yaml) switches it to `dwc2`. If the pi freezes anyway, the
watchdog reboots it and the kernel's last messages land in `/var/lib/systemd/pstore/` —
copy them out before the next reboot overwrites them.

### Slicer settings that fight the macros
- **Emit temperature commands automatically** must stay off. With it on, PrusaSlicer adds its own
  `M109`, which heats the nozzle through homing and meshing and it drools over the bed.
- **Pause must be `PAUSE`, not `M25`.** `M25` only stops Klipper reading the file — it never runs
  the `PAUSE` macro, so the toolhead stays hot on the print with no retract, lift or park.

## Full control of drivers including spreadCycle mode

### Notes
- [Setting "spreadCycle" vs "stealthChop" Mode](https://www.klipper3d.org/TMC_Drivers.html#setting-spreadcycle-vs-stealthchop-mode).
It is recommended to always use `spreadCycle` mode (by not specifying `stealthchop_threshold`). Currently, I am running on `stealthChop` mode (by setting `stealthchop_threshold: 999999`).
- [TMC interpolate setting introduces small position deviation](https://www.klipper3d.org/TMC_Drivers.html#tmc-interpolate-setting-introduces-small-position-deviation). For best positional accuracy consider using `spreadCycle` mode and disable interpolation (set `interpolate: False` in the TMC driver config)

## Bed soak
The bed sensor sits under the plate and reads target before the plate does, so `START_PRINT`
runs `WAIT_BED_SOAK` from [macros.cfg](config/skr-mini-e3/macros.cfg) before it meshes. The wait
ends once the bed heater's power stops falling. That figure comes from `[bed_soak]`, our own
Klipper module in [bed_soak.py](config/klipper-extras/bed_soak.py), which `push-config.sh`
copies into Klipper's `klippy/extras/`.
- [Adding a host module](https://www.klipper3d.org/Code_Overview.html#adding-a-host-module).
  How Klipper turns a Python file in `klippy/extras/` into a config section such as `[bed_soak]`
- [TEMPERATURE_WAIT](https://www.klipper3d.org/G-Codes.html#temperature_wait). The command
  `WAIT_BED_SOAK` blocks with, reading `[bed_soak]` as if it were a temperature sensor

## Purge line
`_LINE_PURGE` lays its line where `[purge_spot]`, from
[purge_spot.py](config/klipper-extras/purge_spot.py), says. It goes in front of or left of the
print when its bounds leave room, and otherwise slides along the front and left bed edges. Either
way it stays outside the convex hull of every object, so no travel between parts crosses it. A
Jinja template cannot call Python, so the macro reads the spot as `printer.purge_spot`, the status
Klipper asks the module for at that moment.

The extras' tests run on the Mac, and pre-commit runs them when an extra changes:
```bash
PYTHONPATH=config/klipper-extras .venv/bin/python -m unittest discover -s tests -t .
```

## Configure slicer (I use PrusaSlicer)
The Klipper macros do the heating, meshing, purging, pausing and parking, so the slicer only calls
them: `START_PRINT`, `END_PRINT`, `PAUSE` and `M600` sit in the printer preset's custom G-code.
The presets are kept in [slicer/](slicer/), so a slicer reset does not lose that:
```bash
./save-prusaslicer.sh    # into slicer/, pass a path if PrusaSlicer lives elsewhere
```
To restore, copy `filament/`, `print/` and `printer/` back into PrusaSlicer's configuration folder
(Help -> Show Configuration Folder).

## Mods:
- [Enclosure for electronics](https://www.printables.com/model/1199913-ender-3-raspberry-pi-housing)
- [Meanwell PSU relocation](https://www.printables.com/model/1287568-ender-3-meanwell-psu-relocation)

### Electronics:
- [Step-down converter (pipo, 24V to 5V for the pi)](hardware/pi-power/)
- [Buck converter](https://www.amazon.de/dp/B07SRXR1VT), what the pipo replaced
- [Relay (5V, 30A)](https://www.amazon.de/-/en/dp/B07TWH7FWW?th=1)
- [Wago clamps](https://www.amazon.de/-/en/dp/B00JB3U9CG?th=1)
- [Pi fan (Noctua NF-A4x10 PWM)](https://noctua.at/de/products/fan/nf-a4x10-pwm)

### Wiring:
- [Wiring diagram](docs/wiring.svg)

### Belt tensioners by [Cornely_Cool](https://www.thingiverse.com/cornely_cool/designs):
  - [X-axis](https://www.thingiverse.com/thing:2854971)
    - [X-axis remixed (screw hole aligned with the screw hole on the profile)](https://www.printables.com/model/1294669-ender-3-pro-belt-tensioner-x-axis)
  - [Y-axis](https://www.thingiverse.com/thing:3289057)
    - [Y-axis remixed (corner sliced off to let the bed travel further forward)](https://www.printables.com/model/1502618-ender-3-belt-tensioner-y-axis-40x40)

### Printhead:
- [Cooling (Minimus Snap Z)](https://cults3d.com/en/3d-model/tool/minimus-snap-4010-3-pro-3v2-5-neo-max)
- [Extruder (Bondtech LGX Lite PRO eXtruder)](https://www.bondtech.se/product/lgx-lite-pro-extruder/)
- [Hot Block (Slice Engineering)](https://www.sliceengineering.com/products/copperhead-hot-block)
- [Copperhead Heat Break (Slice Engineering)](https://www.sliceengineering.com/products/copperhead-heat-break)
- [Nozzle (Slice Engineering GammaMaster AP3X 0.4)](https://www.sliceengineering.com/products/gammamaster-nozzle?variant=43540963131633)
- [Wires cover (Armadillo Flex EZR)](https://cults3d.com/en/3d-model/tool/armadillo-flex-wire-conduit)

### Bed:
- 5mm CNC aluminium plate, magnetic for spring steel sheets
- [Heating mat (yourDroid 24V 220W, 235x235)](https://www.roboter-bausatz.de/p/yourdroid-heizmatte-heizbett-24v-220w-235x235mm-fuer-ender-3)
  glued underneath. Its own NTC 3950, rated to 190C, but run at `max_temp: 120` and
  `max_power: 0.65` — see [bed.cfg](config/skr-mini-e3/bed.cfg) for why

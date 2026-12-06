# BigTreeTech SKR mini E3 v3

The current board — STM32G0B1, on-board TMC2209s already on UART, native USB. Config:
[config/skr-mini-e3/](../../../config/skr-mini-e3/). The other setup is the
[Creality 1.1.5 Melzi](../creality-melzi/melzi-1.1.5.md).

> **This is for V3.0 — check the silkscreen.** BTT's V3.0.1 is a different board, not a revision:
> STM32F401 and every pin moved. It has its own
> [reference config](https://github.com/bigtreetech/BIGTREETECH-SKR-mini-E3/tree/master/firmware/V3.0.1/Klipper).

## Docs
- [schematic](skr-mini-e3-v3-schematic.pdf) and [pinout](skr-mini-e3-v3-pinout.pdf), from
  [BTT's hardware folder](https://github.com/bigtreetech/BIGTREETECH-SKR-mini-E3/tree/master/hardware),
  which also has the manual, copper layers and 3D files
- [tmc2209 datasheet](../../tmc/TMC2209_datasheet_rev1.09.pdf), the on-board drivers
- the reference configs the pins were checked against:
  [Klipper's](https://github.com/Klipper3d/klipper/blob/master/config/generic-bigtreetech-skr-mini-e3-v3.0.cfg)
  and [BTT's](https://github.com/bigtreetech/BIGTREETECH-SKR-mini-E3/blob/master/firmware/V3.0/Klipper/SKR-mini-E3-V3.0-klipper.cfg).
  Only `[bltouch]` rests on BTT's alone — Klipper's file has no probe section

## Install Klipper firmware
The board flashes from its own SD card: the pi builds the firmware, anything with a card reader
writes it.

### Compile firmware
On the pi:
```bash
cd ~/klipper
make clean        # drops the objects built for another board
make menuconfig
make
```
`make menuconfig` settings, with **Enable extra low-level configuration options** ticked:
```
Micro-controller Architecture = STMicroelectronics STM32
Processor model               = STM32G0B1
Bootloader offset             = 8KiB bootloader (stm32duino)
Clock Reference               = 8 MHz crystal
Communication interface       = USB (on PA11/PA12)
```
To run without USB, pick `Serial (on USART2 PA3/PA2)` and wire the TFT header to the pi's GPIO
UART.

### Flash
From this repo:
```bash
scp printer@<pi>:klipper/out/klipper.bin firmware.bin
```
Put `firmware.bin` in the root of a FAT32 card. Board off, card in, board on — the bootloader
renames the file `FIRMWARE.CUR` once it has taken.

## Wiring
The enclosure, with the pi, the converter, the relay and the mainboard:

![wiring](../../wiring.svg)

- **USB.** The Micro USB cable to the pi must not carry 5V, or the pi keeps the board powered
  after the relay cuts the 24V. Use a data-only cable, cover the plug's 5V pin with e.g. Kapton
  tape, or pull the `USB_PWR` jumper (P6).
- **Fans**, not on the drawing. The heatsink fan moves off its +24V splice onto `FAN2`, so
  `[heater_fan hotend_fan]` can gate it. Part cooling stays on `FAN0`. The
  [pinout](skr-mini-e3-v3-pinout.pdf) labels the headers. Heat the nozzle to 200 and check the
  heatsink fan spins: a wrong port fails silently and surfaces as a clog.

## Config
Set `serial` in [00-base.cfg](../../../config/skr-mini-e3/00-base.cfg) to the board's id
(`ls /dev/serial/by-id/` on the pi), then:
```bash
./push-config.sh -e BOARD=skr-mini-e3 --check --diff   # preview
./push-config.sh -e BOARD=skr-mini-e3
```
Before the first homing, check motor directions with `FORCE_MOVE` and endstops with
`QUERY_ENDSTOPS` — a mirrored dir pin drives the carriage into the frame.

# Creality 1.1.5 Melzi

The original board — atmega1284p with the tmc2208 UART mod. The other setup is the
[SKR mini E3 v3](../skr/skr-mini-e3-v3.md).

Not maintained any more, but not dead: [config/melzi/](../../../config/melzi/) is still a complete
config, so `-e BOARD=melzi` puts this board back.

## Docs
- [PCB 1.1.2 very similar to 1.1.5](Ender-3-pcb1.1.2-alsmost-the-same-1.1.5.PCB). Can use [altium.com](https://www.altium.com/viewer/) to open `.pcb` file.
- [1.1.5 board default firmware](1.1.5-silent-mainboard-8bit-default-firmware.zip)
- [tmc2208 datasheet](../../tmc/TMC2202_TMC2208_TMC2224_datasheet_rev1.14.pdf), the drivers of the UART mod

## Install Klipper firmware
First installation is a bit tricky, but after that it is as easy as described in [Klipper Installation](https://www.klipper3d.org/Installation.html).

### Compile firmware
Open firmware configuration menu, choose `atmega1284p` and save it
```bash
cd ~/klipper/
make menuconfig
```

### Connect Raspberry Pi to the printer board via ICSP headers
Creality 1.1.5 ICSP:
```
 GND  00  RST
MOSI  00  SCK
 VCC  00  MISO
```

Raspberry Pi header map:

Note: mapped with [WiringPi pin numbering scheme](https://pinout.xyz/pinout/wiringpi) and avrdude is configured for `type=linuxgpio`.
Don't get confused with [Raspberry Pi GPIO](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio):
```
                   00  5V
                   00
                   00
                   00
                   00
                   00
                   00
                   00
(VCC)        3.3v  00  WiringPi5 (MISO)
(MOSI) WiringPi12  00  GND
(RST)  WiringPi13  00  WiringPi6 (SCK)
                   00
                   00
                   00
                   00
                   00
                   00
                   00
                   00
                   00
```
My wiring colors map:
```
VCC  - Red
GND  - Black
MOSI - Yellow
MISO - Orange
SCK  - Green
RST  - Brown
```

Add our GPIO configuration according to connected pins:
```bash
cp /usr/local/etc/avrdude.conf ~/avrdude_gpio.conf
cat << EOF >> ~/avrdude_gpio.conf
programmer
  id = "pi_1";
  desc = "Use the Linux sysfs interface to bitbang GPIO lines";
  type = "linuxgpio";
  reset = 13;
  sck = 6;
  mosi = 12;
  miso = 5;
;
EOF
```
Test connection works:
```bash
sudo avrdude -p atmega1284p -C ~/avrdude_gpio.conf -c pi_1 -v
```
Flash bootloader
```bash
sudo avrdude -p atmega1284p -C ~/avrdude_gpio.conf -c pi_1-b 115200 -e -u -U lock:w:0x3F:m -U efuse:w:0xFD:m -U hfuse:w:0xDE:m -U lfuse:w:0xFF:m
sudo avrdude -p atmega1284p -C ~/avrdude_gpio.conf -c pi_1 -b 115200 -U flash:w:optiboot_atmega1284p.hex
sudo avrdude -p atmega1284p -C ~/avrdude_gpio.conf -c pi_1 -b 115200 -U lock:w:0x0F:m
```
Flash firmware:
```bash
sudo avrdude -p atmega1284p -C ~/avrdude_gpio.conf -c pi_1  -b 115200 -D -U flash:w:klipper/out/klipper.elf.hex:i
```

## Bookmarks
- https://www.klipper3d.org/Bootloaders.html#atmega1284p
- https://github.com/MCUdude/MightyCore

## Resources
- [Ramps 1.4 and Marlin UART guide](https://www.instructables.com/UART-This-Serial-Control-of-Stepper-Motors-With-th/)
- [tmc2208 how-to YouTube](https://www.youtube.com/watch?v=lNS6_cXNN_o)
- [Klipper-KingRoon-Printers tmc2208 config](https://github.com/nehilo/Klipper-KingRoon-Printers/blob/main/KP5L_Configuration/printer.cfg)

## UART mod refs
- https://www.reddit.com/r/ender3/comments/eq7krh/ender_3_113_board_tmc2208_in_uart_mode_with/
- https://simons.tech.blog/2020/01/19/creality-ender-3-v-1-1-3-tmc2208-uart-mod/

![1.1.5-back.jpeg](1.1.5-back.jpeg)
![1.1.5-front.jpeg](1.1.5-front.jpeg)

## Wiring
USB to the pi is a
[slim angled Mini USB cable (AMRI-V3LE, 20 cm)](https://www.aliexpress.com/item/1005005988928530.html):

![wiring](../../wiring.svg)

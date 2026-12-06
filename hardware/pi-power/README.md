# ender3 pipo

> **The first fabricated batch is faulty** — the 34 x 27 mm boards with three outputs. Their U1
> footprint is mirrored: a Traco seated in its outline has input and output swapped and puts
> about 23V on every 5V output. Wiring U1 into one by hand is in
> [soldering.md](soldering.md#first-batch).

Replaces the XL4015 buck that feeds the pi from the printer's 24V. 34.0 x 19.0 mm, fits the
electronics bay (129 x 52.6 mm, 23 mm high) with room for the wire bends.

![board](board.png)

`pi-power-gerbers.zip` goes to a fab as-is — see [Ordering](#ordering). Edit in KiCad through
`pi-power.kicad_pcb`.

## Parts

The Traco is self-contained: internal input filter, no minimum load, no heatsink, short-circuit
protection, current limit, UVLO. Nothing else on this board exists to make it work.

- **U1** Traco [TSR 3-2450N](https://www.tracopower.com/int/model/tsr-3-2450n) — 6.5-36V in,
  5V ±2% out, 3A, SIP-3, **not isolated**. Its body goes inside the outline, pin row toward the
  board's top edge. Turned round it does not go in: D1 and C2 are in the way. The
  footprint is the [datasheet](https://www.tracopower.com/products/tsr3n.pdf)'s bottom view,
  mirrored
- **J1-J3** JST **XH**, 2.5 mm, 2 pole, vertical — B2B-XH-A on the board, XHP-2 housings and
  SXH-001T-P0.6 contacts on the cables. Latching, so nothing vibrates loose. **3 A per contact**,
  which is the Traco's whole output — there is no margin on the PI line. Crimped 22 AWG; you need
  the tool or ready-made pigtails. **Positive is the pin nearer the top edge** on all three. Only
  J1 is marked `+`; the other two sit the same way round, so that one mark reads for every
  connector. The shroud cutouts face the board's left — a plug only enters one way, and this is
  the way that lands a pre-crimped pigtail's red wire on the positive pin
- **D1** SS36, SMA — in series on the + line, so swapped input leads do nothing. Its 0.4V costs
  nothing off 24V. **There is no fuse**: the converter current-limits on its own output, and a
  short on the 24V branch is the PSU's to catch
- **C2** 10-100 µF / 16V radial, 6.3 mm, 2.5 mm pitch, **105 °C rated**, not 85 °C. The
  datasheet's 50 mVp-p ripple figure assumes an external 10 µF, and this one shares a sealed box
  with a converter running ~30 K hot
- **C3** 100nF 50V, 0805, on the 5V rail beside C2 — shunts the converter's 850 kHz switching
  noise, which C2's ESR makes it useless at. Nothing to do with stability
- 4x M2 **socket cap** on a 22 x 14 mm rectangle, 2.5 mm in from the top, bottom and left edges.
  Each has a 5.5 mm copper keepout, so no screw head reaches either plane. Pan heads are wider;
  use socket caps

Only D1 and C3 are surface mount, both on hand-solder footprints. The rest is through-hole.

## Nets

```
J1 +  ->  D1  ->  U1 pin 1
J1 -  ->  U1 pin 2, every '-' terminal       (ground plane, whole back)
U1 pin 3  ->  C2 +, C3, every '+' terminal   (5V plane, right of the front)
```

J2 feeds the pi, J3 the printer relay. The pi runs the enclosure fan off its own
5V, so the board carries about 1.5A of the Traco's 3A.

**One rail, no segregation.** A short on RELAY collapses PI — the converter current-limits and
the whole 5V side drops.

**Ground is common with the printer's.** The converter is not isolated and the pi is already tied
through USB, so this is a second tie. Deliberate, since `gpio21` needs the shared reference, but
it is a ground loop — keep the 24V feed and the USB lead apart.

No schematic, so no ERC — the netlist above was read back off the finished board. C2 and D1 can
be fitted the wrong way round; the JST connectors are keyed and U1 only goes in one way.

## Bring-up

- 24V in, nothing else connected — U1 pin 3 to pin 2 must read 5.0-5.1V
- check each output before anything is plugged in: the pin nearer the top edge reads 5V against
  the other. The pi has no reverse protection on GPIO pin 2
- hang the relay on J3, measure again
- then the pi

Feed the pi on GPIO pin 2 (+) and pin 6 (-), not micro-USB. The output is fixed, so there is no
headroom to dial out a cable drop the way the buck allowed — keep that lead short and thick.

Nothing bigger than 820 µF on the 5V side; that is the datasheet's capacitive load limit.

At 1.5A the Traco sheds about 0.75W. At its 41 K/W case-to-ambient that is ~30 K over the
enclosure, against a 110 °C case limit.

## Ordering

Upload `pi-power-gerbers.zip` to <https://cart.jlcpcb.com/quote>. It reads 34.0 x 19.0 mm,
2 layers. Everything else is default except:

- **1.6 mm**, **1 oz** outer copper, **HASL**. The trace widths assume 1 oz — at 0.5 oz they
  all need doubling
- **Remove order number.** The board carries no `JLCJLCJLCJLC` marker, so pick this at order
  time: "specify a location" needs a marker and there isn't one, so either accept their number
  somewhere on the front, or pay for "yes" to drop it

Nothing here is near a limit: narrowest trace 0.5 mm, smallest drill 0.8 mm (C2),
tightest annular ring 0.35 mm. The four M2 holes are non-plated and ship in their own
`-NPTH.drl`, so there is no way to mistake them for component holes.

### Assembly

`assembly/bom.csv` and `assembly/cpl.csv` cover all six parts. U1 is not in them — you own the
Traco, so it is the one thing left to solder.

- **PCBA Type must be `Standard`, not `Economic`.** Economic is surface-mount only; it would
  silently skip C2 and all three connectors and ship you a board with four empty footprints
- The `JLCPCB Part #` column is filled, so their picker matches on part number and never runs
  its substring search on `Comment`. Stock moves, though — if a part is gone, the specs that
  actually bind are in [Parts](#parts). For C2 that is **105 °C before anything else**: a
  Panasonic at 85 °C is the worse part here
- D1, C2 and the J1-J3 header are Extended parts, each carrying a one-off feeder fee

**Check their rendered preview before confirming.** JLC's 0 degrees is a property of the LCSC
part, not of the package, so the rotations in `cpl.csv` are KiCad's and may need an offset. C2
and J1-J3 are placed by the midpoint between their pins, where KiCad's own export gives pin 1. On
the finished board D1's cathode band faces **down**, toward the converter, and C2's `+` must match
the silkscreen. Anything else in the preview is wrong.

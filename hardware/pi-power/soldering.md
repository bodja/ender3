# Soldering the pipo

What each part is, how to tell it apart on the bench, and which way round it goes. Directions are
for the board seen from the front, text upright. Order codes are the ones printed on the bags.

## Surface-mount

Tiny, in tape strips. One of each per board.

- **C3** — 100nF capacitor, `KEM X7R0805 100N`. Tan or brown chip, no marking at all — leave it
  in its labelled tape until it is placed. **No polarity.**
- **D1** — Schottky diode, `SK 36A SMD`. The larger of the two, a black block with a band at one
  end. **Polarity matters:** band down, toward the Traco.

## Through-hole

- **C2** — 100µF 16V capacitor, `RAD FC 100/16`. The round can. One per board.
  **Polarity matters:** the stripe is minus, the long lead is plus. Plus goes in the left hole,
  nearer D1. Reversed, this is the part that fails badly.
- **J1-J3** — JST XH header, `JST XH2P ST`. White shrouded header, two pins out of the bottom.
  Three per board. **Orientation matters:** shroud cutouts face the board's left. Turned round the
  plug still fits, and plus and minus swap on the cable.
- **U1** — Traco TSR 3-2450N. The 3-pin block. One per board. **Orientation matters:** the body
  sits inside the white outline, pin row toward the board's top edge. Turned round it does not go
  in: D1 and C2 are in the way.

## For the cables

Not soldered to the board.

- `JST XH2P BU` — white plug housing, plastic only. Three per board.
- `JST XH1 CKS` — metal crimp contacts that go inside the housings. Six per board.

## Order

Shortest first, so each part stays pressed flat while the board lies face-down. C2 goes before
U1 although it is the taller: with C2 in place the Traco only fits the right way round.

1. C3, D1
2. J1-J3
3. C2
4. U1

On the through-hole parts, solder one pin, check the part sits flat and the right way round, then
solder the rest.

Then [bring-up](README.md#bring-up) before anything is plugged in.

## First batch

On the first fabricated boards (34 x 27 mm, three outputs) the three U1 holes are in mirrored
order, so the Traco cannot go straight in. Stick it upside down inside its outline, pins up, and
run three short insulated wires:

- pin 1 (+Vin) to the left hole, the square pad on the back
- pin 2 (ground) to the middle hole
- pin 3 (+Vout) to the right hole

Pin 1 is on the left when the Traco stands upright, pins down, with the pin row away from you.

The D2 and R1 pads along the bottom stay empty, and so does `5V SPARE`: the current board has
neither. On these boards D1's band faces up, toward the Traco.

Check the Traco on its own first: 24V on pin 1 and pin 2 must give 5.0-5.1V on pin 3.

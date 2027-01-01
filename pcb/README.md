# Boxes and hand wiring

Two boxes (Pi box and STM32 box) connect the bought modules, plus hand wiring at the hoverboard. Only
the [power latch](#power-latch) has been drawn as a board so far. This page lists what each must carry, taken from
[../docs/wiring.md](../docs/wiring.md), which wins if the two ever disagree.

Put each board's KiCad project in its own folder here (`pi-box/`, `stm32-box/`), and
export a PDF of the schematic next to it so it can be read without KiCad. Fabrication files go into
a dated zip under `<board>/fab/`.

RJ45 power pins are the same everywhere: +12 V on pins 5 and 7, ground on 4, 6 and 8.

## Power latch

One button switches the battery feed of both converters: tap for on, hold for off. Designed and
simulated, not built yet.

- Circuit: [power-latch/power_latch.pdf](power-latch/power_latch.pdf)
- How it works, the decisions and the open items:
  [power-latch/report/power_latch_report.pdf](power-latch/report/power_latch_report.pdf)
- KiCad project, assembly steps and connectors: [power-latch/](power-latch/README.md)

## Hoverboard end (no custom board)

Wiring: [§3](../docs/wiring.md#3-cables-between-the-boxes) and
[§8](../docs/wiring.md#8-hoverboard-mainboard-and-imu-node).

This is the hoverboard's original mainboard with parts wired to it by hand. Where the relay, the
transceivers and the Bluepill sit is still open
([§11](../docs/wiring.md#11-still-open)).

- Two RJ45 jacks glued to the mainboard on an insulating layer. Pins 1, 2, 4, 6, 8 joined jack to
  jack. LED and shield pins not connected.
- +12 V to pins 5 and 7 of each jack through its own fuse: 3 A (Pi jack), 1 A (STM32 jack). Never
  join the two jacks' +12 V.
- Pin 3 on the STM32 jack only: e-stop relay coil (5 V) to GND, flyback diode with its cathode on
  pin 3. Contact (COM, NO) to the mainboard's ON SWITCH connector. Pin 3 of the Pi jack stays open.
- Two TJA1050s (drive and IMU node), 120 Ω terminators removed, VCC from a small 12 V to 5 V
  converter.
- RXD and TXD of the drive's TJA1050 to mainboard MCU pins 61 (PB8) and 62 (PB9).
- Bluepill and MPU9250, once the IMU moves off the Blackpill.

## Pi box

Wiring: [§3](../docs/wiring.md#3-cables-between-the-boxes) and
[§5](../docs/wiring.md#5-raspberry-pi-5).

- One RJ45 jack. Pin 3 not connected. S1 and S2 to GND.
- 12 V to 5 V converter, 5 A continuous, set to 5.1 V, input from pins 5 and 7. Output to header pins
  2/4 and 6/9, 20 AWG or thicker.
- MCP2515 (3.3 V) on SPI0 (CE0, INT on GPIO25) and TJA1050 (5 V), with 2.2 kΩ / 3.3 kΩ divider from
  RXD to RXCAN. 120 Ω terminator fitted.
- Jack LEDs: green from +12 V through 2.2 kΩ, yellow from GPIO17 through 330 Ω.

## STM32 box

Wiring: [§6](../docs/wiring.md#6-body-controller-blackpill-stm32f411ceu6) and
[§7](../docs/wiring.md#7-lift).

- One RJ45 jack. S1 and S2 to GND. Small 12 V to 5 V converter from pins 5 and 7, feeding the
  Blackpill's 5V pin.
- MCP2515 (3.3 V) on SPI1 and TJA1050 (5 V), with the same RXD divider. INT to PB0 (the Zephyr build
  needs it). 120 Ω terminator fitted.
- Jack LEDs: green from +12 V through 2.2 kΩ, yellow from PA9 through 330 Ω.
- Relay drive: PB12 → 1 kΩ → NPN (or PC817) → P-MOSFET high side to RJ45 pin 3, with 10 kΩ
  pull-down on PB12 and 10 kΩ pull-up on the P-FET gate.
- E-stop button and two limit-switch inputs (NC to GND), each with 4.7 kΩ to 3.3 V and 100 nF to
  GND.
- Four low-side N-MOSFET outputs (red, amber, green, buzzer): 100 Ω gate resistor, 10 kΩ gate to
  ground, and a `V_LIGHT` jumper selecting 5 V or 12 V.
- Headers for the Cytron driver (PWM1/DIR1, PWM2/DIR2, GND) and both lift encoders.
- Access to USB (debug console, DFU) and SWD.

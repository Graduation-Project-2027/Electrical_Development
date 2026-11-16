# Custom boards

Three small boards connect the bought modules. None has been drawn yet; this page is the
requirement list for each, taken from [../docs/wiring.md](../docs/wiring.md).

Put each board's KiCad project in its own folder here (`hb-pcb/`, `pi-box/`, `stm32-box/`), and
export a PDF of the schematic next to it so it can be read without KiCad. Fabrication files go into
a dated zip under `<board>/fab/`.

## HB PCB (at the hoverboard mainboard)

Wiring: [§8](../docs/wiring.md#8-hoverboard-mainboard-and-the-hb-pcb).

- RJ45 jack, cable pinout as in [§3](../docs/wiring.md#3-cables-between-the-boxes).
- TJA1050 CAN transceiver with a 120 Ω terminator. CANH/CANL to RJ45 pins 1 and 2, VCC from
  pins 4 and 5.
- RXD and TXD wires to the mainboard MCU pins 61 (PB8) and 62 (PB9).
- E-stop relay (5 V signal relay), coil from RJ45 pin 3 to GND, flyback diode with its cathode on
  pin 3. Contact (COM, NO) to the mainboard's ON SWITCH connector.
- Ground: RJ45 pins 6, 7 and 8, joined to the mainboard's logic ground at one point.

## Pi box

Wiring: [§3](../docs/wiring.md#3-cables-between-the-boxes) and
[§5](../docs/wiring.md#5-raspberry-pi-5).

- Two RJ45 jacks wired pin to pin; pin 3 passes straight through without touching the Pi.
- 5 V converter output into pins 4 and 5 of each jack through a 0.75 A polyfuse.
- MCP2515 module on SPI0 (CE0, INT on GPIO25), its CAN pins tapped onto pins 1 and 2 with a short
  stub. No terminator.
- 3.3 V level shifting for the MCP2515's SO and INT outputs.
- Pi 5 power through header pins 2/4 and 6/9, 20 AWG or thicker.
- MPU9250 on I2C1, mounted flat, x forward.

## STM32 box

Wiring: [§6](../docs/wiring.md#6-body-controller-blackpill-stm32f411ceu6) and
[§7](../docs/wiring.md#7-lift).

- RJ45 jack; Blackpill powered from pins 4 and 5 through its 5V pin.
- MCP2515 module on SPI1 with its 120 Ω terminator fitted.
- Relay drive: PB12 → 1 kΩ → NPN (or PC817) → P-MOSFET high side to RJ45 pin 3, with 10 kΩ
  pull-down on PB12 and 10 kΩ pull-up on the P-FET gate.
- E-stop button and two limit-switch inputs (NC to GND), each with 4.7 kΩ to 3.3 V and 100 nF to
  GND.
- Four low-side N-MOSFET outputs (red, amber, green, buzzer): 100 Ω gate resistor, 10 kΩ gate to
  ground, and a `V_LIGHT` jumper selecting 5 V or 12 V.
- Headers for the Cytron driver (PWM1/DIR1, PWM2/DIR2, GND) and both lift encoders.
- Access to USB (debug console, DFU) and SWD.

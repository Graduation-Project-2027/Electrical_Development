# Design decisions

Why the design is the way it is. Add an entry when you make or change a decision: what, why, and
what it rules out. The full detail stays in [../docs/wiring.md](../docs/wiring.md).

| # | Decision | Why | Section |
|---|---|---|---|
| 1 | The e-stop relay switches the hoverboard's **ON SWITCH** connector, not the battery line | On the mainboard the battery feeds the motor bridges permanently, and the button only enables the gate-drive and MCU supply. A small signal relay switching about 1 mA kills the drive; no 40 A contactor is needed. Needs `POWER_SWITCH_EXTERNAL` in the firmware | [§8](../docs/wiring.md#8-hoverboard-mainboard-and-imu-node) |
| 2 | One RJ45 pinout for both inter-box cables: CAN, e-stop relay line, +12 V and GND | Cables are interchangeable. CAN has its own pair; the relay line is paired with GND so a crushed cable drops the relay; each power pair carries +12 V and its return, so the current loop is small. The cost: an accidental Ethernet plug puts 12 V on the port, so the jacks are labelled | [§3](../docs/wiring.md#3-cables-between-the-boxes) |
| 3 | The hoverboard end is the hub in the middle; the relay line runs only from the STM32 box to the relay there | Unplugging or cutting the STM32 cable opens the relay and stops the drive. Cutting the Pi cable silences the Pi, and BODY trips after 500 ms | [§3](../docs/wiring.md#3-cables-between-the-boxes) |
| 4 | 120 Ω terminators in the Pi box and the STM32 box, none at the hoverboard end | Those two are the ends of the bus; the hoverboard sits in the middle | [§4](../docs/wiring.md#4-can-bus) |
| 5 | Wide SJW and explicit bit timing on the Pi and the Blackpill | The hoverboard MCU has no crystal; its RC oscillator can be about 2 % off | [§4](../docs/wiring.md#4-can-bus) |
| 6 | Converters and fuses on the battery rated 58 to 60 V or more | A full 10S pack is 42 V and regenerative braking pushes it higher. LM2596 (40 V) and XL4005/XL4015 modules are out on the battery, and 32 V blade fuses can keep arcing. On the 12 V side they are fine | [§2](../docs/wiring.md#2-power) |
| 7 | XT90-S anti-spark loop key as the main disconnect | Built-in precharge resistor; the mainboard's bulk capacitors spark hard on a plain switch | [§2](../docs/wiring.md#2-power) |
| 8 | Single ground point at battery negative, thick wire | Keeps motor return current out of the thin CAN-cable grounds | [§2](../docs/wiring.md#2-power) |
| 9 | Relay drive: NPN (or PC817) into a P-MOSFET high side, with pull-down on PB12 and pull-up on the P-FET gate | A floating PB12 (reset, flashing, watchdog) leaves the relay open: fail safe | [§6](../docs/wiring.md#relay-drive-pb12) |
| 10 | E-stop button and limit switches wired normally closed to GND | A cut wire or loose connector reads as pressed or actuated | [§6](../docs/wiring.md#inputs) |
| 11 | Lights and buzzer on low-side N-MOSFETs with a jumpered `V_LIGHT` supply | Works with 5 V or 12 V lights and a common-anode tower light | [§6](../docs/wiring.md#lights-and-buzzer) |
| 12 | The lift's 12 V stays out of the RJ45 cables | An RJ45 contact is good for about 1.5 A | [§3](../docs/wiring.md#3-cables-between-the-boxes) |
| 13 | Pi 5 powered through the header, with `usb_max_current_enable=1` | Without USB-PD the Pi limits USB to 600 mA, too little for two lidar motors | [§2](../docs/wiring.md#2-power) |

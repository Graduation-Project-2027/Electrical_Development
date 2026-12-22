# Graduation Project 2027: Electrical Development

Electrical design for **LEVERAGE**, the E-JUST graduation project AMR (Autonomous Mobile Robot)
that transports warehouse racks: power distribution, the CAN bus, the e-stop chain, the lift
drive, the stack light and buzzer, and the pin-by-pin wiring of every controller.

The robot has not been powered up as a whole yet. On the bench, the hoverboard's CAN link, the
Pi's CAN adapter and both lidars have worked. Start with the bench checks in
[docs/wiring.md, section 10](docs/wiring.md#10-first-power-up-in-this-order).

## The robot at a glance

```text
36 V battery (10S) ─ 58 V fuse ─ XT90-S loop key ─┬─ hoverboard mainboard (drive, 2 hub motors)
                                                  ├─ 36 V → 12 V buck (logic, at the hoverboard)
                                                  └─ 36 V → 12 V buck (lift, 2 × RS775, at the STM32 box)

Pi box ══ RJ45 (CAN, 12 V) ══ hoverboard ══ RJ45 (CAN, 12 V, e-stop relay) ══ STM32 box
120 Ω                         no termination                                   120 Ω
```

| Controller | Board | Role |
|---|---|---|
| Robot computer | Raspberry Pi 5 (8 GB) | ROS 2, navigation, lidars, CAN over an MCP2515 |
| Body controller (BODY) | WeAct Blackpill STM32F411CEU6 | E-stop authority, lift, stack light, buzzer, NeoPixel bars, the IMU for now |
| Drive | Hoverboard mainboard, STM32F103RCT6 | Wheel motors over CAN |
| IMU node | Bluepill STM32F103C8T6 at the hoverboard end | MPU9250 and its orientation filter, once the IMU moves off the Blackpill |

## What is in this repository

| Path | Contents |
|---|---|
| [docs/wiring.md](docs/wiring.md) | **The wiring reference.** Power, cables, CAN, every controller's pinout, lift, mainboard and IMU node, safety chain, first power-up, open items |
| [bom/](bom/README.md) | Parts list derived from the wiring reference |
| [pcb/](pcb/README.md) | The two boxes (Pi box, STM32 box) and the hand wiring at the hoverboard: what each must carry, and where their design files go |
| [notes/measurements.md](notes/measurements.md) | Values to measure on the bench, and the firmware setting each one feeds |
| [notes/decisions.md](notes/decisions.md) | Why the design is the way it is, one entry per decision |
| [references/](references/README.md) | Board schematics and pinouts (hoverboard mainboard, Blackpill) |

## Related repositories

| Repository | What it holds for the electrical side |
|---|---|
| [Software_Development](https://github.com/Graduation-Project-2027/Software_Development) | Firmware for all four controllers. Every pin in `docs/wiring.md` is a `#define` there. CAN frames: [`hoverboard_can.dbc`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/Hoverboard_Firmware/docs/hoverboard_can.dbc). Software side of the hardware: [`hardware.md`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/RaspberryPi_ROS2/docs/hardware.md) |
| [AGV-Mechanical-Phase](https://github.com/Graduation-Project-2027/AGV-Mechanical-Phase) | Chassis, lift mechanism and mounting points for the boxes, motors and switches |

Task board: <https://salehnassar.github.io/agv-task-portal/>

## Working in this repository

- **A wire and its `#define` change together.** If you move a connection, update `docs/wiring.md`
  here and the matching pin definition in Software_Development in the same sitting, and say so in
  both commit messages. The pin definitions are listed in the table at the top of
  [docs/wiring.md](docs/wiring.md).
- **Write measurements down.** When you measure something on the bench, put the value, date and
  your name in [notes/measurements.md](notes/measurements.md). Most open items in the design wait
  on one of those numbers.
- **Keep the BOM in step.** A part added to or removed from the wiring goes into
  [bom/parts.csv](bom/parts.csv) too.
- **Large files.** The GitHub web upload limit is 25 MB per file. Export big schematics to PDF,
  and keep KiCad projects in the folders described in [pcb/README.md](pcb/README.md).

## Licence

MIT, see [LICENSE](LICENSE). The files in [references/](references/README.md) come from other
projects and keep their own terms.

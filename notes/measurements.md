# Bench measurements

Each row is a number the design is waiting for. Measure it, fill in **Measured**, **Date** and
**By**, then change the setting in the **Goes into** column (in
[Software_Development](https://github.com/Graduation-Project-2027/Software_Development)) and tick
the last column. Background for each item is in [../docs/wiring.md](../docs/wiring.md).

## Before power-up

| Item | Expect | Measured | Date | By | Goes into | Done |
|---|---|---|---|---|---|---|
| Crystal on the Pi box MCP2515 | 16.000 MHz (or 8.000) | | | | 8 MHz: `CAN_BITRATE 500000` in `Hoverboard_Firmware/Inc/config.h`, 500 kbit/s and 8 MHz in the Blackpill Tool, `--oscillator 8000000 --bitrate 500000` for `setup_pi_hardware.sh` ([§4](../docs/wiring.md#4-can-bus)) | ☐ |
| Crystal on the STM32 box MCP2515 | 16.000 MHz (or 8.000) | | | | as above. Every node (Pi, BODY, drive, IMU node) must end up on the same bitrate | ☐ |
| CAN_H to CAN_L, power off | about 60 Ω | | | | Wrong value: a terminator is missing or extra ([§4](../docs/wiring.md#4-can-bus)) | ☐ |
| +12 V (pins 5, 7) to GND on each RJ45 | no short | | | | ([§10](../docs/wiring.md#10-first-power-up-in-this-order) step 1) | ☐ |
| Pin 3 to pins 5 and 7 on the STM32 cable's jacks, power off | open | | | | A short here holds the e-stop relay closed ([§9](../docs/wiring.md#9-safety-chain)) | ☐ |
| Pin 3 on the Pi jack at the hoverboard end | not connected to anything | | | | ([§3](../docs/wiring.md#3-cables-between-the-boxes)) | ☐ |
| Pin 3 continuity, STM32 box jack to the e-stop relay | continuous | | | | ([§10](../docs/wiring.md#10-first-power-up-in-this-order) step 1) | ☐ |
| Hoverboard latch test: jumper off, board switches off within ~1 s | switches off | | | | If it stays on, note the board revision here and stop ([§10](../docs/wiring.md#10-first-power-up-in-this-order) step 3) | ☐ |

## Power

| Item | Expect | Measured | Date | By | Goes into | Done |
|---|---|---|---|---|---|---|
| Pi box 5 V current, Pi navigating, both lidars spinning | up to 4 A (estimate) | | | | Confirms the Pi box's 5 A converter and the 3 A fuse on the Pi jack ([§2](../docs/wiring.md#2-power)) | ☐ |
| Logic converter 12 V output current, everything running | about 3.4 A (estimate) | | | | Confirms the 5 A input fuse and the 1 A STM32 jack fuse ([§2](../docs/wiring.md#2-power)) | ☐ |
| Lift motor running current with a rack, left | unknown | | | | Sizes the 36 V → 12 V converter and its fuse; `LIFT_MAX_DUTY` ([§7](../docs/wiring.md#7-lift)) | ☐ |
| Lift motor running current with a rack, right | unknown | | | | as above | ☐ |
| Battery voltage at the pack vs. reported by the drive | | | | | `BAT_CALIB_REAL_VOLTAGE`, `BAT_CALIB_ADC` in `Hoverboard_Firmware/Inc/config.h` (now 3970 and 1492, set from one reading; read correctly at 40.4 V on the bench, check again at a low charge) | ☐ |
| `can_error_counter` in `/hoverboard/status` after the board is warm | stays flat | | | | If it climbs, drop every node to 500 kbit/s ([§4](../docs/wiring.md#4-can-bus)) | ☐ |

## Lift

Do these in the bring-up order of [§7](../docs/wiring.md#7-lift). Current firmware values are
placeholders.

| Item | Now | Measured | Date | By | Goes into | Done |
|---|---|---|---|---|---|---|
| Left motor direction on `lift jog 200` | up | | | | `LIFT_INVERT_LEFT` | ☐ |
| Right motor direction on `lift jog 200` | up | | | | `LIFT_INVERT_RIGHT` | ☐ |
| Left encoder counts up while rising | yes | | | | `LIFT_ENC_INVERT_LEFT` | ☐ |
| Right encoder counts up while rising | yes | | | | `LIFT_ENC_INVERT_RIGHT` | ☐ |
| Counts from home to the mechanical top | 20000 | | | | `LIFT_TRAVEL_COUNTS` (put slightly less) | ☐ |
| Table rise over that travel | 50 mm | | | | `LIFT_TRAVEL_MM`; `lift_height` in `mission_manager.yaml`; `lift_range` in `lift.urdf.xacro` | ☐ |
| Smallest duty that still turns the screws loaded | 150 | | | | `LIFT_MIN_DUTY` | ☐ |
| Duty limit while moving | 800 | | | | `LIFT_MAX_DUTY` | ☐ |

All `LIFT_*` settings are in `STM32_CANbus_Embedded/Blackpill_CAN_Software/include/config.h`.

## Drive geometry

| Item | Now | Measured | Date | By | Goes into | Done |
|---|---|---|---|---|---|---|
| Wheel radius | 0.0825 m | | | | `wheel_radius` in `amr_hardware/config/hardware.yaml`; `drive_wheel_radius` in `drivetrain.urdf.xacro` | ☐ |
| Wheel separation (contact to contact) | 0.55 m | | | | `wheel_separation` in `hardware.yaml`; `drive_wheel_separation` in `drivetrain.urdf.xacro` | ☐ |

## Choices still to make

| Choice | Firmware setting | Decided | Date | By |
|---|---|---|---|---|
| Lift driver: dual-channel (MDD10A-style) or single-channel | `LIFT_SINGLE_CHANNEL` (0 = dual) | | | |
| Limit switches: one bottom switch per side, or bottom and top | `LIFT_LIMITS` (`LIMITS_PER_SIDE` / `LIMITS_BOTTOM_TOP`) | | | |
| E-stop: software brake-then-cut only, or a second NC contact hardwired into RJ45 pin 3 | wiring only ([§9](../docs/wiring.md#9-safety-chain)) | | | |

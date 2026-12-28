# LEVERAGE AMR: electrical design and wiring

This is the wiring reference for the robot: power, the CAN bus, the e-stop chain, the lift, lights
and buzzer, and the pin-by-pin connections of the controllers. The pin numbers here are the ones
compiled into the firmware. If you move a wire, change the matching `#define` and this file
together.

The firmware lives in the
[Software_Development](https://github.com/Graduation-Project-2027/Software_Development) repository.
Paths in `code` below are relative to that repository's root unless a link says otherwise.

| Controller | Board | Firmware | Pins defined in |
|---|---|---|---|
| Robot computer | Raspberry Pi 5 (8 GB) | [`RaspberryPi_ROS2`](https://github.com/Graduation-Project-2027/Software_Development/tree/main/RaspberryPi_ROS2) | [`scripts/setup_pi_hardware.sh`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/RaspberryPi_ROS2/scripts/setup_pi_hardware.sh), [`amr_hardware/config/hardware.yaml`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/RaspberryPi_ROS2/src/amr_hardware/config/hardware.yaml) |
| Body controller (BODY) | WeAct Blackpill STM32F411CEU6 | [`STM32_CANbus_Embedded/Blackpill_CAN_Software`](https://github.com/Graduation-Project-2027/Software_Development/tree/main/STM32_CANbus_Embedded/Blackpill_CAN_Software) | [`include/config.h`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/STM32_CANbus_Embedded/Blackpill_CAN_Software/include/config.h) |
| Drive | Hoverboard mainboard, STM32F103RCT6 | [`Hoverboard_Firmware`](https://github.com/Graduation-Project-2027/Software_Development/tree/main/Hoverboard_Firmware) (`VARIANT_CAN`) | [`Inc/config.h`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/Hoverboard_Firmware/Inc/config.h), [`Inc/defines.h`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/Hoverboard_Firmware/Inc/defines.h) |
| IMU node | Bluepill STM32F103C8T6 | [`STM32_CANbus_Embedded/Bluepill_IMU_Node`](https://github.com/Graduation-Project-2027/Software_Development/tree/main/STM32_CANbus_Embedded/Bluepill_IMU_Node) (built, not yet run on a board) | [`include/config.h`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/STM32_CANbus_Embedded/Bluepill_IMU_Node/include/config.h) |

The Blackpill also has `Blackpill_Arduino` and `Blackpill_Zephyr` builds, and the Bluepill has
`Bluepill_Arduino`. They use the same pins as the builds in the table.

Most of this has not been powered up as a whole. What has worked on the bench so far: the
hoverboard's CAN link at 1 Mbit/s against a Blackpill with a 16 MHz MCP2515 (`hbtest`, `hbdrive`),
and both lidars publishing on the Pi. Section 10 lists what to check before trusting the rest, and
section 11 lists the decisions that are still open. Record what you measure in
[../notes/measurements.md](../notes/measurements.md).

## 1. Overview

```mermaid
flowchart LR
  BAT["Battery 10S<br/>30 to 42 V"] --> F0["Main fuse 40 A<br/>58 V DC"] --> KEY["XT90-S<br/>loop key"]
  KEY --> MB["Hoverboard<br/>mainboard"]
  KEY --> LC["Logic converter<br/>36 to 12 V"]
  KEY --> LFC["Lift converter<br/>36 to 12 V"]
  KEY --> CHG["Charge port"]
  LC -->|"12 V"| HUB["Hoverboard end<br/>2 RJ45 jacks, no terminator"]
  PI["Pi box<br/>Pi 5, 2 lidars<br/>120 Ω"] <-->|"RJ45: CAN, 12 V"| HUB
  HUB <-->|"RJ45: CAN, 12 V, relay"| BODY["STM32 box<br/>Blackpill, lights<br/>120 Ω"]
  HUB -->|"relay contact"| MB
  HUB --- IMU["IMU node<br/>Bluepill, MPU9250"]
  BODY -->|"PWM, DIR"| CY["Cytron"]
  LFC -->|"12 V"| CY --> M["2 × RS775<br/>lift motors"]
```

"Hoverboard end" in this file means the hoverboard's original mainboard and the parts wired to it.
There is no custom board there. (Older notes called it "HB PCB".) Its two RJ45 jacks are glued on
and wired by hand. The relay, both TJA1050s and the Bluepill belong to this end electrically. Where
each of them physically sits is not recorded yet, see section 11.

The hoverboard end sits roughly in the middle of the robot and in the middle of the CAN bus. The Pi
box and the STM32 box are the two ends, so those two carry the 120 Ω terminators and the hoverboard
end does not.

The hoverboard end is also the power hub. The logic converter there makes 12 V, and both cables carry
that 12 V out to the boxes, where a small converter makes the 5 V each box needs. The lift has its
own converter, so a stalled lift motor cannot drag down the rail the Pi runs on.

## 2. Power

### Battery and main feed

The pack is a 10S lithium-ion hoverboard battery: 42 V full, 36 V nominal, and the hoverboard
firmware stops driving at 33.7 V (`BAT_DEAD`). The BMS cuts off lower, around 30 V, so every
converter on the battery has to keep working from 30 V to 42 V, plus a margin for braking.

- Put the main fuse within a few centimetres of the battery positive. Use a fuse rated for at least
  58 V DC (MIDI or ANL style). Ordinary automotive blade fuses are rated 32 V and can keep arcing
  at 42 V. 40 A suits the stock firmware limits (`I_DC_MAX` 17 A per motor, 34 A for both). With both
  converters also at their limit the total can touch 42 A for a moment, which the fuse rides through.
- Wire the main feed (battery, fuse, loop key, branch point) in 10 AWG (about 5.3 mm²) or thicker, so the
  40 A fuse protects it.
- Fit each converter's input fuse where its wire leaves the main feed, not at the converter.
  Otherwise the thin wire in between is protected by the 40 A fuse only, and a short burns it.
- For the main disconnect I'd use an XT90-S anti-spark connector as a pull-out loop key. The
  mainboard's bulk capacitors charge with a hard spark on a plain switch, and the XT90-S has the
  precharge resistor built in.
- Do not pull the disconnect while the robot is moving. The motors regenerate into the bus when
  they brake, and with the battery gone the voltage has nowhere to go.

### Converters

```mermaid
flowchart TD
  BAT["Battery +, 30 to 42 V"] --> F0["40 A fuse"] --> KEY["XT90-S"]
  KEY --> MB["Hoverboard mainboard"]
  KEY --> F1["5 A fuse"] --> LC["Logic converter<br/>15 A module, 12.0 V"]
  KEY --> F2["15 A fuse"] --> LFC["Lift converter<br/>15 A module, 12.0 V<br/>at the STM32 box"]
  LFC --> CY["Cytron, 2 × RS775"]
  LC --> FP["3 A fuse"] -->|"Pi cable, pins 5, 7"| PB["Pi box: 12 to 5 V, 5 A<br/>set to 5.1 V"]
  PB --> PI5["Pi 5 + 2 lidars<br/>up to 4 A at 5 V"]
  LC --> FS["1 A fuse"] -->|"STM32 cable, pins 5, 7"| SB["STM32 box: 12 to 5 V, small"]
  SB --> BL["Blackpill, MCP2515,<br/>TJA1050, relay drive"]
  FS -.->|"12 V, V_LIGHT jumper"| LT["Stack light, buzzer<br/>under 0.5 A"]
  LC --> HB5["Hoverboard end: 12 to 5 V, small"]
  HB5 --> HBL["2 × TJA1050, Bluepill,<br/>MPU9250"]
```

Two converters run from the battery, and every box makes its own 5 V from 12 V.

| Converter | Module | Input | Output | Feeds | Input fuse (58 V rated on the battery side) |
|---|---|---|---|---|---|
| Logic | 15 A adjustable, 10–55 V in | battery | 12.0 V | hoverboard end, then both RJ45 cables | 5 A |
| Lift | 15 A adjustable, 10–55 V in | battery | 12.0 V | Cytron driver and the two RS775 motors | 15 A |
| Pi box | 12 V to 5 V, 5 A continuous | 12 V from RJ45 | 5.1 V | Pi 5 and both lidars | 3 A blade fuse is fine at 12 V |
| STM32 box | small 12 V to 5 V (MP1584, mini-360) | 12 V from RJ45 | 5.0 V | Blackpill, MCP2515, TJA1050, relay drive, and the relay coil at the hoverboard end through pin 3 | 1 A at the STM32 jack |
| Hoverboard end | small 12 V to 5 V | 12 V | 5.0 V | both TJA1050s, Bluepill and IMU | none planned yet, see section 11 |

Notes on the modules I could find locally:

- The 15 A adjustable module (10–55 V in, 1–36 V out) is the one to buy, twice. Its input range
  covers the whole battery curve. Set the output to 12.0 V with no load before connecting
  anything, then put a drop of glue or nail varnish on the trimmer, because vibration turns it.
- The 30 A fixed 12 V module is rated for 36–60 V in. The pack spends roughly the second half of its discharge below
  36 V, so expect it to drop out halfway through a run. Only use it if you test it on a bench
  supply at 31 V and it still regulates.
- The LM2596HVS (60 V in, 3 A on paper, about 2 A in practice without a heatsink) is too small
  for the logic rail, but it works as the 12 V to 5 V converter in the STM32 box or at the hoverboard end
  if you have one spare.
- With 12 V input, the usual 5 A modules (XL4005, XL4015, the sealed "12 V to 5 V 5 A" car
  converters) are all usable for the Pi box. The input voltage limit that ruled them out on the
  battery does not apply any more. Pick one rated 5 A continuous, not 5 A peak, and give an open
  module a heatsink.

The Pi 5 wants 5.1 V at up to 5 A. Feed it through header pins 2 and 4 (5 V) and 6 and 9 (GND),
with 20 AWG or thicker and as short as the box allows. Powered this way it cannot negotiate USB-PD,
so it limits its USB ports to 600 mA in total, which is not enough for two lidar motors.
`setup_pi_hardware.sh` writes `usb_max_current_enable=1` to lift that limit.

### Why the lift has its own converter, at the lift

A 775 motor at stall pulls tens of amps, and there are two. If the lift shared the logic
converter, a stall would push that converter into current limit, the 12 V rail would sag, and the
Pi would brown out with it. With two converters the worst a stall can do is shut down the lift
converter, and the lift firmware already stops when an encoder stops moving.

The lift converter goes in or next to the STM32 box, close to the Cytron, and gets its battery
feed over its own pair of wires (1.5 mm² or thicker) with its own fuse. That keeps the heavy motor
current in a short loop between the converter and the driver. If the converter sat at the hoverboard end
instead, part of the motor's return current would come back through the thin ground wires of the
RJ45 cable, which is parallel to the heavy ground. Its input current from the battery is about a
third of the motor current, because of the 36 V to 12 V ratio.

### Ground

```mermaid
flowchart LR
  BN["Battery −"] ==> STAR["Ground point<br/>near the mainboard"]
  STAR ==> MBG["Mainboard"]
  STAR ==> LCG["Logic converter −"]
  STAR ==>|"1.5 mm² or thicker"| LFG["Lift converter −"]
  LFG ==> CYG["Cytron power −"]
  STAR --- HG["Ground of the 2 jacks"]
  HG ---|"RJ45 4, 6, 8"| PG["Pi box ground"]
  HG ---|"RJ45 4, 6, 8"| BG["STM32 box ground"]
```

There is one ground: battery negative. The hoverboard's logic ground is battery negative too. Bring
the two converter grounds and the battery negative together at one distribution point near the
mainboard, with thick wire, and run the lift converter's ground back to that point in thick wire too.

The thin grounds are parallel paths, and some of the heavy current does use them:

- The STM32 box is grounded twice: through RJ45 pins 4, 6 and 8, and through the Cytron's logic
  ground to the lift converter's thick wire. With 1 m of 1.5 mm² (about 12 mΩ) against the cable
  (about 40 mΩ with contacts), a fifth of the lift converter's input return, up to 1.5 A of 6.7 A,
  comes back through the three RJ45 pins. That is within their rating. If the thick wire comes loose, all
  6.7 A goes through them, 2.2 A per contact, and no fuse sees it. Use a crimped ring terminal, and
  2.5 mm² or thicker if you can.
- The wire from the jacks' ground to the mainboard's logic ground pad is parallel to the mainboard's
  own battery negative lead, which carries up to 34 A. Keep that lead short and thick. If it comes
  loose, the drive current returns through the thin wire and burns it.

### Current budget (estimates, measure yours)

| Load | At 5 V | At 12 V, on the cable |
|---|---|---|
| Pi 5 under navigation load | 2 to 3 A | |
| 2 × RPLidar A1M8 | about 1 A, more while the motors spin up | |
| Pi box total | up to 4 A | about 2 A |
| STM32 box: Blackpill, MCP2515, TJA1050, relay coil (about 70 mA, through pin 3) | 0.22 A | 0.1 A |
| Lights and buzzer, run from 12 V | | up to 0.5 A |
| NeoPixel bars, 72 pixels, own 5 V converter | up to 1.5 A (firmware cap) | about 0.7 A |
| Hoverboard end: 2 × TJA1050, Bluepill, IMU | 0.15 A | 0.1 A |
| Logic converter total | | about 3.4 A (2.7 A without the NeoPixel bars), so about 1.3 A from the battery at 36 V and 1.5 A at 30 V |

The 5 A input fuse on the logic converter covers this with room for start-up surges. Watch the
1 A fuse on the STM32 jack, though: the STM32 box, the stack light and the NeoPixel converter add up
to about 1.3 A if all three hang on that cable. Feed the NeoPixel converter from the logic converter
at the hoverboard end through a fuse of its own (2 A), not from the STM32 cable.

## 3. Cables between the boxes

Both links are straight-through patch cables (T568B at both ends) with the same pinout, so they are
interchangeable. You have Cat 6: check it is pure copper and not CCA (copper-clad aluminium).
Scrape one conductor with a knife; if it shows silver under the copper colour, it is CCA, which
has about 1.6 times the resistance and cracks at crimps. Stranded patch cable survives
vibration better than solid installation cable. Use plugs made for Cat 6, since its conductors are
thicker.

| RJ45 pin | T568B colour | Signal | Notes |
|---|---|---|---|
| 1 | white/orange | CAN_H | twisted with pin 2 |
| 2 | orange | CAN_L | |
| 3 | white/green | ESTOP_RELAY | 5 V while the drive may be powered, 0 V = stop. Twisted with pin 6 |
| 6 | green | GND | relay return |
| 5 | white/blue | +12 V | twisted with pin 4 |
| 4 | blue | GND | return for pin 5 |
| 7 | white/brown | +12 V | twisted with pin 8 |
| 8 | brown | GND | return for pin 7 |

Why this layout:

- CAN gets its own twisted pair.
- The relay line shares a pair with ground. If that pair is crushed and shorts, the relay drops
  out, which is the safe direction. A short from pin 3 to one of the +12 V wires is the unsafe
  direction, see section 9.
- Each power pair carries +12 V out on one wire and the return on the other, so the current loop
  is as small as the cable allows and radiates little. The cost: if someone plugs one of these
  cables into an Ethernet port, 12 V lands across a winding of the port's transformer. Gigabit
  ports use all four pairs, so the fuse blows and the port can be damaged first. Label every jack
  "12 V, not Ethernet" and use a cable colour you don't use for networking. The Pi's own Ethernet
  jack is right there.
- Pin 6 is also ground, tied to pins 4 and 8 at both ends, so it shares a little return current.
  That moves the relay line's reference by millivolts, which does not matter against a 5 V
  signal.
- Sending 12 V instead of 5 V cuts the current by more than half. The Pi cable carries about 2 A,
  so 1 A on each of the two +12 V contacts, against a rating of about 1.5 A. If one of the two contacts
  or wires fails, the other carries the full 2 A and nothing reports it, so check both for continuity. The voltage lost in a metre of cable is
  around 0.2 V, which the box converter does not notice.
- The lift's power does not go through these cables.

At the hoverboard end the two jacks are wired pin to pin on pins 1, 2, 4, 6 and 8. Pin 3 is not connected on
the Pi jack: the Pi does not use it, and a damaged Pi cable could short 12 V onto it and hold the
drive relay on. Pins 5 and 7 (+12 V)
are not joined between the jacks: each jack gets its 12 V from the logic converter through its own
fuse, 3 A for the Pi jack and 1 A for the STM32 jack, with pins 5 and 7 of that jack tied together
after the fuse (a blade fuse for the Pi jack; for the STM32 jack a polyfuse is fine too). A 3 A polyfuse only
trips at around 5 to 6 A, which would be close to 3 A per contact. If the two jacks' +12 V were joined,
a short in one cable would bypass the other jack's fuse. The drive's
TJA1050 and the IMU node's TJA1050 tap pins 1 and 2 with short wires (under 30 cm). Pin 3 comes in from the
STM32 box and goes to the relay coil. In the Pi box, pin 3 is not connected.

```mermaid
flowchart LR
  subgraph JP["Jack to the Pi box"]
    P12["1, 2: CAN"]
    P3["3: not connected"]
    P57["5, 7: +12 V"]
    P468["4, 6, 8: GND"]
  end
  subgraph JS["Jack to the STM32 box"]
    S12["1, 2: CAN"]
    S3["3: ESTOP_RELAY"]
    S57["5, 7: +12 V"]
    S468["4, 6, 8: GND"]
  end
  P12 --- S12
  P12 --- TD["Drive TJA1050"]
  P12 --- TI["IMU TJA1050"]
  S3 --> RC["Relay coil +"]
  LC["Logic converter 12 V"] --> FA["3 A fuse"] --> P57
  LC --> FB["1 A fuse"] --> S57
  P468 --- S468
  S468 --- G["Hoverboard end ground"]
```

### Jack part and its LEDs

All four jacks are Amphenol RJHSE-5381: shielded, no magnetics, a green LED on the right (pins 9, 10)
and a yellow one on the left (pins 11, 12), seen looking into the opening. The polarity below comes
from the library symbol: check it on a real jack with a multimeter's diode mode before ordering.

| Pin | Hoverboard end jacks | Pi box, STM32 box |
|---|---|---|
| 9 (green -) | not connected | GND |
| 10 (green +) | not connected | pins 5 and 7 through 2.2 kΩ |
| 11 (yellow -) | not connected | GND |
| 12 (yellow +) | not connected | the controller's own pin through 330 Ω: Pi GPIO17 (header pin 11), Blackpill PA9 |
| S1, S2 (shield) | not connected | GND |

The cables are unshielded, so S1 and S2 only ground the metal shell of the box jack. The two jacks at
the hoverboard end are glued to the mainboard and wired by hand, with S1 and S2 left open. Put an insulating layer under the glued
jacks: their metal shells must not touch the mainboard, which carries up to 42 V.

The LEDs are used in the two boxes only. Green means 12 V reaches the box. Yellow blinks while that box's controller receives CAN frames and goes
dark after 500 ms without any. Never drive an LED from CAN_H, CAN_L or a transceiver's RXD.

- Green off: no 12 V at the box. Check that jack's fuse at the hoverboard end, then the cable's power wires.
- Green on, yellow off: no CAN. Check pins 1 and 2, the terminators, the firmware.

If you ever add a third box, give it its own jack at the hoverboard end only if the cable is short (under
30 cm, because that end is in the middle of the bus and this becomes a stub). Otherwise put two
jacks in the new box and chain through it.

## 4. CAN bus

```mermaid
flowchart LR
  PI["Pi box<br/>MCP2515 16 MHz + TJA1050<br/>120 Ω fitted"]
  subgraph HUB["Hoverboard end, no terminator"]
    TD["Drive TJA1050<br/>to F103RC pins 61, 62"]
    TI["IMU TJA1050<br/>to Bluepill PB8, PB9"]
  end
  B["STM32 box<br/>MCP2515 16 MHz + TJA1050<br/>120 Ω fitted"]
  PI ===|"Cat 6, pins 1, 2"| HUB
  HUB ===|"Cat 6, pins 1, 2"| B
```

| Node | Controller | Transceiver | Terminator |
|---|---|---|---|
| Pi box | MCP2515 on SPI0 | TJA1050 | 120 Ω fitted |
| Hoverboard end, drive | bxCAN inside the STM32F103RC | TJA1050 | removed |
| Hoverboard end, IMU node | bxCAN inside the STM32F103C8 | TJA1050 | removed |
| STM32 box | MCP2515 on SPI1 | TJA1050 | 120 Ω fitted |

Most TJA1050 modules have the 120 Ω resistor soldered on (often marked R2 or 121). Remove it from
both modules at the hoverboard end. With the power off, a multimeter across CAN_H and CAN_L should read
about 60 Ω. 40 Ω means a third terminator is still fitted.

Bitrate depends on the crystal on your MCP2515 boards. Both of yours have 16 MHz crystals fitted,
which gives the project default of 1 Mbit/s. If one ever goes back to 8 MHz:

| Crystal | Bitrate | What to set |
|---|---|---|
| 16.000 MHz | 1 Mbit/s (project default) | nothing |
| 8.000 MHz | 500 kbit/s at most | `CAN_BITRATE 500000` in `Hoverboard_Firmware/Inc/config.h`; 500 kbit/s and 8 MHz in the Blackpill Tool (Zephyr build: `osc-freq` in `zephyr/app.overlay`, and `CAN_BITRATE` in its `platformio.ini`); `--oscillator 8000000 --bitrate 500000` for the Pi script; and `CAN_BITRATE=500000` in the IMU node's `platformio.ini` |

All nodes must use the same bitrate.

The hoverboard board has no crystal. It runs from an internal RC oscillator that can be up to
about 2 % off, so the other nodes are set up to resynchronise generously (a wide SJW). The Linux
default is too tight for this, which is why `setup_pi_hardware.sh` sets the bit timing explicitly
instead of only a bitrate. If the `can_error_counter` in `/hoverboard/status` climbs once the board
is warm, drop every node to 500 kbit/s.

Frames are listed in
[`Hoverboard_Firmware/docs/hoverboard_can.dbc`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/Hoverboard_Firmware/docs/hoverboard_can.dbc).
The IMU frames (0x2A0 to 0x2A3) and the IMU command (0x2A8) are in the DBC too.

| ID | From → to | Content |
|---|---|---|
| 0x010 | Pi or BODY → all | e-stop: 1 latch, 0 release |
| 0x011 | BODY → Pi | e-stop state, relay, button, cause |
| 0x020 | Pi → BODY, lights node | stack light mode, buzzer; mission phase, flags and Pi health for the NeoPixel bars |
| 0x021 | Pi → BODY | lift command and target height |
| 0x022 | BODY → Pi | lift state, height, left/right difference, fault |
| 0x201 | Pi → drive | wheel speeds, 50 Hz |
| 0x181, 0x281, 0x381 | drive → Pi | odometry ticks, speed and current, battery and status |
| 0x2A0 to 0x2A3 | IMU → Pi | orientation, angular rate, acceleration at 100 Hz, magnetometer at 20 Hz (section 8) |
| 0x2A8 | Pi → IMU sender | measure the gyro bias again, start a magnetometer calibration |

Lower IDs win arbitration. The IMU IDs are higher than the drive command (0x201) and the
odometry and motion frames (0x181, 0x281), so they lose every contest against them. CAN does not
interrupt a frame that has already started, so at worst a drive frame waits for one IMU frame to
finish, about 0.13 ms. The 10 Hz drive status (0x381) is the only drive frame the IMU outranks.

Bus load at 1 Mbit/s is about 2 % without the IMU and about 6 % with it at 100 Hz. That is far
from congested. CAN starts to get uncomfortable for latency somewhere past 50 %.

## 5. Raspberry Pi 5

```mermaid
flowchart LR
  J["RJ45 from hoverboard end"] -->|"5, 7: 12 V"| BK["12 to 5 V, 5 A<br/>5.1 V"]
  BK -->|"header 2, 4 and 6, 9"| PI5["Pi 5"]
  J <-->|"1, 2: CAN"| T["TJA1050<br/>120 Ω"]
  T <--> MCP["MCP2515<br/>16 MHz"]
  MCP <-->|"SPI0: pins 19, 21, 23, 24<br/>INT: pin 22, GPIO25"| PI5
  PI5 -->|"USB"| LF["/dev/lidar_front"]
  PI5 -->|"USB"| LR["/dev/lidar_rear"]
```

| Header pin | GPIO | Connects to |
|---|---|---|
| 2, 4 | 5 V | Pi box 5 V converter output |
| 6, 9 | GND | converter ground |
| 19 | GPIO10 (MOSI) | MCP2515 SI |
| 21 | GPIO9 (MISO) | MCP2515 SO |
| 23 | GPIO11 (SCLK) | MCP2515 SCK |
| 24 | GPIO8 (CE0) | MCP2515 CS |
| 22 | GPIO25 | MCP2515 INT |
| 1 or 17 | 3.3 V | MCP2515 VDD (not the TJA1050, which needs 5 V) |
| 11 | GPIO17 | RJ45 yellow LED (pin 12) through 330 Ω |
| 20 | GND | MCP2515 module GND |
| USB 2 (black) | | front lidar, rear lidar (CP2102 adapter boards) |

The Pi's GPIO is 3.3 V and not 5 V tolerant, so SO and INT have to arrive at 3.3 V. In both boxes the
MCP2515 runs from 3.3 V and only the TJA1050 from 5 V (the cut-trace mod on the common blue
module). That leaves one 5 V signal: the TJA1050's RXD output drives up to about 5 V into the
MCP2515's RXCAN pin, whose limit is VDD + 1 V, 4.3 V at 3.3 V. That line, and only that line, has a
divider: 2.2 kΩ in series, 3.3 kΩ to ground, so 5 V × 3.3 / 5.5 = 3.0 V. The TJA1050's TXD input accepts 3.3 V
logic (2.0 V minimum high), and a 16 MHz crystal is within the MCP2515's limit at 3.3 V.

The IMU used to sit on the Pi's I2C bus (pins 1, 3, 5, 14). It moves to the IMU node at the
hoverboard end, which puts it near the middle of the robot and away from the Pi's own converter. Pins 3 and 5
stay free for anything else on I2C.

Run once on the Pi, then reboot:

```bash
sudo bash RaspberryPi_ROS2/scripts/setup_pi_hardware.sh          # 16 MHz crystal, 1 Mbit/s, INT on GPIO25
```

### Lidars

The lidars stay on USB. Their adapter boards are USB to serial at 115200 baud, so the link itself
is slow and robust. What fails is long, loose cables. Run a USB cable no longer than about 1.5 m
to each, tie it down near both ends so the plugs cannot work loose, and keep it away from the
motor phase wires. If one lidar has to be further away than that, a powered USB hub inside the Pi
box does not help. Move the Pi box or the lidar instead.

The ports do not matter. `setup_pi_hardware.sh` installs a udev rule that reads each lidar's
serial number and names it `/dev/lidar_front` or `/dev/lidar_rear`, so you can plug them into any
USB port. To register a replacement head:

```bash
lidar-id --show                                              # lists ports, serials and roles
sudo bash RaspberryPi_ROS2/scripts/setup_pi_hardware.sh --lidar <serial> front
```

## 6. Body controller (Blackpill STM32F411CEU6)

```mermaid
flowchart LR
  J["RJ45 from hoverboard end"] -->|"5, 7: 12 V"| BK["12 to 5 V"]
  BK -->|"5V pin"| BP["Blackpill F411"]
  J <-->|"1, 2: CAN"| T["TJA1050<br/>120 Ω"]
  T <--> MCP["MCP2515"]
  MCP <-->|"SPI1: PA4 to PA7"| BP
  BP -->|"PB12"| RD["Relay driver<br/>NPN + P-FET"]
  RD -->|"pin 3"| J
  ES["E-stop button, NC"] -->|"PB13"| BP
  BP -->|"PB14, PB15, PA1, PB5"| LT["MOSFETs: red, amber,<br/>green, buzzer"]
  IMU["MPU9250, for now"] <-->|"I2C3: PA8 SCL, PB4 SDA"| BP
  J -.->|"12 V, V_LIGHT"| LT
  BP -->|"PA2, PA3 PWM<br/>PB8, PB9 DIR"| CY["Cytron"]
  EN["2 encoders"] -->|"PB6, PB7<br/>PA15, PB3"| BP
  LS["2 limit switches, NC"] -->|"PB10, PB1"| BP
```

Power the board through its 5V pin from the STM32 box's small 12 V to 5 V converter, which takes
its input from RJ45 pins 5 and 7 (+12 V, returning on 4 and 8). The 3V3 pin is an output of the small on-board regulator. It runs
the MCP2515 (about 10 mA) and the IMU, and the encoders if they work at 3.3 V, and not much else.

The MCP2515 is wired as in the Pi box (section 5): MCP2515 on the Blackpill's 3V3 pin, TJA1050 on
5 V, and the 2.2 kΩ / 3.3 kΩ divider on RXD to RXCAN. Don't run the MCP2515 from 5 V as the module
is sold: it then wants 0.7 × VDD = 3.5 V for a high on SCK, SI and CS, and the Blackpill gives 3.3 V.

| Pin | Direction | Signal | Connects to |
|---|---|---|---|
| PA4 | out | CAN CS | MCP2515 CS |
| PA5 | out | SPI1 SCK | MCP2515 SCK |
| PA6 | in | SPI1 MISO | MCP2515 SO |
| PA7 | out | SPI1 MOSI | MCP2515 SI |
| PB0 | in | CAN INT | MCP2515 INT. Wire it: the Zephyr build needs it (the Arduino and FreeRTOS builds poll and ignore it) |
| PB12 | out | ESTOP_RELAY drive | high-side switch to RJ45 pin 3. HIGH = drive powered |
| PA9 | out | CAN activity LED | RJ45 yellow LED (pin 12) through 330 Ω |
| PB13 | in | e-stop button | NC contact to GND. Open = pressed |
| PB14 | out | red light | low-side MOSFET gate |
| PB15 | out | amber light | low-side MOSFET gate |
| PA1 | out | green light | low-side MOSFET gate. Was PA8 |
| PB5 | out | buzzer | low-side MOSFET gate |
| PA2 | out | lift PWM, left | Cytron PWM1 (TIM9 CH1, 20 kHz) |
| PA3 | out | lift PWM, right | Cytron PWM2 (TIM9 CH2) |
| PB8 | out | lift direction, left | Cytron DIR1 |
| PB9 | out | lift direction, right | Cytron DIR2 |
| PB6 | in | left encoder A | TIM4 CH1 |
| PB7 | in | left encoder B | TIM4 CH2 |
| PA15 | in | right encoder A | TIM2 CH1 |
| PB3 | in | right encoder B | TIM2 CH2 |
| PB10 | in | limit switch A | NC contact to GND. Open = actuated |
| PB1 | in | limit switch B | NC contact to GND. Open = actuated |
| PA8 | I2C3 SCL | IMU, for now | MPU9250 SCL |
| PB4 | I2C3 SDA | IMU, for now | MPU9250 SDA. VCC to 3V3, AD0 to GND |
| PA10 | out | NeoPixel data | 74AHCT125 input. Only if the light bars hang on this board |
| PC13 | out | status LED | on the board |
| PA11, PA12 | | USB | debug console, DFU uploads |
| PA13, PA14 | | SWD | ST-Link |

No pins are free if the light bars go on this board, because PA10 is then their data line. Leave PA0
(the KEY button) and PB2 (BOOT1) alone.

The IMU sits on this board until the IMU node exists. PA8 and PB4 are the only hardware I2C pair
left on the F411: the other pairs share pins with the lift encoders, the lift direction outputs and
limit switch A. When the IMU moves to its own node, PB4 and PA8 come free again (a bumper strip
could use one), and the green light can stay on PA1.

### Relay drive (PB12)

```mermaid
flowchart LR
  PB12["PB12"] -->|"1 kΩ"| Q1["NPN base<br/>or PC817 LED"]
  PB12 -->|"10 kΩ pull-down"| G1["GND"]
  Q1 -->|"collector pulls gate low"| PG["P-FET gate"]
  V5["+5 V"] -->|"10 kΩ pull-up"| PG
  V5 --> PS["P-FET source"]
  PS -.-> PD["P-FET drain"]
  PD -->|"RJ45 pin 3"| COIL["Relay coil at the<br/>hoverboard end"]
```

PB12 cannot source a relay coil, and a 3.3 V pin cannot switch a 5 V high-side transistor off by
itself. Use two stages: PB12 through 1 kΩ to an NPN (or the PC817 you used on the ROV power PCB),
which pulls down the gate of a P-MOSFET whose source is on the box's +5 V and whose drain goes to
RJ45 pin 3. Add 10 kΩ from PB12 to GND and 10 kΩ from the P-FET gate to +5 V.

Those two resistors are what make the circuit fail safe. While the Blackpill is in reset, being
flashed, or has been reset by its watchdog, PB12 floats. The pull-down keeps the NPN off, the
pull-up keeps the P-FET off, and the relay opens.

### Inputs

The e-stop button and both limit switches are wired normally closed to ground, so a cut wire or a
loose connector reads the same as "pressed". The internal pull-ups (about 40 kΩ) are enough on the
bench. On the robot, next to PWM wiring, add 4.7 kΩ to 3.3 V and 100 nF to ground at each of these
pins.

### Lights and buzzer

Each output drives a logic-level N-MOSFET (AO3400, IRLZ44N, or 2N7000 for a small LED): 100 Ω into
the gate, 10 kΩ from gate to ground, source to ground, drain to the load's negative lead. The
load's positive lead goes to a `V_LIGHT` terminal that you jumper to the box's 5 V or to the 12 V
from the RJ45 cable, depending on the light you buy. 12 V stack lights are the common kind, and
running them from 12 V keeps their current off the small 5 V converter. Stay under 0.5 A in total
so the cable stays within the 1 A fuse. A common-anode tower light matches this directly. Put a
diode across a magnetic buzzer.

| What you see | Meaning |
|---|---|
| green blinking slowly | BODY alive, no Pi yet |
| green | idle |
| green with amber blinking | moving |
| amber | paused, or held by fleet traffic |
| red | fault (drive error, lift fault, failed task) |
| red blinking, three beeps | e-stop latched |

Type `lamptest` in the Blackpill console to switch everything on for three seconds.

### NeoPixel light bars

Nine WS2812B modules of 8 pixels, 72 pixels in all: two in series on each corner of the body
(front-left, front-right, rear-left, rear-right), and one system bar inside, where you can see it
while working on the robot. They hang on one data line,
driven by either the Blackpill (PA10) or the Bluepill (PA7). The Blackpill builds them in by
default. On the Bluepill the FreeRTOS build has them only in `bluepill_128k`, because FreeRTOS and
the lights together don't fit in the 64 KB a STM32F103C8 promises. That needs a Bluepill whose chip
really has 128 KB (the Bluepill README, "Flash size", says how to check). The `Bluepill_Arduino`
build has them on by default and fits in 64 KB. Otherwise pick the board
that makes the cable shorter. What each scene and each system pixel means is in
`STM32_CANbus_Embedded/Libraries/amr_lights/README.md` in the software repository.

```mermaid
flowchart LR
  MCU["Blackpill PA10<br/>or Bluepill PA7"] --> LS["74AHCT125<br/>on 5 V"]
  LS -->|"330 Ω"| SYS["system bar"]
  SYS --> FL["front-left"] --> FR["front-right"] --> RR["rear-right"] --> RL["rear-left"]
  PSU["5 V, 3 A converter"] --> SYS
  PSU --> FL
  PSU --> RR
```

- Power: a 5 V converter of its own, 3 A, fed from the logic converter's 12 V at the hoverboard end
  through its own 2 A fuse (section 2 explains why not from the STM32 cable), or from the battery.
  Don't take it from the MCU boards or the Pi's 5 V. The firmware caps the estimated strip current at 1.5 A
  (`LIGHTS_MAX_MA`), but a firmware bug or a stuck pixel can still draw more. Feed 5 V and GND into
  the chain at the start and again at the rear bars, so the far end doesn't dim.
- A 1000 µF capacitor across 5 V and GND where the power enters the first bar.
- Data level: the MCUs give 3.3 V. A WS2812B on 5 V needs 3.5 V for a clear high. Use a 74AHCT125
  (or a 74HCT245) powered from 5 V, close to the MCU, with its OE pin tied to ground and a 10 kΩ
  pull-down on its input so the pixels stay dark while the MCU is in reset. Then 330 Ω in series
  right before the first DIN.
- Grounds: the strip ground and the MCU ground must meet. Run the ground wire next to the data wire
  along the whole chain.
- Between bars: DOUT of one bar to DIN of the next, with 5 V and GND alongside. The two modules of a
  corner are joined the same way with short soldered wires. Give each corner a 3-pin JST SM connector
  in and one out, so a whole corner can be swapped.
- Bar orientation doesn't matter for wiring. After the first power-up, type `lights id`. Each bar
  lights in its own colour with pixel 0 blinking. Correct `LIGHTS_CHAIN` and `LIGHTS_OUTER_FIRST`
  in the node's `config.h` to match.

## 7. Lift

```mermaid
flowchart LR
  LFC["Lift converter, 12 V"] --> CY["Cytron, dual channel"]
  BP["Blackpill"] -->|"PA2 PWM1, PB8 DIR1"| CY
  BP -->|"PA3 PWM2, PB9 DIR2"| CY
  CY -->|"M1A, M1B"| ML["Left RS775"]
  CY -->|"M2A, M2B"| MR["Right RS775"]
  ML -.- EL["Left encoder"]
  MR -.- ER["Right encoder"]
  EL -->|"PB6, PB7"| BP
  ER -->|"PA15, PB3"| BP
  SA["Switch A, left bottom"] -->|"PB10"| BP
  SB["Switch B, right bottom"] -->|"PB1"| BP
```

Two RS775SH 12 V gearmotors, one per lead screw, each with a quadrature encoder. One Cytron driver
with PWM and DIR inputs. Two limit switches.

| Cytron | Connects to |
|---|---|
| PWM1, DIR1 | PA2, PB8 |
| PWM2, DIR2 | PA3, PB9 |
| GND (logic) | Blackpill GND |
| M1A/M1B | left motor |
| M2A/M2B | right motor |
| power input | lift converter output, 12 V |

| Encoder wire | Connects to |
|---|---|
| left A, B | PB6, PB7 |
| right A, B | PA15, PB3 |
| VCC | 3.3 V if the encoder works there, otherwise 5 V (these four pins are 5 V tolerant) |
| GND | Blackpill GND |

Cytron's PWM and DIR inputs accept 3.3 V logic. Keep the motor leads twisted and away from the
encoder cables, and use shielded cable for the encoders if they run more than about 30 cm.

The firmware homes the lift by running each side down until its switch opens, and calls that
height zero. It then drives both sides to the commanded height and trims them against each other
so the table stays level. It stops with a fault if a switch is never reached, if a motor is
driven for half a second without its encoder moving, or if the two sides drift more than
`LIFT_MAX_SKEW_COUNTS` apart. While the e-stop is latched the PWM is zero, and the lift does not
resume by itself after a release.

Two things are configurable because I don't know which you have:

- `LIFT_SINGLE_CHANNEL`. 0 (default) is a dual-channel driver such as the MDD10A, one channel per
  motor. 1 is a single-channel driver with both motors in parallel on PWM1/DIR1. With one channel
  the firmware cannot level the two sides. It can only notice that they have drifted and stop.
- `LIFT_LIMITS`. `LIMITS_PER_SIDE` (default) means switch A is under the left side and switch B
  under the right, so each screw is zeroed separately. `LIMITS_BOTTOM_TOP` means A is the bottom
  and B is the top of the travel.

If you have the choice, a dual-channel driver with one bottom switch per side is the arrangement
that keeps two independent screws level.

### The lift converter

Section 2 covers where it goes and why. Two more things. The 15 A module will not hold two stalled
775s, and that is fine as long as it protects itself: check its listing for short-circuit
protection, and if it has a constant-current trimmer, set it to about 12 A. And measure the
running current with a rack on the table before trusting it. Until then, keep `LIFT_MAX_DUTY`
low. Most Cytron drivers top out at 30 V, so the driver cannot be fed from the battery directly.

### Bring-up

1. Lift unloaded, somewhere in mid travel. Open the console and type `lift`. Push each switch by
   hand and watch A and B change.
2. `lift jog 200`. Both sides must move up, briefly. If one goes down, set its `LIFT_INVERT_*`.
3. `lift` again. Both counts must have increased. If one decreased, set its `LIFT_ENC_INVERT_*`.
4. `lift home`. Both sides run down, stop on their switches, and the height reads 0.
5. Jog to the mechanical top, read the counts, and put slightly less into `LIFT_TRAVEL_COUNTS`.
   Measure the table rise and put it into `LIFT_TRAVEL_MM` (and `lift_height` in
   `mission_manager.yaml`, and `lift_range` in the URDF).
6. `lift up`, `lift down`, then try it with a rack and tune `LIFT_MAX_DUTY`, `LIFT_MIN_DUTY` and
   `LIFT_KP`.

<a id="8-hoverboard-mainboard-hb-pcb-and-imu-node"></a>
<a id="8-hoverboard-mainboard-and-the-hb-pcb"></a>

## 8. Hoverboard mainboard and IMU node

```mermaid
flowchart LR
  subgraph HBEND["Wired to the mainboard"]
    BK["12 to 5 V"]
    TD["Drive TJA1050"]
    TI["IMU TJA1050"]
    RL["Relay"]
    BLU["Bluepill F103C8"]
  end
  CAN["RJ45 pins 1, 2"] --- TD
  CAN --- TI
  TD -->|"RXD to pin 61, PB8"| MCU["Mainboard F103RC"]
  MCU -->|"pin 62, PB9 to TXD"| TD
  TI <-->|"PB8, PB9"| BLU
  BLU <-->|"I2C1: PB6, PB7<br/>INT: PB0"| IMU["MPU9250"]
  P3["RJ45 pin 3"] --> RL
  RL -->|"COM, NO"| ON["ON SWITCH connector"]
  ON --> MCU
  BK --> TD
  BK --> TI
  BK --> BLU
```

| Mainboard point | Connects to |
|---|---|
| battery leads | battery, through the main fuse and disconnect |
| motor phases and hall connectors | hub motors, as stock. Robot's left wheel on the LEFT output |
| ON SWITCH connector (2 pins) | relay COM and NO |
| PB8, MCU pin 61 | TJA1050 RXD |
| PB9, MCU pin 62 | TJA1050 TXD |
| a logic ground pad | ground of the two TJA1050s (RJ45 pins 4, 6, 8) |
| SWD pads (3V3, SWCLK, GND, SWDIO) | ST-Link, for flashing |
| right sensor-board connector | USART3 debug at 115200. Its red wire is 15 V |

PB8 and PB9 are not routed anywhere on the board, so the two CAN wires are soldered to the MCU
pins themselves (61 and 62, next to the corner at pin 64). Use thin enamelled wire and glue it down
afterwards. `CAN_PINS 0` selects PA11/PA12 instead, which is no easier to reach. On the bench, the
first attempt failed because CAN_H and CAN_L were swapped between the two transceivers. If
`canscan` on the Blackpill sees nothing at any bitrate, check that first.

The two jacks, the drive's transceiver, the e-stop relay and the IMU node connect like this:

| Part at the hoverboard end | Wiring |
|---|---|
| 2 × RJ45 | pins 1, 2, 4, 6, 8 wired jack to jack. Pin 3 only on the STM32 jack, not connected on the Pi jack. Pins 5, 7 fed separately, see section 3 |
| logic converter 12 V in | RJ45 pins 5 and 7 of each jack, through its own fuse: 3 A (Pi jack), 1 A (STM32 jack) |
| small 12 V to 5 V converter | from the 12 V; feeds both TJA1050s and the Bluepill 5V pin. Not the relay coil, see below |
| drive TJA1050 CANH, CANL | RJ45 pins 1, 2. Terminator removed |
| drive TJA1050 VCC | 5 V |
| RJ45 pins 4, 6, 8 | ground, joined to the mainboard's logic ground at one point |
| RJ45 pin 3 (STM32 jack) | relay coil +. Coil − to ground. Diode across the coil, cathode on pin 3 |
| relay COM, NO | the two pins of the ON SWITCH connector |

PB8 on the mainboard is 5 V tolerant, but only while the MCU has power. The datasheet limit is
VDD + 4.0 V, so 4.0 V with the relay open, and the TJA1050 stays powered then and holds RXD at about
5 V. That happens at every e-stop. The same divider as at the MCP2515 (2.2 kΩ in series, 3.3 kΩ to
ground, 3.0 V) cures it, and 3.0 V is a clean high for PB8 (minimum 1.55 V). It is not fitted today,
see section 11. The Bluepill doesn't need one: it shares its 5 V supply with its TJA1050. Keep the RXD and TXD wires between the transceiver and the MCU short (under about
30 cm) and run them next to a ground wire: they carry the 1 Mbit/s logic signal, not the
differential bus. The relay coil runs from the STM32 box's 5 V through pin 3, not from the hoverboard end's own
5 V, so it only closes while BODY is asking for it.

### IMU node (Bluepill)

For now the MPU9250 is wired to the Blackpill (section 6). The node's firmware is written
([`Bluepill_IMU_Node`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/STM32_CANbus_Embedded/Bluepill_IMU_Node/README.md)) and runs
the same IMU code as the Blackpill, so it sends the same frames and the Pi doesn't change. To move
the sensor over, follow that README and set `IMU_ENABLED 0` on the Blackpill: only one board may send
the IMU frames.

A Bluepill with its own TJA1050 reads the IMU, runs the orientation filter, and sends the result
on CAN. Doing the filter there takes the work off the Pi and gives it a fixed sample rate that
doesn't depend on Linux scheduling. The node goes at the hoverboard end because that is near the middle of
the robot, where the IMU sees the least sideways acceleration from turning.

| Bluepill pin | Signal | Connects to |
|---|---|---|
| 5V | power | 5 V of the hoverboard end |
| G | ground | ground of the hoverboard end |
| PB8 | CAN RX (remapped) | TJA1050 RXD. PB8 is 5 V tolerant |
| PB9 | CAN TX (remapped) | TJA1050 TXD |
| PB6 | I2C1 SCL | IMU SCL |
| PB7 | I2C1 SDA | IMU SDA |
| PB0 | IMU data ready | IMU INT. Optional: without it the firmware reads on a timer |
| 3.3 | 3.3 V out | IMU VCC |
| PA9, PA10 | USART1 | debug console through a USB-serial adapter |
| SWDIO, SWCLK | SWD | ST-Link, for flashing |
| PA7 | SPI1 MOSI | NeoPixel data through the 5 V level shifter. Only with the light bars on this node, in the `bluepill_128k` or `Bluepill_Arduino` build |
| PC13 | on-board LED | flicker: no sensor. Steady: CAN trouble. 2 Hz: measuring the gyro bias. One flash a second: running |

On the STM32F103 the CAN peripheral and USB share the same packet memory and cannot run at the
same time, so this node has no USB console. Use USART1 for debug output. Check the chip marking
too: many Bluepills carry a CS32F103 or CKS32F103 clone. Those usually run CAN fine, but if
yours misbehaves that is the first suspect. Flash a clone with `pio run -e bluepill_clone -t upload`;
OpenOCD refuses its SWD ID otherwise.

Mount the IMU breakout flat on standoffs with x forward, y left, z up, a few centimetres from the
converter inductors and away from the motor phase wires. Hard-mount it. Foam lets it rock and
the filter reads the rocking as tilt.

The board is a real MPU9250, with the AK8963 magnetometer. Read the magnetometer and send it, but
don't trust it for heading until it has proven itself on the robot. The Earth's horizontal field
in Cairo is about 33 µT. A wire carrying 40 A makes 80 µT at 10 cm and still 8 µT at 1 m, and
the hub motors carry permanent magnets and tens of amps that change with every acceleration.
Indoors, steel racks and floor rebar bend the field again as the robot moves past them. You can't
shield this away: a mu-metal can blocks the Earth's field along with the interference. Hard and
soft iron calibration removes the part that is fixed to the robot (magnets, steel chassis), not
the part that follows motor current or the building.

So the plan is: run a 6-axis filter (Mahony or Madgwick) at 200 to 500 Hz on the Bluepill. Roll
and pitch come out absolute. Yaw drifts slowly, and the EKF on the Pi corrects that with wheel
odometry and the lidar map, so the Pi fuses the IMU's yaw rate and not its absolute yaw. The lidar
map already gives absolute heading to about a degree. Then test the magnetometer: calibrate it
with the robot fully built, drive laps with the motors loaded, and compare its heading with the
map's. If it stays within a few degrees, fuse it as well with a loose covariance. If it swings
by tens of degrees near the racks or when the wheels accelerate, leave it out.

The frames, little-endian like the rest of the bus. The first three go out at 100 Hz, the
magnetometer at 20 Hz:

| ID | Bytes 0–1 | Bytes 2–3 | Bytes 4–5 | Bytes 6–7 |
|---|---|---|---|---|
| 0x2A0 | quaternion w | x | y | z (all int16, value / 16384) |
| 0x2A1 | gyro x | gyro y | gyro z (int16, rad/s / 1000) | sample counter (uint16) |
| 0x2A2 | accel x | accel y | accel z (int16, m/s² / 1000) | status (uint8), counter low byte (uint8) |
| 0x2A3 | mag x | mag y | mag z (int16, µT / 10, calibrated) | counter low byte (uint8), spare |

I'd send a quaternion, not Euler angles. `sensor_msgs/Imu` wants a quaternion, and Euler angles
jump at ±180°. The GUI can still show roll, pitch and yaw by converting on the Pi.

On timestamps: the Bluepill's clock has no relation to the Pi's clock, so a timestamp from the
Bluepill cannot go straight into a ROS message. A frame takes about 0.13 ms on the wire, so the
Pi stamps each sample when it arrives (SocketCAN gives a kernel receive time) and that is accurate
to well under a millisecond. The sample counter is what the Bluepill contributes: it lets the Pi
match the three frames of one sample and notice a dropped one. If you ever need true sensor-time
stamps, add a sync frame from the Pi later. The node does not need one to start.

### Why the relay goes on the ON SWITCH connector

In the mainboard schematic
([../references/hoverboard/20150722_hoverboard_sch.pdf](../references/hoverboard/20150722_hoverboard_sch.pdf),
sheets 11 and 12) the battery is connected to the motor bridges permanently. The power button only
enables the small supply that feeds the gate drivers and the MCU. Closing the button's contact turns
that supply on, and without it the bridges cannot switch.

So the e-stop relay does not need to break the 40 A battery line. It replaces the push button and
switches about 1.4 mA (the battery through 30 kΩ on the mainboard). The open contact sees the full
battery voltage, so pick a relay whose contact is rated 60 V DC or more. An SRD-05VDC is (110 V DC).
Keep the two contact wires short and apart from everything else: if they short together, the relay
can no longer switch the drive off. With the relay open the
MCU and gate drive are dead and the motors cannot be driven.

This needs firmware support, which is `POWER_SWITCH_EXTERNAL` in `Inc/config.h` (on by default for
`VARIANT_CAN`). With it the firmware never holds its own power latch, leaves the latch pin
floating, ignores the "button" (which now reads as held down for good) and never powers itself off
for inactivity. The stock firmware would sit at boot waiting for the button to be released, and
would switch off the moment you let go of it. That second symptom is what you saw on the bench
before this was set.

To flash the board, put a jumper on the ON SWITCH connector so it stays powered.

## 9. Safety chain

```mermaid
sequenceDiagram
  participant T as Trip source
  participant B as BODY (Blackpill)
  participant H as Hoverboard
  participant R as Relay
  T->>B: button, mission control, or Pi silent 500 ms
  B->>H: 0x010 e-stop = 1
  B->>B: lift PWM = 0
  H->>H: brake both wheels to zero
  H-->>B: 0x281 wheel speeds
  Note over B: wheels stopped, or 1.5 s,<br/>or 200 ms without drive frames
  B->>R: PB12 low
  R->>H: logic supply off
```

```mermaid
stateDiagram-v2
  [*] --> Running
  Running --> Braking: trip
  Braking --> Cut: wheels stopped or timeout
  Cut --> Running: button released and release from mission control
```

What stops the robot, in the order things happen:

1. A trip. Any of: the e-stop button (PB13), an e-stop from mission control, or the Pi going
   silent for 500 ms.
2. BODY broadcasts the e-stop on CAN. The hoverboard brakes both wheels to zero under power, and
   keeps braking even if the Pi's commands have stopped. The lift PWM goes to zero.
3. When the wheels have stopped (or after 1.5 s, or 200 ms after the drive stops reporting), BODY
   drops PB12. The relay opens and the hoverboard's logic supply dies.
4. Release needs the button twisted out and a release from mission control. The relay closes and
   the hoverboard reboots.

And when something is broken rather than pressed:

| Failure | Result |
|---|---|
| Blackpill firmware hangs | a FreeRTOS task that misses its check-in opens the relay and resets the MCU at once. If the supervisor itself hangs, the 250 ms watchdog resets it; PB12 floats and the pull-down opens the relay |
| Blackpill unpowered or being flashed | relay open |
| STM32 box cable unplugged or cut | relay open, and the hoverboard stops at once (no braking) |
| Pi box cable unplugged or cut | Pi goes silent, BODY trips after 500 ms and brakes |
| logic converter fails | everything loses power. The hoverboard's logic supply is fed through the relay, so it stops too |
| lift converter fails or folds back | lift stops, encoder stall fault; driving is unaffected |
| e-stop button wire broken | reads as pressed |
| Pi or the CAN bridge crashes | BODY trips after 500 ms |
| MCP2515 on BODY fails while driving | BODY sees no commands, trips after 500 ms, opens the relay 200 ms later |
| MCP2515 on BODY dead from power-up | the 500 ms check only starts with the first drive command BODY hears, so it never trips and the relay stays closed. The Pi can still drive. The button still opens the relay, without braking first |
| CAN pair shorted or broken | the drive stops the motors after 200 ms without commands. BODY trips after 500 ms and opens the relay 200 ms later |
| pin 3 shorted to ground, or broken | relay open |
| **pin 3 shorted to +12 V** | **relay stays closed, whatever BODY does. Not safe, see below** |
| relay drive transistor shorted, or the relay's contact wires shorted together | relay never opens. The CAN stop still brakes the wheels, but the power cut behind it is gone and nothing reports it |
| e-stop button wires shorted together, or the signal wire shorted to ground | the button reads as not pressed, and pressing it does nothing. Nothing reports it |
| logic converter fails with its input shorted to its output | battery voltage on the 12 V rail and in both boxes. The small converters are rated 23 to 36 V and can fail in turn, so nothing after them can be trusted |
| hoverboard stops reporting | relay opens 200 ms into a stop |
| IMU node fails | no effect on the safety chain. Localisation loses the IMU and leans on odometry |
| lift switch wire broken | reads as actuated. The lift will not drive past it |

Limits you should know about:

- A short from pin 3 to +12 V defeats the relay. Pins 5 and 7 are in the same cable, and on the jack's
  solder side pin 3 usually sits right beside pin 5. The coil then gets 12 V (171 mA, 2 W, rated for
  6 V at most) and holds, and the 1 A fuse doesn't blow. The 12 V also flows backwards through the
  P-FET's body diode into the box's 5 V rail and can destroy the Blackpill. With BODY dead the button
  does nothing, and the Pi's CAN bridge only logs a warning when BODY goes silent, so it keeps
  driving. What stops the robot then is an e-stop from mission control, or the loop key once it stands
  still. A second button contact in the STM32 box doesn't help, because the short is after it.
  Suggested fix, not built: at the relay, a 125 mA fuse in series with pin 3 and then a 5 V TVS diode
  (SMBJ5.0A) across the coil, so a 12 V short blows the fuse and the relay opens; and in the STM32 box
  a Schottky diode between the P-FET's drain and pin 3. The coil still gets about 4.6 V and pulls in at
  3.75 V. Running the relay line in a cable of its own removes most of the risk as well.
- Test the button before every session: press it and check that `status` shows it and the relay clicks.
  That is the only way to find a shorted button cable or a relay that doesn't open.
- The button goes through software. It is a brake-then-cut stop, and it depends on the Blackpill
  running (backed by the watchdog and the pull-down). If your examiners want a hardwired stop, use
  a button with two NC contacts and put the second one in series with RJ45 pin 3 inside the STM32
  box. The relay then drops the instant the button is pressed, whatever the firmware is doing. It doesn't cover a short to +12 V after that contact. The
  price is that the wheels coast instead of braking, because the hoverboard loses power before it
  can brake.
- There is no holding brake. With the drive unpowered the wheels turn freely, and on a slope the
  robot rolls.
- The lidars are not safety-rated sensors. Obstacle avoidance is a navigation feature.
- The main disconnect is the only thing that removes battery voltage from the motor bridges. Pull
  it before working on the wiring.

## 10. First power-up, in this order

1. Battery disconnected. Check about 60 Ω across CAN_H/CAN_L with both cables plugged in, no
   short from +12 V to ground on either RJ45, no connection from pin 3 of the STM32 jack to pins 5
   and 7, nothing at all on pin 3 of the Pi jack, and continuity of pin 3 from the STM32 box jack to
   the relay.
2. Set both 15 A converters to 12.0 V from a bench supply or the battery, with nothing connected
   to their outputs. Set the Pi box converter to 5.1 V the same way, before the Pi is on it.
3. Flash the hoverboard with a jumper on its ON SWITCH connector. Remove the jumper: the board
   must switch off within about a second. Refit it: the board must boot and beep.
4. Flash the Blackpill over USB. With no CAN yet its LED flickers fast. Type `status`, `selftest`
   and `lamptest`.
5. Power the logic converter with the lift converter's fuse out. `candump can0` on the Pi must
   show 0x011 and 0x022 from BODY, and 0x181/0x281/0x381 from the drive once the relay closes.
6. With the Pi running both lidars and the full stack, run `vcgencmd pmic_read_adc EXT5V_V` and
   `vcgencmd get_throttled`. You want 4.9 V or more and `throttled=0x0`.
7. Press and release the e-stop button and watch the relay and `status`.
8. Wheels off the ground. Follow the first-drive checklist in
   [`RaspberryPi_ROS2/docs/hardware.md`](https://github.com/Graduation-Project-2027/Software_Development/blob/main/RaspberryPi_ROS2/docs/hardware.md#6-first-drive-checklist).
9. Fit the lift converter's fuse. Lift bring-up from section 7, last, and unloaded first.
10. IMU node (once it has the sensor, with `IMU_ENABLED 0` on the Blackpill): `candump can0,2A0:7F0`
    must show 0x2A0 to 0x2A2 at 100 Hz each and 0x2A3 at 20 Hz, and tilting the robot by hand must change the
    quaternion. Its LED flashes once a second when all is well.

## 11. Still open

- A 2.2 kΩ / 3.3 kΩ divider on the drive TJA1050's RXD to PB8, so an unpowered mainboard MCU doesn't
  see 5 V (section 8). Recommended, not fitted.
- Protection of the relay line against a short to +12 V (section 9). Needs a decision before the
  robot drives on the floor.
- Where the e-stop relay, the two TJA1050s and the Bluepill physically sit at the hoverboard end: on
  the mainboard, on a piece of perfboard, or in a housing. This decides the length of the RXD/TXD
  wires, the CAN stubs and the relay's two contact wires, and whether the magnetometer sits next to
  the motor currents.
- Which Cytron driver, and how the two limit switches are placed (section 7).
- A fuse for the hoverboard end's own 12 V to 5 V converter. Today only the logic converter's 5 A input
  fuse is behind it. 1 A would do (it draws about 0.1 A).
- Lift motor current under load, and whether the 15 A lift converter has current limiting.
- Whether your 15 A modules regulate down to 30 V. Test one on a bench supply.
- The IMU node on a real Bluepill. Its firmware builds and the IMU code is proven on the Blackpill,
  but the Bluepill's own CAN controller, I2C and INT pin haven't run yet.
- The NeoPixel bars: which board drives them (the Bluepill needs a 128 KB chip for that with FreeRTOS, not with the Arduino build), where the 5 V
  converter sits, and a scope check of the data timing. The firmware is written and tested on the
  laptop only.
- `LIFT_TRAVEL_COUNTS`, `LIFT_TRAVEL_MM`, wheel radius and wheel separation are placeholders until
  measured.
- Battery calibration in the hoverboard `config.h` (`BAT_CALIB_REAL_VOLTAGE 3970`, that is 39.70 V)
  rests on one reading, and the board read the pack correctly at 40.4 V on the bench. Check it again
  at a low charge.

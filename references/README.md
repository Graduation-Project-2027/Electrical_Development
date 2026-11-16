# References

Board documents the wiring relies on. They come from other projects; the originals stay where they
are in Software_Development, so the firmware READMEs keep working.

| File | What it is | Used in |
|---|---|---|
| [hoverboard/20150722_hoverboard_sch.pdf](hoverboard/20150722_hoverboard_sch.pdf) | Reverse-engineered hoverboard mainboard schematic, 2015 board. Sheets 11 and 12 show the power latch that the e-stop relay replaces | [wiring.md §8](../docs/wiring.md#8-hoverboard-mainboard-and-the-hb-pcb) |
| [hoverboard/20190620_at32_hover_sch.pdf](hoverboard/20190620_at32_hover_sch.pdf) | Schematic of the later AT32-based mainboard, for comparison if your board differs | [wiring.md §11](../docs/wiring.md#11-still-open) |
| [hoverboard/mainboard_pinout.png](hoverboard/mainboard_pinout.png) | Mainboard connectors and pads (motors, halls, sideboards, SWD, ON SWITCH) | [wiring.md §8](../docs/wiring.md#8-hoverboard-mainboard-and-the-hb-pcb) |
| [blackpill/Blackpill_Pinout.jpg](blackpill/Blackpill_Pinout.jpg) | WeAct Blackpill STM32F411CEU6 pinout | [wiring.md §6](../docs/wiring.md#6-body-controller-blackpill-stm32f411ceu6) |

Sources: the hoverboard files ship with
[EFeru/hoverboard-firmware-hack-FOC](https://github.com/EFeru/hoverboard-firmware-hack-FOC), which
`Hoverboard_Firmware` in Software_Development is based on. The Blackpill pinout is WeAct Studio's
board diagram.

Datasheets and the MCU reference manual are not copied here. They are in
[Software_Development/Hoverboard_Firmware/docs/literature](https://github.com/Graduation-Project-2027/Software_Development/tree/main/Hoverboard_Firmware/docs/literature).

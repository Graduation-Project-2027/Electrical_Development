# Bill of materials

[parts.csv](parts.csv) lists every part the wiring in [../docs/wiring.md](../docs/wiring.md)
calls for. It opens in Excel or Google Sheets, and GitHub shows it as a table.

| Column | Meaning |
|---|---|
| `id` | Stable reference (P01, P02, …). Never reuse a number |
| `subsystem` | Power, Cabling, CAN, Controllers, Sensors, Drive, Safety, Inputs, Lift, Indicators, Tools |
| `specification` | What the wiring requires. A part number where the design names one |
| `qty` | For one robot |
| `location` | Which box or part of the chassis it goes in |
| `status` | `specified`: the wiring fixes it. `to choose`: a choice or a measurement is still open |
| `wiring_section` | Section of `docs/wiring.md` that explains it |

When a `to choose` part is decided, fill in the exact part, set the status to `specified`, and
note the decision in [../notes/decisions.md](../notes/decisions.md) if it changes the design.
Add columns for supplier, price and purchase state when the team starts ordering.

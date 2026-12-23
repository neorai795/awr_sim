# AWR wrapper - Positrons MetalFinger V4

**Status:** the reference simulation was run. The AWR part (`scripts/build_awr.py`) has NOT been run against a real AWR installation.

## Setup
1. Unzip under a Windows drive, e.g. `/mnt/c/Users/<you>/awr_wrapper`.
2. On Windows: install Python, then `py -m pip install pywin32`. AWR must be installed and licensed.
3. Copy your design files (BOM, DXF, JSON, ...) into `inputs/`.
4. In WSL: `./run.sh ref` first, then `./run.sh`.

## Files
| File | What to edit |
|---|---|
| `run.sh` | main entry point |
| `config/settings.json` | sweeps, bias voltages, varactor model, parasitics, stackup |
| `config/netlist.csv` | components and connectivity (from the PCB JSON; NOT regenerated automatically) |
| `scripts/circuit.py` | netlist to R/L/C models |
| `scripts/ref_sim.py` | AWR-free check, writes `out/*.s2p` |
| `scripts/build_awr.py` | creates schematics and graphs in AWR, simulates |
| `scripts/check_bom.py` | BOM vs netlist |

## Check before trusting results
- L3: BOM says 22 nH, PCB JSON says 39 nH. Default here: 22 nH.
- D3 polarity (matters for DC bias, not for this linear model).
- Parasitics and stackup are assumed generic values.
- Circuit simulation only: traces and coupling are not included. Connector grounds are treated as one common ground, although the PCB has separate ground nets.
- Bias is applied as a capacitance value; there is no DC bias network in the model.

## EM simulation (manual step)
1. Create an EM structure (AXIEM) with the stackup from `settings.json` (replace with your manufacturer's data).
2. Import the DXF from `inputs/`: keep TopLayer, BottomLayer, BoardOutLine, holes.
3. Check that all HATCH copper became filled polygons, then add ports at the connector pads.

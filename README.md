# OpenRocket Automation

This is a coordinate-based automation tool for OpenRocket.

## What it does
- Floating UI to calibrate key points
- Run a batch of simulations (1–100)
- Randomize wind parameters per run (within constrained ranges)
- Export CSV data per run
- Aggregate all CSVs into a single file

## Requirements
- Python 3.10+
- OpenRocket running and visible on screen

## Setup
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run
```powershell
python app\main.py
```

## First-time export configuration (important)
The export dialog in OpenRocket only accepts a filename (no path). To make exports go to the right folder:

1. In OpenRocket, run one manual simulation.
2. Open Plot/Export → Export Data.
3. Choose your desired export folder (e.g., `OpenRocket-Automation\data\exports`).
4. Save a dummy CSV once.

After that, OpenRocket remembers the folder. During automation, the script will only type filenames.

## GUI usage (step-by-step)
1. Open OpenRocket and load your `.ork` file.
2. Open this tool (`python app\main.py`).
3. Fill in:
   - Batch size (1–100)
   - Click delay (seconds)
   - Sim wait (seconds)
   - Export prefix
   - Wind/Turbulence/Direction min/max ranges
4. Calibrate each coordinate using the buttons (see below).
5. Click `Run Batch`.
6. Use `Aggregate CSVs` when you want to combine all exported runs.

## Coordinate calibration (what each point does)
The UI captures your current mouse position after a 3 second countdown. Keep OpenRocket visible and stable.

Required points (in order of use):
- **New simulation**: The button that opens the simulation settings dialog.
- **Confirm simulation**: The button that saves those settings (e.g., OK/Confirm).
- **Avg wind speed field**: The input box for wind speed.
- **Turbulence field**: The input box for turbulence intensity.
- **Wind direction field**: The input box for wind direction.
- **Plot/Export**: The button that opens the export menu/dialog.
- **Export data**: The menu item/button to export data.
- **Select all variables**: The button that selects all variables in the export dialog.
- **Export**: The button that confirms export.
- **Filename field**: The text field where the CSV filename is typed.
- **Save**: The button that saves the CSV.
- **Close**: The button that closes the simulation results window.

## How it works (per simulation)
1. Click **New simulation**.
2. Type randomized wind values in the 3 fields.
3. Click **Confirm simulation**.
4. Wait for the simulation to complete.
5. Open **Plot/Export** → **Export data**.
6. **Select all variables**, then **Export**.
7. Type a unique filename and click **Save**.
8. Click **Close** to dismiss results.

## Usage notes
- Automation is coordinate-based; if OpenRocket or OS scaling changes, re-calibrate.
- PyAutoGUI failsafe: move mouse to top-left corner to abort.
- Aggregated CSVs are written to `data\aggregate`.

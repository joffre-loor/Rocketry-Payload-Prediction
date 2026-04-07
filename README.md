# OpenRocket Automation

Coordinate-based desktop automation for running repeated OpenRocket simulations, exporting CSV data, and post-processing the results.

## What this app does

- Runs batch simulations with any positive batch size
- Randomizes core wind inputs for each run
- Optionally randomizes additional launch and atmosphere fields
- Exports one CSV per simulation from OpenRocket
- Lets you choose which CSV columns to keep
- Writes simplified per-run CSV files
- Aggregates multiple exported CSV files into one combined file
- Includes a short countdown before automation starts so you can bring OpenRocket to the front
- Supports stopping a batch mid-run at the next safe step

## Features

### Core simulation controls

- Batch size: any positive integer
- Click delay: delay between automated clicks/typing
- Simulation wait: how long to wait for OpenRocket to finish the run before export starts
- Export prefix: base filename for each generated CSV

### Primary randomized fields

- Average windspeed
- Turbulence intensity
- Wind direction

### Optional advanced randomized fields

Leave an advanced field blank to ignore it. Set `min=max` if you want a fixed value instead of a random one.

- Wind standard deviation
- Temperature: `-20` to `35` °C
- Pressure: `950` to `1050` mbar
- Latitude: `-90` to `90`
- Longitude: `-180` to `180`
- Launch altitude: `0` to `1000` m
- Launch rod length: `0` to `500` cm
- Launch rod angle: `-60` to `60` °
- Launch rod direction: `0` to `359` °

### CSV output tools

- `Select Columns`: choose which exported columns should be kept
- `Simplify CSVs`: writes filtered copies of exported CSV files to `data/filtered`
- `Aggregate CSVs`: combines compatible exported CSV files into one CSV in `data/aggregate`

## Platform compatibility

This project is intended to work on Windows, macOS, and Linux.

Cross-platform notes:

- The app now uses OS-aware text selection when filling fields:
  - Windows/Linux: `Ctrl+A`
  - macOS: `Command+A`
- Output directories are saved with normalized paths so the same config works across operating systems
- The UI is built with Tkinter and automation is handled by PyAutoGUI, so your desktop session must allow mouse/keyboard automation

### Windows

- Works normally with the current default setup

### macOS

- You will usually need to allow:
  - Accessibility permissions
  - Screen Recording permissions
- These permissions are typically required for PyAutoGUI to read the screen and control input

### Linux

- Tkinter must be installed for your Python environment
- PyAutoGUI-based desktop automation generally works best in a normal graphical desktop session
- In practice, X11 is the safest choice; Wayland support can depend on your distro/desktop configuration

## Requirements

- Python 3.10+
- OpenRocket installed and able to run in a visible desktop window
- OpenRocket must stay in a consistent position and scale during automation

## Setup

### Windows

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

If `python3` is not required on your machine, `python` is also fine.

## Run

### Windows

```powershell
python app\main.py
```

### macOS / Linux

```bash
python app/main.py
```

## Very important: configure OpenRocket export folder first

OpenRocket's export dialog only receives a filename during automation, not a full path.

That means you must first tell OpenRocket which folder it should export into.

### One-time export setup inside OpenRocket

1. Open your `.ork` file in OpenRocket.
2. Run one manual simulation.
3. Open the simulation results window.
4. Go to `Plot/Export` -> `Export data`.
5. Browse to the folder you want OpenRocket to remember.
6. Recommended folder inside this project:
   - `data/exports`
7. Save one dummy CSV manually.

After that, OpenRocket should remember the folder, and the automation can safely type only the filename.

If you skip this step, the automation may save files into the wrong folder.

## How to use the app

### Recommended workflow

1. Open OpenRocket.
2. Load the rocket/simulation you want to use.
3. Put OpenRocket where it will stay for the whole batch.
4. Start this tool.
5. Fill in the run settings on the `Run Setup` tab.
6. Calibrate all required points on the `Required Calibration` tab.
7. Optionally configure extra ranges on the `Advanced Fields` tab.
8. Optionally calibrate advanced field points if you enabled those ranges.
9. Optionally choose output columns on the `Output` tab.
10. Click `Run Batch`.
11. During the countdown, bring OpenRocket to the front and do not move it.

## UI guide

### Run Setup tab

Use this tab for:

- Batch size
- Click delay
- Simulation wait
- Export prefix
- Core wind randomization ranges

This is the main operator screen before a batch starts.

### Output tab

Use this tab for:

- Choosing which columns to keep
- Simplifying exported CSV files
- Aggregating exported CSV files

Important behavior:

- OpenRocket still exports the full CSV
- Column selection affects the simplified and aggregated outputs, not the raw original exports

### Required Calibration tab

These points must be calibrated before a batch can start:

- New simulation
- Confirm simulation
- Avg wind speed field
- Turbulence field
- Wind direction field
- Plot/Export button
- Export data button
- Select all variables button
- Export button
- Filename field
- Save button
- Close button

### Advanced Fields tab

Use this tab for optional extra randomization and optional extra calibration.

If you configure an advanced field range, the matching point must also be calibrated before the batch starts.

Optional advanced points:

- Wind std dev field
- Temperature field
- Pressure field
- Latitude field
- Longitude field
- Launch altitude field
- Launch rod length field
- Launch rod angle field
- Launch rod direction field

## Countdown and stop behavior

### Before a batch starts

- The app shows a short countdown before automation begins
- This gives you a moment to focus OpenRocket and stop touching the mouse/keyboard
- Press `Stop` during the countdown to cancel the start completely

### While a batch is running

- `Stop` stops the batch at the next safe step
- The current OpenRocket dialog may still be left open depending on when you stopped
- If that happens, close or reset OpenRocket manually before the next run

## OpenRocket settings and assumptions

These matter for correct automation:

- Temperature/pressure automation assumes `Use International Standard Atmosphere` is unchecked
- Launch rod direction automation assumes `Always launch directly up-wind or down-wind` is unchecked
- The export dialog is expected to stay in the same place and layout between runs

## Output folders

- Raw exports: `data/exports`
- Simplified exports: `data/filtered`
- Aggregated exports: `data/aggregate`

## Good usage practices

- Keep OpenRocket visible and unobstructed for the whole run
- Do not resize or move the OpenRocket window after calibration
- Do not change monitor scaling, UI scaling, or desktop zoom after calibration
- Re-calibrate if anything shifts visually
- Start with a small batch to confirm your coordinates are correct before running a very large batch
- Use a slightly larger click delay if your machine or OpenRocket UI feels inconsistent
- Verify one exported file manually before launching a long batch

## Warnings

- This is coordinate-based automation, not an OpenRocket API integration
- A wrong calibration point can click the wrong control
- Large batches can take a long time and generate many files
- Stopping mid-run may leave OpenRocket in an intermediate state
- On macOS and Linux, desktop permissions/configuration can prevent automation if not allowed

## Safety / emergency stop

- PyAutoGUI failsafe is enabled
- Moving the mouse to the top-left corner should trigger the failsafe

## Troubleshooting

### Files are not showing up in `data/exports`

Most likely cause:

- OpenRocket is still exporting to a different folder

Fix:

1. Manually export once from OpenRocket
2. Set the folder to `data/exports`
3. Save a dummy CSV
4. Retry the batch

### The wrong field is being typed into

Most likely cause:

- Calibration is stale
- The OpenRocket window moved
- Display scaling changed

Fix:

- Re-calibrate the relevant points

### Stop did not leave OpenRocket in a clean state

This can happen if the batch stops mid-dialog.

Fix:

- Manually close the current OpenRocket dialog/result window
- Return OpenRocket to the expected starting state
- Run again

### Linux automation is unreliable

Possible causes:

- Missing Tkinter packages
- Desktop/session input restrictions
- Wayland-specific automation limitations

Fix:

- Confirm Tkinter is installed
- Confirm your desktop allows GUI automation
- If possible, test from an X11 session

## Summary

This tool is best used when:

- You want many repeated OpenRocket runs
- You are comfortable calibrating screen coordinates
- You want raw exports plus optional simplified/aggregated CSV outputs

This tool is not a substitute for checking one small test batch first.

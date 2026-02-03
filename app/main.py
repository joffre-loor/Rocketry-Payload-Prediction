from __future__ import annotations

import csv
import uuid
import random
import threading
import time
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

import pyautogui

from config import AppConfig, load_config, save_config

pyautogui.FAILSAFE = True


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title('OpenRocket Automation')
        self.resizable(False, False)
        self.config(padx=14, pady=12)

        self.config_data = load_config()
        self.stop_event = threading.Event()
        self.worker: threading.Thread | None = None

        self._build_ui()
        self._refresh_fields()

    def _build_ui(self) -> None:
        header = tk.Label(self, text='Batch Simulation Runner', font=('Segoe UI', 12, 'bold'))
        header.grid(row=0, column=0, columnspan=3, sticky='w')

        self.status_var = tk.StringVar(value='Idle')
        status = tk.Label(self, textvariable=self.status_var, fg='#444')
        status.grid(row=1, column=0, columnspan=3, sticky='w', pady=(2, 10))

        tk.Label(self, text='Batch size (max 100)').grid(row=2, column=0, sticky='w')
        self.batch_entry = tk.Entry(self, width=10)
        self.batch_entry.grid(row=2, column=1, sticky='w')

        tk.Label(self, text='Click delay (sec)').grid(row=3, column=0, sticky='w')
        self.delay_entry = tk.Entry(self, width=10)
        self.delay_entry.grid(row=3, column=1, sticky='w')

        tk.Label(self, text='Sim wait (sec)').grid(row=4, column=0, sticky='w')
        self.wait_entry = tk.Entry(self, width=10)
        self.wait_entry.grid(row=4, column=1, sticky='w')

        tk.Label(self, text='Export prefix').grid(row=5, column=0, sticky='w')
        self.export_prefix_entry = tk.Entry(self, width=20)
        self.export_prefix_entry.grid(row=5, column=1, sticky='w')

        tk.Label(self, text='Wind min/max').grid(row=6, column=0, sticky='w')
        self.wind_min_entry = tk.Entry(self, width=8)
        self.wind_min_entry.grid(row=6, column=1, sticky='w')
        self.wind_max_entry = tk.Entry(self, width=8)
        self.wind_max_entry.grid(row=6, column=2, sticky='w')

        tk.Label(self, text='Turb min/max').grid(row=7, column=0, sticky='w')
        self.turb_min_entry = tk.Entry(self, width=8)
        self.turb_min_entry.grid(row=7, column=1, sticky='w')
        self.turb_max_entry = tk.Entry(self, width=8)
        self.turb_max_entry.grid(row=7, column=2, sticky='w')

        tk.Label(self, text='Dir min/max').grid(row=8, column=0, sticky='w')
        self.dir_min_entry = tk.Entry(self, width=8)
        self.dir_min_entry.grid(row=8, column=1, sticky='w')
        self.dir_max_entry = tk.Entry(self, width=8)
        self.dir_max_entry.grid(row=8, column=2, sticky='w')

        tk.Label(self, text='Calibration').grid(row=9, column=0, sticky='w', pady=(10, 2))

        self.new_sim_btn_label = tk.StringVar(value='New simulation: not set')
        self.confirm_btn_label = tk.StringVar(value='Confirm simulation: not set')
        self.wind_btn_label = tk.StringVar(value='Avg wind speed field: not set')
        self.turb_btn_label = tk.StringVar(value='Turbulence field: not set')
        self.dir_btn_label = tk.StringVar(value='Wind direction field: not set')
        self.plot_btn_label = tk.StringVar(value='Plot/Export button: not set')
        self.export_data_btn_label = tk.StringVar(value='Export data button: not set')
        self.select_all_btn_label = tk.StringVar(value='Select all variables: not set')
        self.export_btn_label = tk.StringVar(value='Export button: not set')
        self.filename_btn_label = tk.StringVar(value='Filename field: not set')
        self.save_btn_label = tk.StringVar(value='Save button: not set')
        self.close_btn_label = tk.StringVar(value='Close button: not set')

        tk.Label(self, textvariable=self.new_sim_btn_label).grid(row=10, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set New Sim Coords', command=self._capture_new_sim).grid(row=10, column=2, sticky='e')

        tk.Label(self, textvariable=self.confirm_btn_label).grid(row=11, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Confirm Coords', command=self._capture_confirm).grid(row=11, column=2, sticky='e')

        tk.Label(self, textvariable=self.wind_btn_label).grid(row=12, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Wind Coords', command=self._capture_windspeed).grid(row=12, column=2, sticky='e')

        tk.Label(self, textvariable=self.turb_btn_label).grid(row=13, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Turb Coords', command=self._capture_turbulence).grid(row=13, column=2, sticky='e')

        tk.Label(self, textvariable=self.dir_btn_label).grid(row=14, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Dir Coords', command=self._capture_direction).grid(row=14, column=2, sticky='e')

        tk.Label(self, textvariable=self.plot_btn_label).grid(row=15, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Plot/Export', command=self._capture_plot_export).grid(row=15, column=2, sticky='e')

        tk.Label(self, textvariable=self.export_data_btn_label).grid(row=16, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Export Data', command=self._capture_export_data).grid(row=16, column=2, sticky='e')

        tk.Label(self, textvariable=self.select_all_btn_label).grid(row=17, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Select All', command=self._capture_select_all).grid(row=17, column=2, sticky='e')

        tk.Label(self, textvariable=self.export_btn_label).grid(row=18, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Export', command=self._capture_export).grid(row=18, column=2, sticky='e')

        tk.Label(self, textvariable=self.filename_btn_label).grid(row=19, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Filename', command=self._capture_filename).grid(row=19, column=2, sticky='e')

        tk.Label(self, textvariable=self.save_btn_label).grid(row=20, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Save', command=self._capture_save).grid(row=20, column=2, sticky='e')

        tk.Label(self, textvariable=self.close_btn_label).grid(row=21, column=0, columnspan=2, sticky='w')
        tk.Button(self, text='Set Close Coords', command=self._capture_close).grid(row=21, column=2, sticky='e')

        actions = tk.Frame(self)
        actions.grid(row=22, column=0, columnspan=3, pady=(12, 4), sticky='ew')
        actions.columnconfigure(0, weight=1)
        actions.columnconfigure(1, weight=1)
        actions.columnconfigure(2, weight=1)

        self.run_button = tk.Button(actions, text='Run Batch', command=self._start_run)
        self.run_button.grid(row=0, column=0, sticky='ew', padx=(0, 6))

        self.stop_button = tk.Button(actions, text='Stop', command=self._stop_run, state='disabled')
        self.stop_button.grid(row=0, column=1, sticky='ew', padx=(6, 6))

        self.aggregate_button = tk.Button(actions, text='Aggregate CSVs', command=self._aggregate_csvs)
        self.aggregate_button.grid(row=0, column=2, sticky='ew', padx=(6, 0))

        self.log = tk.Text(self, height=8, width=54, state='disabled')
        self.log.grid(row=23, column=0, columnspan=3, pady=(6, 0))

        footer = tk.Label(self, text='Tip: move mouse to top-left corner to abort (PyAutoGUI failsafe).', fg='#666')
        footer.grid(row=24, column=0, columnspan=3, sticky='w', pady=(6, 0))

    def _refresh_fields(self) -> None:
        self.batch_entry.delete(0, tk.END)
        self.batch_entry.insert(0, str(self.config_data.settings.batch_size))
        self.delay_entry.delete(0, tk.END)
        self.delay_entry.insert(0, str(self.config_data.settings.click_delay_seconds))
        self.wait_entry.delete(0, tk.END)
        self.wait_entry.insert(0, str(self.config_data.settings.simulate_wait_seconds))
        self.export_prefix_entry.delete(0, tk.END)
        self.export_prefix_entry.insert(0, self.config_data.settings.export_prefix)
        self.wind_min_entry.delete(0, tk.END)
        self.wind_min_entry.insert(0, str(self.config_data.settings.windspeed_min))
        self.wind_max_entry.delete(0, tk.END)
        self.wind_max_entry.insert(0, str(self.config_data.settings.windspeed_max))
        self.turb_min_entry.delete(0, tk.END)
        self.turb_min_entry.insert(0, str(self.config_data.settings.turbulence_min))
        self.turb_max_entry.delete(0, tk.END)
        self.turb_max_entry.insert(0, str(self.config_data.settings.turbulence_max))
        self.dir_min_entry.delete(0, tk.END)
        self.dir_min_entry.insert(0, str(self.config_data.settings.direction_min))
        self.dir_max_entry.delete(0, tk.END)
        self.dir_max_entry.insert(0, str(self.config_data.settings.direction_max))

        new_sim = self.config_data.calibration.new_sim_button
        confirm = self.config_data.calibration.confirm_sim_button
        wind = self.config_data.calibration.windspeed_field
        turb = self.config_data.calibration.turbulence_field
        direction = self.config_data.calibration.direction_field
        plot = self.config_data.calibration.plot_export_button
        export_data = self.config_data.calibration.export_data_button
        select_all = self.config_data.calibration.select_all_button
        export_btn = self.config_data.calibration.export_button
        filename = self.config_data.calibration.filename_field
        save_btn = self.config_data.calibration.save_button
        close = self.config_data.calibration.close_button
        self.new_sim_btn_label.set(f'New simulation: {new_sim if new_sim else "not set"}')
        self.confirm_btn_label.set(f'Confirm simulation: {confirm if confirm else "not set"}')
        self.wind_btn_label.set(f'Avg wind speed field: {wind if wind else "not set"}')
        self.turb_btn_label.set(f'Turbulence field: {turb if turb else "not set"}')
        self.dir_btn_label.set(f'Wind direction field: {direction if direction else "not set"}')
        self.plot_btn_label.set(f'Plot/Export button: {plot if plot else "not set"}')
        self.export_data_btn_label.set(f'Export data button: {export_data if export_data else "not set"}')
        self.select_all_btn_label.set(f'Select all variables: {select_all if select_all else "not set"}')
        self.export_btn_label.set(f'Export button: {export_btn if export_btn else "not set"}')
        self.filename_btn_label.set(f'Filename field: {filename if filename else "not set"}')
        self.save_btn_label.set(f'Save button: {save_btn if save_btn else "not set"}')
        self.close_btn_label.set(f'Close button: {close if close else "not set"}')

    def _log(self, message: str) -> None:
        self.log.configure(state='normal')
        self.log.insert(tk.END, message + '\n')
        self.log.see(tk.END)
        self.log.configure(state='disabled')

    def _capture_new_sim(self) -> None:
        self._capture_point('new_sim_button', 'Move mouse to the New simulation button now.')

    def _capture_confirm(self) -> None:
        self._capture_point('confirm_sim_button', 'Move mouse to the Confirm simulation button now.')

    def _capture_windspeed(self) -> None:
        self._capture_point('windspeed_field', 'Move mouse to the Avg wind speed field now.')

    def _capture_turbulence(self) -> None:
        self._capture_point('turbulence_field', 'Move mouse to the Turbulence intensity field now.')

    def _capture_direction(self) -> None:
        self._capture_point('direction_field', 'Move mouse to the Wind direction field now.')

    def _capture_plot_export(self) -> None:
        self._capture_point('plot_export_button', 'Move mouse to the Plot/Export button now.')

    def _capture_export_data(self) -> None:
        self._capture_point('export_data_button', 'Move mouse to the Export data button now.')

    def _capture_select_all(self) -> None:
        self._capture_point('select_all_button', 'Move mouse to the Select all variables button now.')

    def _capture_export(self) -> None:
        self._capture_point('export_button', 'Move mouse to the Export button now.')

    def _capture_filename(self) -> None:
        self._capture_point('filename_field', 'Move mouse to the Filename field now.')

    def _capture_save(self) -> None:
        self._capture_point('save_button', 'Move mouse to the Save button now.')

    def _capture_close(self) -> None:
        self._capture_point('close_button', 'Move mouse to the Close/Done button now.')

    def _capture_point(self, key: str, prompt: str) -> None:
        messagebox.showinfo('Calibration', f'{prompt}\nCapturing position in 3 seconds.')
        self.status_var.set('Capturing position...')
        self.after(3000, lambda: self._save_mouse_point(key))

    def _save_mouse_point(self, key: str) -> None:
        point = pyautogui.position()
        setattr(self.config_data.calibration, key, (point.x, point.y))
        save_config(self.config_data)
        self._refresh_fields()
        self.status_var.set('Idle')
        self._log(f'Saved {key} at {point.x}, {point.y}.')

    def _start_run(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        if not self._validate_inputs():
            return
        if not self._has_required_calibration():
            messagebox.showerror(
                'Missing calibration',
                'Please set New Sim, Confirm Simulation, Wind, Turbulence, Direction, Plot/Export, Export Data, '
                'Select All, Export, Filename, Save, and Close coordinates.'
            )
            return

        self.stop_event.clear()
        self.run_button.configure(state='disabled')
        self.stop_button.configure(state='normal')
        self.status_var.set('Running...')

        self.worker = threading.Thread(target=self._run_batch, daemon=True)
        self.worker.start()

    def _stop_run(self) -> None:
        self.stop_event.set()
        self.status_var.set('Stopping...')

    def _validate_inputs(self) -> bool:
        try:
            batch_size = int(self.batch_entry.get())
            delay = float(self.delay_entry.get())
            wait = float(self.wait_entry.get())
            wind_min = float(self.wind_min_entry.get())
            wind_max = float(self.wind_max_entry.get())
            turb_min = float(self.turb_min_entry.get())
            turb_max = float(self.turb_max_entry.get())
            dir_min = float(self.dir_min_entry.get())
            dir_max = float(self.dir_max_entry.get())
        except ValueError:
            messagebox.showerror('Invalid input', 'Please enter valid numeric values.')
            return False

        if batch_size < 1 or batch_size > 100:
            messagebox.showerror('Invalid batch size', 'Batch size must be between 1 and 100.')
            return False
        if wind_min > wind_max:
            messagebox.showerror('Invalid wind range', 'Wind min must be <= wind max.')
            return False
        if wind_min < 0 or wind_max > 10:
            messagebox.showerror('Invalid wind range', 'Wind range must be within 0 to 10.')
            return False
        if turb_min > turb_max:
            messagebox.showerror('Invalid turbulence range', 'Turbulence min must be <= turbulence max.')
            return False
        if turb_min < 0 or turb_max > 100:
            messagebox.showerror('Invalid turbulence range', 'Turbulence range must be within 0 to 100.')
            return False
        if dir_min > dir_max:
            messagebox.showerror('Invalid direction range', 'Direction min must be <= direction max.')
            return False
        if dir_min < 0 or dir_max > 360:
            messagebox.showerror('Invalid direction range', 'Direction range must be within 0 to 360.')
            return False

        export_prefix = self.export_prefix_entry.get().strip()
        if not export_prefix:
            messagebox.showerror('Invalid export prefix', 'Please provide an export prefix.')
            return False

        self.config_data.settings.batch_size = batch_size
        self.config_data.settings.click_delay_seconds = delay
        self.config_data.settings.simulate_wait_seconds = wait
        self.config_data.settings.export_prefix = export_prefix
        self.config_data.settings.windspeed_min = wind_min
        self.config_data.settings.windspeed_max = wind_max
        self.config_data.settings.turbulence_min = turb_min
        self.config_data.settings.turbulence_max = turb_max
        self.config_data.settings.direction_min = dir_min
        self.config_data.settings.direction_max = dir_max
        save_config(self.config_data)
        return True

    def _has_required_calibration(self) -> bool:
        calibration = self.config_data.calibration
        required = (
            calibration.new_sim_button,
            calibration.confirm_sim_button,
            calibration.windspeed_field,
            calibration.turbulence_field,
            calibration.direction_field,
            calibration.plot_export_button,
            calibration.export_data_button,
            calibration.select_all_button,
            calibration.export_button,
            calibration.filename_field,
            calibration.save_button,
            calibration.close_button,
        )
        return all(required)

    def _fill_field(self, point: tuple[int, int], value: str, delay: float) -> None:
        pyautogui.click(point[0], point[1])
        time.sleep(delay)
        pyautogui.hotkey('ctrl', 'a')
        pyautogui.typewrite(value, interval=0.02)
        time.sleep(delay)

    def _ensure_export_dirs(self) -> None:
        export_dir = Path('data/exports')
        aggregate_dir = Path(self.config_data.settings.aggregate_directory)
        export_dir.mkdir(parents=True, exist_ok=True)
        aggregate_dir.mkdir(parents=True, exist_ok=True)

    def _build_export_path(self, index: int) -> Path:
        prefix = self.config_data.settings.export_prefix
        unique = uuid.uuid4().hex
        filename = f'{prefix}{index:03d}_{unique}.csv'
        return Path(filename)

    def _export_data(self, export_path: Path, delay: float) -> None:
        plot_point = self.config_data.calibration.plot_export_button
        export_data_point = self.config_data.calibration.export_data_button
        select_all_point = self.config_data.calibration.select_all_button
        export_point = self.config_data.calibration.export_button
        filename_point = self.config_data.calibration.filename_field
        save_point = self.config_data.calibration.save_button

        pyautogui.click(plot_point[0], plot_point[1])
        time.sleep(delay)
        pyautogui.click(export_data_point[0], export_data_point[1])
        time.sleep(delay)
        pyautogui.click(select_all_point[0], select_all_point[1])
        time.sleep(delay)
        pyautogui.click(export_point[0], export_point[1])
        time.sleep(delay)
        # OpenRocket export dialog expects a filename, not a full path.
        self._fill_field(filename_point, export_path.name, delay)
        pyautogui.click(save_point[0], save_point[1])
        time.sleep(delay)

    def _aggregate_csvs(self) -> None:
        export_dir = Path("data/exports")
        aggregate_dir = Path(self.config_data.settings.aggregate_directory)
        if not export_dir.exists():
            messagebox.showerror('Missing export folder', 'Export folder does not exist yet.')
            return

        csv_files = sorted(export_dir.glob('*.csv'))
        if not csv_files:
            messagebox.showerror('No CSV files', 'No CSV files found to aggregate.')
            return

        aggregate_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = aggregate_dir / f'aggregate_{timestamp}.csv'

        header: list[str] | None = None
        rows: list[list[str]] = []

        for csv_file in csv_files:
            file_header, file_data = self._parse_export_csv(csv_file)
            if not file_header or not file_data:
                self._log(f'No data found in {csv_file.name}, skipping file.')
                continue

            if header is None:
                header = file_header
            elif file_header != header:
                self._log(f'Header mismatch in {csv_file.name}, skipping file.')
                continue

            rows.extend(file_data)

        if header is None:
            messagebox.showerror('Aggregation failed', 'No usable CSV data found.')
            return

        with output_path.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            writer.writerows(rows)

        self._log(f'Aggregated {len(rows)} rows to {output_path}.')

    def _parse_export_csv(self, csv_file: Path) -> tuple[list[str] | None, list[list[str]]]:
        header: list[str] | None = None
        data_lines: list[str] = []

        with csv_file.open('r', encoding='utf-8', errors='replace') as handle:
            for line in handle:
                stripped = line.strip()
                if not stripped:
                    continue
                if stripped.startswith('#'):
                    if ',' in stripped and 'Time' in stripped:
                        header_line = stripped.lstrip('#').strip()
                        header = next(csv.reader([header_line]))
                    continue
                data_lines.append(stripped)

        if header is None or not data_lines:
            return None, []

        data_rows = [row for row in csv.reader(data_lines) if row]
        return header, data_rows

    def _run_batch(self) -> None:
        batch_size = self.config_data.settings.batch_size
        delay = self.config_data.settings.click_delay_seconds
        wait = self.config_data.settings.simulate_wait_seconds
        wind_min = self.config_data.settings.windspeed_min
        wind_max = self.config_data.settings.windspeed_max
        turb_min = self.config_data.settings.turbulence_min
        turb_max = self.config_data.settings.turbulence_max
        dir_min = self.config_data.settings.direction_min
        dir_max = self.config_data.settings.direction_max
        new_sim_point = self.config_data.calibration.new_sim_button
        confirm_point = self.config_data.calibration.confirm_sim_button
        wind_point = self.config_data.calibration.windspeed_field
        turb_point = self.config_data.calibration.turbulence_field
        dir_point = self.config_data.calibration.direction_field
        close_point = self.config_data.calibration.close_button

        self._ensure_export_dirs()

        for i in range(1, batch_size + 1):
            if self.stop_event.is_set():
                break

            self._log(f'Running simulation {i}/{batch_size}...')
            pyautogui.click(new_sim_point[0], new_sim_point[1])
            time.sleep(delay)
            self._fill_field(wind_point, f'{random.uniform(wind_min, wind_max):.2f}', delay)
            self._fill_field(turb_point, f'{random.uniform(turb_min, turb_max):.2f}', delay)
            self._fill_field(dir_point, f'{random.uniform(dir_min, dir_max):.2f}', delay)
            pyautogui.click(confirm_point[0], confirm_point[1])
            time.sleep(delay)
            time.sleep(wait)
            self._export_data(self._build_export_path(i), delay)
            pyautogui.click(close_point[0], close_point[1])
            time.sleep(delay)

        self._finish_run()

    def _finish_run(self) -> None:
        self.stop_event.clear()
        self.run_button.configure(state='normal')
        self.stop_button.configure(state='disabled')
        self.status_var.set('Idle')
        self._log('Batch complete.')


if __name__ == '__main__':
    app = App()
    app.mainloop()

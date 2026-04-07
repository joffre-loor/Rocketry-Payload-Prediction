from __future__ import annotations

import csv
import platform
import random
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

import pyautogui

from config import AppConfig, load_config, save_config

pyautogui.FAILSAFE = True

DEFAULT_EXPORT_COLUMNS = """
Time (s)
Altitude (m)
Altitude above sea level (m)
Vertical velocity (m/s)
Total velocity (m/s)
Vertical acceleration (m/s²)
Total acceleration (m/s²)
Position East of launch (m)
Position North of launch (m)
Lateral distance (m)
Lateral direction (°)
Lateral velocity (m/s)
Lateral acceleration (m/s²)
Latitude (° N)
Longitude (° E)
Angle of attack (°)
Roll rate (°/s)
Pitch rate (°/s)
Yaw rate (°/s)
Vertical orientation (zenith) (°)
Lateral orientation (azimuth) (°)
Mass (g)
Motor mass (g)
Longitudinal moment of inertia (kg·m²)
Rotational moment of inertia (kg·m²)
Gravitational acceleration (m/s²)
CP location (cm)
CG location (cm)
Stability margin calibers ()
Thrust (N)
Thrust-to-weight ratio ()
Drag force (N)
Drag coefficient ()
Friction drag coefficient ()
Pressure drag coefficient ()
Base drag coefficient ()
Axial drag coefficient ()
Normal force coefficient ()
Pitch moment coefficient ()
Yaw moment coefficient ()
Side force coefficient ()
Roll moment coefficient ()
Roll forcing coefficient ()
Roll damping coefficient ()
Pitch damping coefficient ()
Wind velocity (m/s)
Wind direction (°)
Air temperature (°C)
Air pressure (mbar)
Air density (g/cm³)
Speed of sound (m/s)
Mach number ()
Reynolds number ()
Reference length (cm)
Reference area (cm²)
Simulation time step (s)
Computation time (s)
Coriolis acceleration (m/s²)
Corrective moment coefficient ()
""".strip().splitlines()

ADVANCED_FIELD_SPECS = (
    {
        'setting_base': 'wind_stddev',
        'label': 'Wind std dev (m/s)',
        'short_label': 'Wind std dev',
        'calibration_key': 'wind_stddev_field',
        'bounds': (0.0, None),
        'format': '{:.2f}',
        'prompt': 'Move mouse to the Standard deviation field now.',
    },
    {
        'setting_base': 'temperature',
        'label': 'Temperature (°C)',
        'short_label': 'Temperature',
        'calibration_key': 'temperature_field',
        'bounds': (-20.0, 35.0),
        'format': '{:.2f}',
        'prompt': 'Move mouse to the Temperature field now.',
    },
    {
        'setting_base': 'pressure',
        'label': 'Pressure (mbar)',
        'short_label': 'Pressure',
        'calibration_key': 'pressure_field',
        'bounds': (950.0, 1050.0),
        'format': '{:.2f}',
        'prompt': 'Move mouse to the Pressure field now.',
    },
    {
        'setting_base': 'latitude',
        'label': 'Latitude (°)',
        'short_label': 'Latitude',
        'calibration_key': 'latitude_field',
        'bounds': (-90.0, 90.0),
        'format': '{:.5f}',
        'prompt': 'Move mouse to the Latitude field now.',
    },
    {
        'setting_base': 'longitude',
        'label': 'Longitude (°)',
        'short_label': 'Longitude',
        'calibration_key': 'longitude_field',
        'bounds': (-180.0, 180.0),
        'format': '{:.5f}',
        'prompt': 'Move mouse to the Longitude field now.',
    },
    {
        'setting_base': 'launch_altitude',
        'label': 'Launch altitude (m)',
        'short_label': 'Launch altitude',
        'calibration_key': 'launch_altitude_field',
        'bounds': (0.0, 1000.0),
        'format': '{:.2f}',
        'prompt': 'Move mouse to the Launch altitude field now.',
    },
    {
        'setting_base': 'rod_length',
        'label': 'Launch rod length (cm)',
        'short_label': 'Rod length',
        'calibration_key': 'rod_length_field',
        'bounds': (0.0, 500.0),
        'format': '{:.2f}',
        'prompt': 'Move mouse to the Launch rod length field now.',
    },
    {
        'setting_base': 'rod_angle',
        'label': 'Launch rod angle (°)',
        'short_label': 'Rod angle',
        'calibration_key': 'rod_angle_field',
        'bounds': (-60.0, 60.0),
        'format': '{:.2f}',
        'prompt': 'Move mouse to the Launch rod angle field now.',
    },
    {
        'setting_base': 'rod_direction',
        'label': 'Launch rod direction (°)',
        'short_label': 'Rod direction',
        'calibration_key': 'rod_direction_field',
        'bounds': (0.0, 359.0),
        'format': '{:.2f}',
        'prompt': 'Move mouse to the Launch rod direction field now.',
    },
)

COLORS = {
    'bg': '#eef4f2',
    'surface': '#ffffff',
    'surface_alt': '#f5f9f7',
    'border': '#d7e0dc',
    'text': '#1f2d29',
    'muted': '#677972',
    'accent': '#537f77',
    'accent_hover': '#466c65',
    'accent_soft': '#dfe9e5',
    'accent_deep': '#385951',
    'danger': '#cb7a73',
    'danger_hover': '#b96a63',
    'entry': '#ffffff',
    'log_bg': '#f3f7f5',
}

PRE_RUN_COUNTDOWN_SECONDS = 3


def canonicalize_column_name(name: str) -> str:
    cleaned = name.replace('\ufeff', '').replace('\u200b', '').strip()
    return ' '.join(cleaned.split())


def parse_export_csv(csv_file: Path) -> tuple[list[str] | None, list[list[str]]]:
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
                    raw_header = next(csv.reader([header_line]))
                    header = [column.strip() for column in raw_header]
                continue
            data_lines.append(stripped)

    if header is None or not data_lines:
        return None, []

    data_rows = [row for row in csv.reader(data_lines) if row]
    return header, data_rows


def build_column_projection(
    header: list[str],
    selected_columns: list[str],
) -> tuple[list[str], list[int | None], list[str]]:
    if not selected_columns:
        return header, list(range(len(header))), []

    index_by_name = {canonicalize_column_name(name): idx for idx, name in enumerate(header)}
    projected_header: list[str] = []
    projected_indices: list[int | None] = []
    missing_columns: list[str] = []

    for column in selected_columns:
        projected_header.append(column)
        column_index = index_by_name.get(canonicalize_column_name(column))
        projected_indices.append(column_index)
        if column_index is None:
            missing_columns.append(column)

    return projected_header, projected_indices, missing_columns


def project_rows(rows: list[list[str]], projected_indices: list[int | None]) -> list[list[str]]:
    projected_rows: list[list[str]] = []
    for row in rows:
        projected_rows.append([
            row[index] if index is not None and index < len(row) else ''
            for index in projected_indices
        ])
    return projected_rows


class RunStopped(Exception):
    pass


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title('OpenRocket Automation')
        self.geometry('1240x940')
        self.minsize(1120, 820)
        self.configure(bg=COLORS['bg'])
        self.ui_thread_id = threading.get_ident()

        self.config_data = load_config()
        self.stop_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.pending_start = False
        self.countdown_after_id: str | None = None
        self.select_all_hotkey = ('command', 'a') if platform.system() == 'Darwin' else ('ctrl', 'a')

        self._configure_theme()
        self._build_ui()
        self._bind_mousewheel_support()
        self._refresh_fields()

    def _configure_theme(self) -> None:
        style = ttk.Style(self)
        if 'clam' in style.theme_names():
            style.theme_use('clam')

        self.option_add('*Font', '{Segoe UI} 10')

        style.configure('App.TFrame', background=COLORS['bg'])
        style.configure('Card.TFrame', background=COLORS['surface'])
        style.configure(
            'Panel.TFrame',
            background=COLORS['surface'],
            borderwidth=1,
            relief='solid',
        )
        style.configure(
            'Hero.TFrame',
            background=COLORS['surface'],
            borderwidth=1,
            relief='solid',
        )
        style.configure(
            'Stat.TFrame',
            background=COLORS['surface_alt'],
            borderwidth=1,
            relief='solid',
        )
        style.configure(
            'Card.TLabelframe',
            background=COLORS['surface'],
            borderwidth=1,
            relief='solid',
        )
        style.configure(
            'Card.TLabelframe.Label',
            background=COLORS['surface'],
            foreground=COLORS['text'],
            font=('Segoe UI Semibold', 10),
        )
        style.configure(
            'HeaderTitle.TLabel',
            background=COLORS['surface'],
            foreground=COLORS['text'],
            font=('Segoe UI Semibold', 21),
        )
        style.configure(
            'HeaderSub.TLabel',
            background=COLORS['surface'],
            foreground=COLORS['muted'],
            font=('Segoe UI', 10),
        )
        style.configure(
            'HeroEyebrow.TLabel',
            background=COLORS['surface'],
            foreground=COLORS['accent'],
            font=('Segoe UI Semibold', 9),
        )
        style.configure(
            'Status.TLabel',
            background=COLORS['accent_soft'],
            foreground=COLORS['accent_deep'],
            font=('Segoe UI Semibold', 10),
            padding=(12, 8),
        )
        style.configure('Card.TLabel', background=COLORS['surface'], foreground=COLORS['text'])
        style.configure('MutedCard.TLabel', background=COLORS['surface'], foreground=COLORS['muted'])
        style.configure('MutedRoot.TLabel', background=COLORS['bg'], foreground=COLORS['muted'])
        style.configure(
            'PanelTitle.TLabel',
            background=COLORS['surface'],
            foreground=COLORS['text'],
            font=('Segoe UI Semibold', 13),
        )
        style.configure(
            'PanelSub.TLabel',
            background=COLORS['surface'],
            foreground=COLORS['muted'],
            font=('Segoe UI', 9),
        )
        style.configure(
            'StatValue.TLabel',
            background=COLORS['surface_alt'],
            foreground=COLORS['text'],
            font=('Segoe UI Semibold', 17),
        )
        style.configure(
            'StatLabel.TLabel',
            background=COLORS['surface_alt'],
            foreground=COLORS['muted'],
            font=('Segoe UI', 9),
        )
        style.configure(
            'Value.TLabel',
            background=COLORS['surface_alt'],
            foreground=COLORS['text'],
            padding=(12, 8),
        )
        style.configure(
            'Primary.TButton',
            background=COLORS['accent'],
            foreground='#ffffff',
            borderwidth=0,
            padding=(14, 10),
        )
        style.map(
            'Primary.TButton',
            background=[('active', COLORS['accent_hover']), ('pressed', COLORS['accent_hover'])],
            foreground=[('disabled', '#f7f9f8')],
        )
        style.configure(
            'Secondary.TButton',
            background=COLORS['surface_alt'],
            foreground=COLORS['text'],
            borderwidth=0,
            padding=(14, 10),
        )
        style.map(
            'Secondary.TButton',
            background=[('active', '#e2ece8'), ('pressed', '#d8e7e2')],
        )
        style.configure(
            'Danger.TButton',
            background=COLORS['danger'],
            foreground='#ffffff',
            borderwidth=0,
            padding=(12, 9),
        )
        style.map(
            'Danger.TButton',
            background=[('active', COLORS['danger_hover']), ('pressed', COLORS['danger_hover'])],
        )
        style.configure(
            'App.TEntry',
            fieldbackground=COLORS['entry'],
            foreground=COLORS['text'],
            insertcolor=COLORS['text'],
            padding=6,
        )
        style.configure('App.TNotebook', background=COLORS['bg'], borderwidth=0, tabmargins=(0, 0, 0, 0))
        style.configure(
            'App.TNotebook.Tab',
            padding=(20, 12),
            background='#e7efec',
            foreground=COLORS['muted'],
            borderwidth=1,
            lightcolor='#e7efec',
            darkcolor='#e7efec',
            bordercolor=COLORS['border'],
        )
        style.map(
            'App.TNotebook.Tab',
            background=[('selected', COLORS['surface']), ('active', COLORS['surface'])],
            foreground=[('selected', COLORS['text']), ('active', COLORS['text'])],
            padding=[('selected', (20, 12)), ('active', (20, 12))],
            lightcolor=[('selected', COLORS['surface']), ('active', COLORS['surface'])],
            darkcolor=[('selected', COLORS['surface']), ('active', COLORS['surface'])],
            bordercolor=[('selected', COLORS['border']), ('active', COLORS['border'])],
        )

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.rowconfigure(2, weight=1)

        header = ttk.Frame(self, style='App.TFrame', padding=(18, 18, 18, 10))
        header.grid(row=0, column=0, sticky='ew')
        header.columnconfigure(0, weight=1)

        hero = ttk.Frame(header, style='Hero.TFrame', padding=(22, 18))
        hero.grid(row=0, column=0, sticky='ew')
        hero.columnconfigure(0, weight=1)
        title_block = ttk.Frame(hero, style='Card.TFrame')
        title_block.grid(row=0, column=0, sticky='w')
        ttk.Label(title_block, text='OPENROCKET AUTOMATION', style='HeroEyebrow.TLabel').grid(row=0, column=0, sticky='w')
        ttk.Label(title_block, text='Run batches with cleaner controls', style='HeaderTitle.TLabel').grid(
            row=1,
            column=0,
            sticky='w',
            pady=(2, 0),
        )
        ttk.Label(
            title_block,
            text='Organize launch inputs, advanced ranges, calibration points, and exports without digging through one long utility form.',
            style='HeaderSub.TLabel',
            wraplength=760,
            justify='left',
        ).grid(row=2, column=0, sticky='w', pady=(6, 0))

        self.status_var = tk.StringVar(value='Idle')
        ttk.Label(hero, textvariable=self.status_var, style='Status.TLabel').grid(row=0, column=1, sticky='ne')

        summary = ttk.Frame(header, style='App.TFrame')
        summary.grid(row=1, column=0, sticky='ew', pady=(12, 0))
        for column in range(4):
            summary.columnconfigure(column, weight=1)

        self.summary_batch_var = tk.StringVar(value='0 runs')
        self.summary_columns_var = tk.StringVar(value='All columns')
        self.summary_advanced_var = tk.StringVar(value='No advanced fields')
        self.summary_ready_var = tk.StringVar(value='0 / 12 ready')

        self._create_stat_card(summary, 0, 'Batch', self.summary_batch_var)
        self._create_stat_card(summary, 1, 'Columns', self.summary_columns_var)
        self._create_stat_card(summary, 2, 'Advanced', self.summary_advanced_var)
        self._create_stat_card(summary, 3, 'Required ready', self.summary_ready_var)

        self.notebook = ttk.Notebook(self, style='App.TNotebook')
        self.notebook.grid(row=1, column=0, sticky='nsew', padx=18, pady=(0, 12))

        run_tab = self._build_scrollable_tab('Run Setup')
        data_tab = self._build_scrollable_tab('Output')
        required_tab = self._build_scrollable_tab('Required Calibration')
        advanced_tab = self._build_scrollable_tab('Advanced Fields')

        run_tab.columnconfigure(0, weight=1)
        run_tab.columnconfigure(1, weight=1)
        data_tab.columnconfigure(0, weight=1)
        required_tab.columnconfigure(0, weight=1)
        advanced_tab.columnconfigure(0, weight=1)

        run_frame = self._create_section_card(
            run_tab,
            row=0,
            column=0,
            title='Run Settings',
            description='Core batch controls and timing for each automation run.',
            padx=(0, 12),
        )
        run_frame.columnconfigure(1, weight=1)

        self._build_labeled_entry(run_frame, 0, 'Batch size (positive integer)')
        self.batch_entry = self._last_built_entry
        self._build_labeled_entry(run_frame, 1, 'Click delay (sec)')
        self.delay_entry = self._last_built_entry
        self._build_labeled_entry(run_frame, 2, 'Simulation wait (sec)')
        self.wait_entry = self._last_built_entry
        self._build_labeled_entry(run_frame, 3, 'Export prefix', width=22, pady=(0, 0))
        self.export_prefix_entry = self._last_built_entry

        ranges_frame = self._create_section_card(
            run_tab,
            row=0,
            column=1,
            title='Primary Randomization',
            description='These wind values are applied on every simulation.',
        )
        ranges_frame.columnconfigure(1, weight=1)
        ranges_frame.columnconfigure(2, weight=1)

        ttk.Label(ranges_frame, text='Field', style='MutedCard.TLabel').grid(row=0, column=0, sticky='w', pady=(0, 8))
        ttk.Label(ranges_frame, text='Min', style='MutedCard.TLabel').grid(row=0, column=1, sticky='w', pady=(0, 8))
        ttk.Label(ranges_frame, text='Max', style='MutedCard.TLabel').grid(row=0, column=2, sticky='w', pady=(0, 8))
        self._build_range_row(ranges_frame, 1, 'Average windspeed (m/s)', 'wind')
        self.wind_min_entry, self.wind_max_entry = self.range_entries['wind']
        self._build_range_row(ranges_frame, 2, 'Turbulence (%)', 'turb')
        self.turb_min_entry, self.turb_max_entry = self.range_entries['turb']
        self._build_range_row(ranges_frame, 3, 'Wind direction (deg)', 'dir', pady=(0, 0))
        self.dir_min_entry, self.dir_max_entry = self.range_entries['dir']

        overview_frame = self._create_section_card(
            run_tab,
            row=1,
            column=0,
            title='Workflow',
            description='The app is split by task so you do not have to manage everything from one screen.',
            columnspan=2,
        )
        overview_frame.columnconfigure(0, weight=1)
        ttk.Label(
            overview_frame,
            text='Use the Output tab for CSV selection and post-processing. Use Required Calibration for must-have coordinates. Use Advanced Fields for extra randomized inputs and optional calibration points.',
            style='MutedCard.TLabel',
            wraplength=960,
            justify='left',
        ).grid(row=0, column=0, sticky='w')

        notes_frame = self._create_section_card(
            run_tab,
            row=2,
            column=0,
            title='Operational Notes',
            description='These settings depend on OpenRocket checkboxes staying in the expected state.',
            columnspan=2,
        )
        ttk.Label(
            notes_frame,
            text='Temperature and pressure automation require ISA to be unchecked. Launch rod direction requires the up-wind/down-wind checkbox to be unchecked.',
            style='MutedCard.TLabel',
            wraplength=920,
            justify='left',
        ).grid(row=0, column=0, sticky='w')

        output_frame = self._create_section_card(
            data_tab,
            row=0,
            column=0,
            title='CSV Selection',
            description='Choose which OpenRocket columns to keep in simplified and aggregated files.',
        )
        output_frame.columnconfigure(0, weight=1)
        self.selected_columns_var = tk.StringVar(value='Selected columns: all columns')
        ttk.Label(
            output_frame,
            text='Pick which OpenRocket columns to keep when simplifying and aggregating.',
            style='MutedCard.TLabel',
            wraplength=960,
            justify='left',
        ).grid(row=0, column=0, sticky='w')
        ttk.Label(
            output_frame,
            textvariable=self.selected_columns_var,
            style='Value.TLabel',
            wraplength=960,
            justify='left',
        ).grid(row=1, column=0, sticky='ew', pady=(10, 12))
        ttk.Button(output_frame, text='Select Columns', command=self._open_column_selector, style='Secondary.TButton').grid(
            row=2,
            column=0,
            sticky='w',
        )

        export_actions = self._create_section_card(
            data_tab,
            row=1,
            column=0,
            title='Output Actions',
            description='Run cleanup steps without leaving the app.',
        )
        export_actions.columnconfigure(0, weight=1)
        export_actions.columnconfigure(1, weight=1)
        ttk.Button(export_actions, text='Simplify CSVs', command=self._simplify_csvs, style='Secondary.TButton').grid(
            row=0,
            column=0,
            sticky='ew',
            padx=(0, 8),
        )
        ttk.Button(export_actions, text='Aggregate CSVs', command=self._aggregate_csvs, style='Secondary.TButton').grid(
            row=0,
            column=1,
            sticky='ew',
            padx=(8, 0),
        )

        paths_frame = self._create_section_card(
            data_tab,
            row=2,
            column=0,
            title='Folders',
            description='Generated files stay inside the project data directories.',
        )
        paths_frame.columnconfigure(0, weight=1)
        ttk.Label(
            paths_frame,
            text='Exports: data/exports\nSimplified files: data/filtered\nAggregated files: data/aggregate',
            style='MutedCard.TLabel',
            justify='left',
        ).grid(row=0, column=0, sticky='w')

        required_intro = self._create_section_card(
            required_tab,
            row=0,
            column=0,
            title='Required Points',
            description='These coordinates are always required before a batch can start.',
        )
        ttk.Label(
            required_intro,
            text='Capture these once, then update them whenever OpenRocket or display scaling changes.',
            style='MutedCard.TLabel',
            wraplength=960,
            justify='left',
        ).grid(row=0, column=0, sticky='w')

        required_frame = self._create_section_card(
            required_tab,
            row=1,
            column=0,
            title='Required Calibration Points',
            description='Every one of these must be ready before the Run button is allowed to proceed.',
        )
        required_frame.columnconfigure(1, weight=1)

        self.new_sim_btn_label = tk.StringVar(value='not set')
        self.confirm_btn_label = tk.StringVar(value='not set')
        self.wind_btn_label = tk.StringVar(value='not set')
        self.turb_btn_label = tk.StringVar(value='not set')
        self.dir_btn_label = tk.StringVar(value='not set')
        self.plot_btn_label = tk.StringVar(value='not set')
        self.export_data_btn_label = tk.StringVar(value='not set')
        self.select_all_btn_label = tk.StringVar(value='not set')
        self.export_btn_label = tk.StringVar(value='not set')
        self.filename_btn_label = tk.StringVar(value='not set')
        self.save_btn_label = tk.StringVar(value='not set')
        self.close_btn_label = tk.StringVar(value='not set')

        required_rows = (
            ('New simulation', self.new_sim_btn_label, self._capture_new_sim),
            ('Confirm simulation', self.confirm_btn_label, self._capture_confirm),
            ('Avg wind speed field', self.wind_btn_label, self._capture_windspeed),
            ('Turbulence field', self.turb_btn_label, self._capture_turbulence),
            ('Wind direction field', self.dir_btn_label, self._capture_direction),
            ('Plot/Export button', self.plot_btn_label, self._capture_plot_export),
            ('Export data button', self.export_data_btn_label, self._capture_export_data),
            ('Select all variables', self.select_all_btn_label, self._capture_select_all),
            ('Export button', self.export_btn_label, self._capture_export),
            ('Filename field', self.filename_btn_label, self._capture_filename),
            ('Save button', self.save_btn_label, self._capture_save),
            ('Close button', self.close_btn_label, self._capture_close),
        )
        for row_index, (title, value_var, command) in enumerate(required_rows):
            self._build_calibration_row(required_frame, row_index, title, value_var, command)

        advanced_notes = self._create_section_card(
            advanced_tab,
            row=0,
            column=0,
            title='How Advanced Fields Work',
            description='Use these only when you want to randomize more than the core wind inputs.',
        )
        ttk.Label(
            advanced_notes,
            text='Leave a min/max pair blank to ignore that field. Set min=max if you want a fixed value instead of a randomized one.',
            style='MutedCard.TLabel',
            wraplength=960,
            justify='left',
        ).grid(row=0, column=0, sticky='w')
        self.advanced_fields_var = tk.StringVar(value='Advanced fields: none configured')
        ttk.Label(
            advanced_notes,
            textvariable=self.advanced_fields_var,
            style='Value.TLabel',
            wraplength=960,
            justify='left',
        ).grid(row=1, column=0, sticky='ew', pady=(12, 0))

        advanced_ranges = self._create_section_card(
            advanced_tab,
            row=1,
            column=0,
            title='Advanced Randomized Fields',
            description='These ranges are optional and are applied only if you configure them.',
        )
        advanced_ranges.columnconfigure(1, weight=1)
        advanced_ranges.columnconfigure(2, weight=1)
        ttk.Label(advanced_ranges, text='Field', style='MutedCard.TLabel').grid(row=0, column=0, sticky='w', pady=(0, 8))
        ttk.Label(advanced_ranges, text='Min', style='MutedCard.TLabel').grid(row=0, column=1, sticky='w', pady=(0, 8))
        ttk.Label(advanced_ranges, text='Max', style='MutedCard.TLabel').grid(row=0, column=2, sticky='w', pady=(0, 8))
        self.advanced_range_vars: dict[str, tuple[tk.StringVar, tk.StringVar]] = {}
        for row_index, spec in enumerate(ADVANCED_FIELD_SPECS, start=1):
            min_var = tk.StringVar()
            max_var = tk.StringVar()
            self.advanced_range_vars[spec['setting_base']] = (min_var, max_var)
            ttk.Label(advanced_ranges, text=spec['label'], style='Card.TLabel').grid(
                row=row_index,
                column=0,
                sticky='w',
                pady=(0, 12 if row_index < len(ADVANCED_FIELD_SPECS) else 0),
            )
            ttk.Entry(advanced_ranges, textvariable=min_var, width=14, style='App.TEntry').grid(
                row=row_index,
                column=1,
                sticky='ew',
                padx=(0, 10),
                pady=(0, 12 if row_index < len(ADVANCED_FIELD_SPECS) else 0),
            )
            ttk.Entry(advanced_ranges, textvariable=max_var, width=14, style='App.TEntry').grid(
                row=row_index,
                column=2,
                sticky='ew',
                pady=(0, 12 if row_index < len(ADVANCED_FIELD_SPECS) else 0),
            )
        ttk.Button(
            advanced_ranges,
            text='Save Advanced Settings',
            command=self._save_advanced_ranges_from_ui,
            style='Secondary.TButton',
        ).grid(row=len(ADVANCED_FIELD_SPECS) + 1, column=0, columnspan=3, sticky='w')

        optional_frame = self._create_section_card(
            advanced_tab,
            row=2,
            column=0,
            title='Optional Advanced Field Points',
            description='Only calibrate the extra fields you actually plan to randomize.',
        )
        optional_frame.columnconfigure(1, weight=1)

        ttk.Label(
            optional_frame,
            text='Once ranges are configured, any missing calibration point here will block the run until it is captured.',
            style='MutedCard.TLabel',
            wraplength=900,
            justify='left',
        ).grid(row=0, column=0, columnspan=3, sticky='w', pady=(0, 12))

        self.advanced_calibration_vars: dict[str, tk.StringVar] = {}
        for row_index, spec in enumerate(ADVANCED_FIELD_SPECS, start=1):
            value_var = tk.StringVar(value='not set')
            self.advanced_calibration_vars[spec['setting_base']] = value_var
            self._build_calibration_row(
                optional_frame,
                row_index,
                spec['label'],
                value_var,
                lambda field_spec=spec: self._capture_advanced_field(field_spec, self._refresh_fields),
            )

        log_frame = ttk.LabelFrame(self, text='Run Log', style='Card.TLabelframe', padding=12)
        log_frame.grid(row=2, column=0, sticky='nsew', padx=18)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log = scrolledtext.ScrolledText(
            log_frame,
            height=10,
            wrap='word',
            relief='flat',
            borderwidth=0,
            highlightthickness=0,
            bg=COLORS['log_bg'],
            fg=COLORS['text'],
            insertbackground=COLORS['text'],
            font=('Consolas', 10),
        )
        self.log.grid(row=0, column=0, sticky='nsew')
        self.log.configure(state='disabled')

        actions = ttk.Frame(self, style='App.TFrame', padding=(18, 12, 18, 0))
        actions.grid(row=3, column=0, sticky='ew')
        actions.columnconfigure(0, weight=1)
        actions.columnconfigure(1, weight=1)
        actions.columnconfigure(2, weight=1)

        self.run_button = ttk.Button(actions, text='Run Batch', command=self._start_run, style='Primary.TButton')
        self.run_button.grid(row=0, column=0, sticky='ew', padx=(0, 6))

        self.stop_button = ttk.Button(actions, text='Stop', command=self._stop_run, style='Danger.TButton', state='disabled')
        self.stop_button.grid(row=0, column=1, sticky='ew', padx=6)

        self.filter_button = ttk.Button(actions, text='Simplify CSVs', command=self._simplify_csvs, style='Secondary.TButton')
        self.filter_button.grid(row=0, column=2, sticky='ew', padx=6)

        footer = ttk.Label(
            self,
            text='Tip: moving the mouse to the top-left corner still triggers the PyAutoGUI failsafe.',
            style='MutedRoot.TLabel',
            padding=(18, 8, 18, 18),
        )
        footer.grid(row=4, column=0, sticky='w')

    def _bind_mousewheel_support(self) -> None:
        self.bind_all('<MouseWheel>', self._handle_mousewheel, add='+')
        self.bind_all('<Button-4>', self._handle_mousewheel_linux, add='+')
        self.bind_all('<Button-5>', self._handle_mousewheel_linux, add='+')

    def _handle_mousewheel(self, event: tk.Event) -> str | None:
        target = self._find_vertical_scroll_target(event.widget)
        if target is None:
            return None

        delta = event.delta
        if delta == 0:
            return None

        units = -1 * int(delta / 120) if abs(delta) >= 120 else (-1 if delta > 0 else 1)
        target.yview_scroll(units, 'units')
        return 'break'

    def _handle_mousewheel_linux(self, event: tk.Event) -> str | None:
        target = self._find_vertical_scroll_target(event.widget)
        if target is None:
            return None

        units = -1 if event.num == 4 else 1
        target.yview_scroll(units, 'units')
        return 'break'

    def _find_vertical_scroll_target(self, widget: tk.Misc | None) -> object | None:
        current = widget
        while current is not None:
            if isinstance(current, (tk.Listbox, tk.Text, tk.Canvas)):
                return current
            current = current.master
        return None

    def _create_stat_card(self, parent: ttk.Frame, column: int, label: str, value_var: tk.StringVar) -> None:
        card = ttk.Frame(parent, style='Stat.TFrame', padding=(16, 14))
        card.grid(row=0, column=column, sticky='ew', padx=(0 if column == 0 else 6, 0 if column == 3 else 6))
        card.columnconfigure(0, weight=1)
        ttk.Label(card, text=label, style='StatLabel.TLabel').grid(row=0, column=0, sticky='w')
        ttk.Label(card, textvariable=value_var, style='StatValue.TLabel').grid(row=1, column=0, sticky='w', pady=(8, 0))

    def _create_section_card(
        self,
        parent: ttk.Frame,
        *,
        title: str,
        description: str,
        row: int | None = None,
        column: int | None = None,
        columnspan: int = 1,
        padx: tuple[int, int] = (0, 0),
    ) -> ttk.Frame:
        card = ttk.Frame(parent, style='Panel.TFrame', padding=(20, 18))
        if row is not None and column is not None:
            card.grid(row=row, column=column, columnspan=columnspan, sticky='nsew', padx=padx, pady=(0, 12))
        card.columnconfigure(0, weight=1)
        ttk.Label(card, text=title, style='PanelTitle.TLabel').grid(row=0, column=0, sticky='w')
        ttk.Label(
            card,
            text=description,
            style='PanelSub.TLabel',
            wraplength=940,
            justify='left',
        ).grid(row=1, column=0, sticky='w', pady=(4, 12))
        ttk.Separator(card, orient='horizontal').grid(row=2, column=0, sticky='ew', pady=(0, 14))
        body = ttk.Frame(card, style='Card.TFrame')
        body.grid(row=3, column=0, sticky='nsew')
        return body

    def _build_calibration_row(
        self,
        parent: ttk.Frame,
        row_index: int,
        title: str,
        value_var: tk.StringVar,
        command: object,
    ) -> None:
        ttk.Label(parent, text=title, style='Card.TLabel').grid(row=row_index, column=0, sticky='w', pady=4)
        ttk.Label(parent, textvariable=value_var, style='Value.TLabel').grid(
            row=row_index,
            column=1,
            sticky='ew',
            padx=(10, 10),
            pady=4,
        )
        ttk.Button(parent, text='Set Coords', command=command, style='Secondary.TButton').grid(
            row=row_index,
            column=2,
            sticky='e',
            pady=4,
        )

    def _build_labeled_entry(
        self,
        parent: ttk.Frame,
        row_index: int,
        label: str,
        width: int = 14,
        pady: tuple[int, int] = (0, 12),
    ) -> None:
        ttk.Label(parent, text=label, style='Card.TLabel').grid(row=row_index, column=0, sticky='w', pady=pady)
        entry = ttk.Entry(parent, width=width, style='App.TEntry')
        entry.grid(row=row_index, column=1, sticky='ew', pady=pady)
        self._last_built_entry = entry

    def _build_range_row(
        self,
        parent: ttk.Frame,
        row_index: int,
        label: str,
        key: str,
        pady: tuple[int, int] = (0, 12),
    ) -> None:
        if not hasattr(self, 'range_entries'):
            self.range_entries: dict[str, tuple[ttk.Entry, ttk.Entry]] = {}
        ttk.Label(parent, text=label, style='Card.TLabel').grid(row=row_index, column=0, sticky='w', pady=pady)
        min_entry = ttk.Entry(parent, width=14, style='App.TEntry')
        min_entry.grid(row=row_index, column=1, sticky='ew', padx=(0, 10), pady=pady)
        max_entry = ttk.Entry(parent, width=14, style='App.TEntry')
        max_entry.grid(row=row_index, column=2, sticky='ew', pady=pady)
        self.range_entries[key] = (min_entry, max_entry)

    def _build_scrollable_tab(self, title: str) -> ttk.Frame:
        wrapper = ttk.Frame(self.notebook, style='App.TFrame')
        wrapper.columnconfigure(0, weight=1)
        wrapper.rowconfigure(0, weight=1)

        canvas = tk.Canvas(
            wrapper,
            bg=COLORS['bg'],
            highlightthickness=0,
            borderwidth=0,
            relief='flat',
        )
        scrollbar = ttk.Scrollbar(wrapper, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=0, column=0, sticky='nsew')
        scrollbar.grid(row=0, column=1, sticky='ns')

        content = ttk.Frame(canvas, style='App.TFrame', padding=(6, 6, 18, 18))
        window_id = canvas.create_window((0, 0), window=content, anchor='nw')

        content.bind(
            '<Configure>',
            lambda _event, target=canvas: target.configure(scrollregion=target.bbox('all')),
        )
        canvas.bind(
            '<Configure>',
            lambda event, target=canvas, item=window_id: target.itemconfigure(item, width=event.width),
        )

        self.notebook.add(wrapper, text=title)
        return content

    def _save_advanced_ranges_from_ui(self) -> None:
        parsed_ranges = self._collect_advanced_ranges_from_ui(parent=self)
        if parsed_ranges is None:
            return
        for spec in ADVANCED_FIELD_SPECS:
            minimum, maximum = parsed_ranges[spec['setting_base']]
            self._set_advanced_field_range(spec, minimum, maximum)
        save_config(self.config_data)
        self._refresh_fields()
        self._log('Saved advanced field ranges.')

    def _collect_advanced_ranges_from_ui(self, parent: tk.Misc | None = None) -> dict[str, tuple[float | None, float | None]] | None:
        parsed_ranges: dict[str, tuple[float | None, float | None]] = {}
        try:
            for spec in ADVANCED_FIELD_SPECS:
                base = spec['setting_base']
                min_var, max_var = self.advanced_range_vars[base]
                parsed_ranges[base] = self._parse_advanced_range_text(spec, min_var.get(), max_var.get())
        except ValueError as exc:
            messagebox.showerror('Invalid advanced settings', str(exc), parent=parent or self)
            return None
        return parsed_ranges

    def _format_point_status(self, point: tuple[int, int] | None) -> str:
        if point is None:
            return 'not set'
        return f'{point[0]}, {point[1]}'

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
        for spec in ADVANCED_FIELD_SPECS:
            base = spec['setting_base']
            minimum, maximum = self._get_advanced_field_range(spec)
            min_var, max_var = self.advanced_range_vars[base]
            min_var.set(self._format_optional_number(minimum))
            max_var.set(self._format_optional_number(maximum))
        selected_columns = self.config_data.settings.selected_columns
        if selected_columns:
            preview = ', '.join(selected_columns[:3])
            if len(selected_columns) > 3:
                preview = f'{preview}, ...'
            self.selected_columns_var.set(f'Selected columns: {len(selected_columns)} ({preview})')
            self.summary_columns_var.set(f'{len(selected_columns)} selected')
        else:
            self.selected_columns_var.set('Selected columns: all columns')
            self.summary_columns_var.set('All columns')
        configured_advanced_fields = self._get_configured_advanced_field_specs()
        if configured_advanced_fields:
            preview = ', '.join(spec['short_label'] for spec in configured_advanced_fields[:3])
            if len(configured_advanced_fields) > 3:
                preview = f'{preview}, ...'
            self.advanced_fields_var.set(
                f'Advanced fields: {len(configured_advanced_fields)} configured ({preview})'
            )
            self.summary_advanced_var.set(f'{len(configured_advanced_fields)} configured')
        else:
            self.advanced_fields_var.set('Advanced fields: none configured')
            self.summary_advanced_var.set('No advanced fields')
        self.summary_batch_var.set(f'{self.config_data.settings.batch_size} runs')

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
        self.new_sim_btn_label.set(self._format_point_status(new_sim))
        self.confirm_btn_label.set(self._format_point_status(confirm))
        self.wind_btn_label.set(self._format_point_status(wind))
        self.turb_btn_label.set(self._format_point_status(turb))
        self.dir_btn_label.set(self._format_point_status(direction))
        self.plot_btn_label.set(self._format_point_status(plot))
        self.export_data_btn_label.set(self._format_point_status(export_data))
        self.select_all_btn_label.set(self._format_point_status(select_all))
        self.export_btn_label.set(self._format_point_status(export_btn))
        self.filename_btn_label.set(self._format_point_status(filename))
        self.save_btn_label.set(self._format_point_status(save_btn))
        self.close_btn_label.set(self._format_point_status(close))
        required_points = (
            new_sim,
            confirm,
            wind,
            turb,
            direction,
            plot,
            export_data,
            select_all,
            export_btn,
            filename,
            save_btn,
            close,
        )
        ready_count = sum(1 for point in required_points if point is not None)
        self.summary_ready_var.set(f'{ready_count} / {len(required_points)} ready')
        for spec in ADVANCED_FIELD_SPECS:
            point = getattr(self.config_data.calibration, spec['calibration_key'])
            self.advanced_calibration_vars[spec['setting_base']].set(self._format_point_status(point))

    def _log(self, message: str) -> None:
        if threading.get_ident() != self.ui_thread_id:
            self.after(0, lambda: self._log(message))
            return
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

    def _open_column_selector(self) -> None:
        available_columns = self._get_available_csv_columns()
        selected_lookup = {
            canonicalize_column_name(column): column
            for column in self.config_data.settings.selected_columns
        }

        dialog = tk.Toplevel(self)
        dialog.title('Select CSV Columns')
        dialog.transient(self)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(bg=COLORS['bg'])

        container = ttk.Frame(dialog, style='App.TFrame', padding=12)
        container.grid(row=0, column=0, sticky='nsew')

        mode_var = tk.StringVar(value='custom' if selected_lookup else 'all')

        ttk.Label(
            container,
            text='Choose which columns should be kept when simplifying or aggregating exported CSVs.',
            wraplength=520,
            justify='left',
            style='HeaderSub.TLabel',
        ).grid(row=0, column=0, columnspan=3, sticky='w')

        ttk.Radiobutton(
            container,
            text='Keep all columns',
            variable=mode_var,
            value='all',
        ).grid(row=1, column=0, columnspan=3, sticky='w', pady=(8, 2))
        ttk.Radiobutton(
            container,
            text='Keep only the selected columns below',
            variable=mode_var,
            value='custom',
        ).grid(row=2, column=0, columnspan=3, sticky='w')

        list_frame = ttk.Frame(container, style='App.TFrame')
        list_frame.grid(row=3, column=0, columnspan=3, pady=(8, 0), sticky='nsew')
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical')
        scrollbar.pack(side='right', fill='y')

        listbox = tk.Listbox(
            list_frame,
            width=82,
            height=18,
            selectmode=tk.MULTIPLE,
            exportselection=False,
            yscrollcommand=scrollbar.set,
            bg=COLORS['entry'],
            fg=COLORS['text'],
            selectbackground=COLORS['accent'],
            selectforeground='#ffffff',
            relief='flat',
            highlightthickness=1,
            highlightbackground=COLORS['border'],
            highlightcolor=COLORS['accent'],
        )
        listbox.pack(side='left', fill='both')
        scrollbar.configure(command=listbox.yview)

        for column in available_columns:
            listbox.insert(tk.END, column)
            if canonicalize_column_name(column) in selected_lookup:
                listbox.selection_set(tk.END)

        select_all_button = ttk.Button(container, text='Select All', width=12, style='Secondary.TButton')
        clear_button = ttk.Button(container, text='Clear', width=12, style='Secondary.TButton')

        def enable_custom_selection() -> None:
            mode_var.set('custom')
            listbox.configure(state='normal')
            select_all_button.configure(state='normal')
            clear_button.configure(state='normal')

        def update_selection_state() -> None:
            use_custom = mode_var.get() == 'custom'
            listbox.configure(state='normal' if use_custom else 'disabled')
            button_state = 'normal' if use_custom else 'disabled'
            select_all_button.configure(state=button_state)
            clear_button.configure(state=button_state)

        def select_all_columns() -> None:
            enable_custom_selection()
            listbox.selection_set(0, tk.END)

        def clear_columns() -> None:
            enable_custom_selection()
            listbox.selection_clear(0, tk.END)

        def save_selection() -> None:
            if mode_var.get() == 'all':
                self.config_data.settings.selected_columns = []
            else:
                selected_indices = listbox.curselection()
                if not selected_indices:
                    messagebox.showerror(
                        'No columns selected',
                        'Select at least one column, or switch to "Keep all columns".',
                        parent=dialog,
                    )
                    return
                selected_columns = [available_columns[index] for index in selected_indices]
                deduped_columns = list(dict.fromkeys(selected_columns))
                self.config_data.settings.selected_columns = deduped_columns

            save_config(self.config_data)
            self._refresh_fields()
            dialog.destroy()

        select_all_button.configure(command=select_all_columns)
        clear_button.configure(command=clear_columns)

        select_all_button.grid(row=4, column=0, sticky='w', pady=(10, 0))
        clear_button.grid(row=4, column=1, sticky='w', pady=(10, 0))
        ttk.Button(container, text='Save', width=12, command=save_selection, style='Primary.TButton').grid(
            row=4,
            column=2,
            sticky='e',
            pady=(10, 0),
        )
        ttk.Button(container, text='Cancel', width=12, command=dialog.destroy, style='Secondary.TButton').grid(
            row=5,
            column=2,
            sticky='e',
            pady=(8, 0),
        )

        mode_var.trace_add('write', lambda *_args: update_selection_state())
        update_selection_state()

    def _get_available_csv_columns(self) -> list[str]:
        export_dir = Path('data/exports')
        if export_dir.exists():
            for csv_file in sorted(export_dir.glob('*.csv')):
                header, _ = parse_export_csv(csv_file)
                if header:
                    return header
        return DEFAULT_EXPORT_COLUMNS.copy()

    def _open_advanced_fields_dialog(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title('Advanced Field Automation')
        dialog.transient(self)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(bg=COLORS['bg'])

        container = ttk.Frame(dialog, style='App.TFrame', padding=12)
        container.grid(row=0, column=0, sticky='nsew')

        ttk.Label(
            container,
            text='Leave both min/max boxes blank to ignore a field. Set min=max to force a fixed value.',
            wraplength=760,
            justify='left',
            style='HeaderSub.TLabel',
        ).grid(row=0, column=0, columnspan=5, sticky='w')
        ttk.Label(
            container,
            text=(
                'Temperature/pressure automation assumes "Use International Standard Atmosphere" is unchecked. '
                'Launch rod direction automation assumes "Always launch directly up-wind or down-wind" is unchecked.'
            ),
            wraplength=760,
            justify='left',
            style='MutedRoot.TLabel',
        ).grid(row=1, column=0, columnspan=5, sticky='w', pady=(4, 10))

        ttk.Label(container, text='Field', style='MutedRoot.TLabel').grid(row=2, column=0, sticky='w')
        ttk.Label(container, text='Min', style='MutedRoot.TLabel').grid(row=2, column=1, sticky='w')
        ttk.Label(container, text='Max', style='MutedRoot.TLabel').grid(row=2, column=2, sticky='w')
        ttk.Label(container, text='Calibration', style='MutedRoot.TLabel').grid(row=2, column=3, sticky='w')

        range_vars: dict[str, tuple[tk.StringVar, tk.StringVar]] = {}
        calibration_vars: dict[str, tk.StringVar] = {}

        def refresh_calibration_statuses() -> None:
            for spec in ADVANCED_FIELD_SPECS:
                base = spec['setting_base']
                calibration_vars[base].set(self._format_advanced_calibration_status(spec))

        for row_offset, spec in enumerate(ADVANCED_FIELD_SPECS, start=3):
            base = spec['setting_base']
            minimum, maximum = self._get_advanced_field_range(spec)
            min_var = tk.StringVar(value=self._format_optional_number(minimum))
            max_var = tk.StringVar(value=self._format_optional_number(maximum))
            calibration_var = tk.StringVar(value=self._format_advanced_calibration_status(spec))
            range_vars[base] = (min_var, max_var)
            calibration_vars[base] = calibration_var

            ttk.Label(container, text=spec['label'], style='HeaderSub.TLabel').grid(
                row=row_offset,
                column=0,
                sticky='w',
                padx=(0, 8),
                pady=2,
            )
            ttk.Entry(container, width=12, textvariable=min_var, style='App.TEntry').grid(
                row=row_offset,
                column=1,
                sticky='w',
                padx=(0, 6),
            )
            ttk.Entry(container, width=12, textvariable=max_var, style='App.TEntry').grid(
                row=row_offset,
                column=2,
                sticky='w',
                padx=(0, 6),
            )
            ttk.Label(container, textvariable=calibration_var, width=22, anchor='w', style='MutedRoot.TLabel').grid(
                row=row_offset,
                column=3,
                sticky='w',
                padx=(0, 6),
            )
            ttk.Button(
                container,
                text='Set Coords',
                command=lambda field_spec=spec: self._capture_advanced_field(field_spec, refresh_calibration_statuses),
                style='Secondary.TButton',
            ).grid(row=row_offset, column=4, sticky='e')

        def save_advanced_fields() -> None:
            try:
                parsed_ranges: dict[str, tuple[float | None, float | None]] = {}
                for spec in ADVANCED_FIELD_SPECS:
                    base = spec['setting_base']
                    min_text = range_vars[base][0].get()
                    max_text = range_vars[base][1].get()
                    parsed_ranges[base] = self._parse_advanced_range_text(spec, min_text, max_text)
            except ValueError as exc:
                messagebox.showerror('Invalid advanced settings', str(exc), parent=dialog)
                return

            for spec in ADVANCED_FIELD_SPECS:
                base = spec['setting_base']
                minimum, maximum = parsed_ranges[base]
                self._set_advanced_field_range(spec, minimum, maximum)

            save_config(self.config_data)
            self._refresh_fields()
            dialog.destroy()

        button_row = len(ADVANCED_FIELD_SPECS) + 3
        ttk.Button(container, text='Save', width=12, command=save_advanced_fields, style='Primary.TButton').grid(
            row=button_row,
            column=3,
            sticky='e',
            pady=(12, 0),
        )
        ttk.Button(container, text='Close', width=12, command=dialog.destroy, style='Secondary.TButton').grid(
            row=button_row,
            column=4,
            sticky='e',
            pady=(12, 0),
        )

    def _capture_advanced_field(self, spec: dict[str, object], refresh_callback: object) -> None:
        self._capture_point(spec['calibration_key'], spec['prompt'])
        self.after(3200, refresh_callback)
        self.after(3200, self._refresh_fields)

    def _format_optional_number(self, value: float | None) -> str:
        if value is None:
            return ''
        return f'{value:g}'

    def _get_advanced_field_range(self, spec: dict[str, object]) -> tuple[float | None, float | None]:
        base = spec['setting_base']
        settings = self.config_data.settings
        return getattr(settings, f'{base}_min'), getattr(settings, f'{base}_max')

    def _set_advanced_field_range(
        self,
        spec: dict[str, object],
        minimum: float | None,
        maximum: float | None,
    ) -> None:
        base = spec['setting_base']
        setattr(self.config_data.settings, f'{base}_min', minimum)
        setattr(self.config_data.settings, f'{base}_max', maximum)

    def _parse_advanced_range_text(
        self,
        spec: dict[str, object],
        min_text: str,
        max_text: str,
    ) -> tuple[float | None, float | None]:
        min_text = min_text.strip()
        max_text = max_text.strip()
        label = spec['label']
        lower_bound, upper_bound = spec['bounds']

        if not min_text and not max_text:
            return None, None
        if not min_text or not max_text:
            raise ValueError(f'Provide both min and max for {label}, or leave both blank.')

        try:
            minimum = float(min_text)
            maximum = float(max_text)
        except ValueError as exc:
            raise ValueError(f'{label} must use numeric min/max values.') from exc

        if minimum > maximum:
            raise ValueError(f'{label} min must be less than or equal to max.')
        if lower_bound is not None and minimum < lower_bound:
            raise ValueError(f'{label} min must be at least {lower_bound:g}.')
        if upper_bound is not None and maximum > upper_bound:
            raise ValueError(f'{label} max must be at most {upper_bound:g}.')

        return minimum, maximum

    def _validate_advanced_settings(self) -> bool:
        try:
            for spec in ADVANCED_FIELD_SPECS:
                minimum, maximum = self._get_advanced_field_range(spec)
                if minimum is None and maximum is None:
                    continue
                if minimum is None or maximum is None:
                    raise ValueError(f'{spec["label"]} must have both min and max values, or neither.')
                self._parse_advanced_range_text(spec, str(minimum), str(maximum))
        except ValueError as exc:
            messagebox.showerror('Invalid advanced settings', str(exc))
            return False
        return True

    def _get_configured_advanced_field_specs(self) -> list[dict[str, object]]:
        configured_specs: list[dict[str, object]] = []
        for spec in ADVANCED_FIELD_SPECS:
            minimum, maximum = self._get_advanced_field_range(spec)
            if minimum is not None or maximum is not None:
                configured_specs.append(spec)
        return configured_specs

    def _format_advanced_calibration_status(self, spec: dict[str, object]) -> str:
        point = getattr(self.config_data.calibration, spec['calibration_key'])
        return 'coords set' if point else 'coords not set'

    def _get_missing_advanced_calibrations(self) -> list[str]:
        missing_fields: list[str] = []
        for spec in self._get_configured_advanced_field_specs():
            point = getattr(self.config_data.calibration, spec['calibration_key'])
            if point is None:
                missing_fields.append(spec['short_label'])
        return missing_fields

    def _format_advanced_value(self, spec: dict[str, object], value: float) -> str:
        return spec['format'].format(value)

    def _sample_advanced_value(self, spec: dict[str, object]) -> str:
        minimum, maximum = self._get_advanced_field_range(spec)
        assert minimum is not None and maximum is not None
        if minimum == maximum:
            return self._format_advanced_value(spec, minimum)
        return self._format_advanced_value(spec, random.uniform(minimum, maximum))

    def _apply_configured_advanced_fields(self, delay: float) -> None:
        for spec in ADVANCED_FIELD_SPECS:
            minimum, maximum = self._get_advanced_field_range(spec)
            if minimum is None and maximum is None:
                continue
            point = getattr(self.config_data.calibration, spec['calibration_key'])
            if point is None:
                continue
            self._fill_field(point, self._sample_advanced_value(spec), delay)

    def _start_run(self) -> None:
        if self.pending_start or (self.worker and self.worker.is_alive()):
            return
        if not self._validate_inputs():
            return
        missing_calibrations = self._get_missing_required_calibrations()
        if missing_calibrations:
            messagebox.showerror(
                'Missing calibration',
                'Please set these coordinates before running:\n- ' + '\n- '.join(missing_calibrations)
            )
            return

        configured_advanced_fields = {spec['setting_base'] for spec in self._get_configured_advanced_field_specs()}
        if {'temperature', 'pressure'} & configured_advanced_fields:
            self._log('Temperature/pressure automation assumes "Use International Standard Atmosphere" is unchecked.')
        if 'rod_direction' in configured_advanced_fields:
            self._log('Rod direction automation assumes "Always launch directly up-wind or down-wind" is unchecked.')

        self.stop_event.clear()
        self.run_button.configure(state='disabled')
        self.stop_button.configure(state='normal')
        self.pending_start = True
        self._log(f'Starting batch in {PRE_RUN_COUNTDOWN_SECONDS} seconds. Bring OpenRocket to the front.')
        self._advance_pre_run_countdown(PRE_RUN_COUNTDOWN_SECONDS)

    def _stop_run(self) -> None:
        if self.pending_start:
            self._cancel_pending_start()
            return
        if self.stop_event.is_set():
            return
        self.stop_event.set()
        self.status_var.set('Stopping...')
        self._log('Stop requested. Halting after the current safe step.')

    def _advance_pre_run_countdown(self, seconds_remaining: int) -> None:
        if not self.pending_start:
            return
        if self.stop_event.is_set():
            self._cancel_pending_start(log_message=False)
            return
        if seconds_remaining <= 0:
            self.pending_start = False
            self.countdown_after_id = None
            self.status_var.set('Running...')
            self.worker = threading.Thread(target=self._run_batch, daemon=True)
            self.worker.start()
            return

        self.status_var.set(f'Starting in {seconds_remaining}...')
        self.countdown_after_id = self.after(
            1000,
            lambda: self._advance_pre_run_countdown(seconds_remaining - 1),
        )

    def _cancel_pending_start(self, log_message: bool = True) -> None:
        if self.countdown_after_id is not None:
            self.after_cancel(self.countdown_after_id)
            self.countdown_after_id = None
        self.pending_start = False
        self.stop_event.clear()
        self.run_button.configure(state='normal')
        self.stop_button.configure(state='disabled')
        self.status_var.set('Idle')
        if log_message:
            self._log('Start cancelled before the batch began.')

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

        if batch_size < 1:
            messagebox.showerror('Invalid batch size', 'Batch size must be a positive integer.')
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
        parsed_advanced_ranges = self._collect_advanced_ranges_from_ui(parent=self)
        if parsed_advanced_ranges is None:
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
        for spec in ADVANCED_FIELD_SPECS:
            minimum, maximum = parsed_advanced_ranges[spec['setting_base']]
            self._set_advanced_field_range(spec, minimum, maximum)
        save_config(self.config_data)
        self._refresh_fields()
        return True

    def _get_missing_required_calibrations(self) -> list[str]:
        calibration = self.config_data.calibration
        required = (
            ('New simulation', calibration.new_sim_button),
            ('Confirm simulation', calibration.confirm_sim_button),
            ('Avg wind speed field', calibration.windspeed_field),
            ('Turbulence field', calibration.turbulence_field),
            ('Wind direction field', calibration.direction_field),
            ('Plot/Export button', calibration.plot_export_button),
            ('Export data button', calibration.export_data_button),
            ('Select all variables', calibration.select_all_button),
            ('Export button', calibration.export_button),
            ('Filename field', calibration.filename_field),
            ('Save button', calibration.save_button),
            ('Close button', calibration.close_button),
        )
        missing = [label for label, point in required if point is None]
        missing.extend(self._get_missing_advanced_calibrations())
        return missing

    def _fill_field(self, point: tuple[int, int], value: str, delay: float) -> None:
        self._check_stop_requested()
        pyautogui.click(point[0], point[1])
        self._sleep_with_stop(delay)
        self._check_stop_requested()
        pyautogui.hotkey(*self.select_all_hotkey)
        self._typewrite_with_stop(value, interval=0.02)
        self._sleep_with_stop(delay)

    def _check_stop_requested(self) -> None:
        if self.stop_event.is_set():
            raise RunStopped()

    def _sleep_with_stop(self, seconds: float) -> None:
        remaining = max(0.0, seconds)
        while remaining > 0:
            self._check_stop_requested()
            chunk = min(0.05, remaining)
            time.sleep(chunk)
            remaining -= chunk

    def _typewrite_with_stop(self, value: str, interval: float = 0.02) -> None:
        for character in value:
            self._check_stop_requested()
            pyautogui.write(character, interval=0)
            if interval > 0:
                self._sleep_with_stop(interval)

    def _ensure_export_dirs(self) -> None:
        export_dir = Path('data/exports')
        aggregate_dir = Path(self.config_data.settings.aggregate_directory)
        filtered_dir = Path(self.config_data.settings.filtered_directory)
        export_dir.mkdir(parents=True, exist_ok=True)
        aggregate_dir.mkdir(parents=True, exist_ok=True)
        filtered_dir.mkdir(parents=True, exist_ok=True)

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

        self._check_stop_requested()
        pyautogui.click(plot_point[0], plot_point[1])
        self._sleep_with_stop(delay)
        self._check_stop_requested()
        pyautogui.click(export_data_point[0], export_data_point[1])
        self._sleep_with_stop(delay)
        self._check_stop_requested()
        pyautogui.click(select_all_point[0], select_all_point[1])
        self._sleep_with_stop(delay)
        self._check_stop_requested()
        pyautogui.click(export_point[0], export_point[1])
        self._sleep_with_stop(delay)
        # OpenRocket export dialog expects a filename, not a full path.
        self._fill_field(filename_point, export_path.name, delay)
        self._check_stop_requested()
        pyautogui.click(save_point[0], save_point[1])
        self._sleep_with_stop(delay)

    def _simplify_csvs(self) -> None:
        export_dir = Path('data/exports')
        filtered_dir = Path(self.config_data.settings.filtered_directory)
        if not export_dir.exists():
            messagebox.showerror('Missing export folder', 'Export folder does not exist yet.')
            return

        csv_files = sorted(export_dir.glob('*.csv'))
        if not csv_files:
            messagebox.showerror('No CSV files', 'No CSV files found to simplify.')
            return

        filtered_dir.mkdir(parents=True, exist_ok=True)
        written_count = 0

        for csv_file in csv_files:
            projected_header, projected_rows = self._get_projected_csv_data(csv_file)
            if projected_header is None or not projected_rows:
                continue

            output_path = filtered_dir / csv_file.name
            self._write_csv(output_path, projected_header, projected_rows)
            written_count += 1

        if written_count == 0:
            messagebox.showerror('Simplification failed', 'No usable CSV data found.')
            return

        self._log(f'Simplified {written_count} CSV file(s) to {filtered_dir}.')

    def _aggregate_csvs(self) -> None:
        export_dir = Path('data/exports')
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
            projected_header, projected_rows = self._get_projected_csv_data(csv_file)
            if projected_header is None or not projected_rows:
                continue

            if header is None:
                header = projected_header
            elif projected_header != header:
                self._log(f'Projected header mismatch in {csv_file.name}, skipping file.')
                continue

            rows.extend(projected_rows)

        if header is None:
            messagebox.showerror('Aggregation failed', 'No usable CSV data found.')
            return

        self._write_csv(output_path, header, rows)
        self._log(f'Aggregated {len(rows)} rows to {output_path}.')

    def _get_projected_csv_data(self, csv_file: Path) -> tuple[list[str] | None, list[list[str]]]:
        file_header, file_rows = parse_export_csv(csv_file)
        if not file_header or not file_rows:
            self._log(f'No data found in {csv_file.name}, skipping file.')
            return None, []

        projected_header, projected_indices, missing_columns = build_column_projection(
            file_header,
            self.config_data.settings.selected_columns,
        )

        if self.config_data.settings.selected_columns and all(index is None for index in projected_indices):
            self._log(f'None of the selected columns were found in {csv_file.name}, skipping file.')
            return None, []

        if missing_columns:
            self._log(
                f'Missing selected columns in {csv_file.name}: {", ".join(missing_columns)}. '
                'Blank values will be written for those columns.'
            )

        return projected_header, project_rows(file_rows, projected_indices)

    def _write_csv(self, output_path: Path, header: list[str], rows: list[list[str]]) -> None:
        with output_path.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            writer.writerows(rows)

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
        stopped = False

        try:
            for i in range(1, batch_size + 1):
                self._check_stop_requested()

                self._log(f'Running simulation {i}/{batch_size}...')
                pyautogui.click(new_sim_point[0], new_sim_point[1])
                self._sleep_with_stop(delay)
                self._fill_field(wind_point, f'{random.uniform(wind_min, wind_max):.2f}', delay)
                self._fill_field(turb_point, f'{random.uniform(turb_min, turb_max):.2f}', delay)
                self._fill_field(dir_point, f'{random.uniform(dir_min, dir_max):.2f}', delay)
                self._apply_configured_advanced_fields(delay)
                self._check_stop_requested()
                pyautogui.click(confirm_point[0], confirm_point[1])
                self._sleep_with_stop(delay)
                self._sleep_with_stop(wait)
                self._export_data(self._build_export_path(i), delay)
                self._check_stop_requested()
                pyautogui.click(close_point[0], close_point[1])
                self._sleep_with_stop(delay)
        except RunStopped:
            stopped = True
            self._log('Batch stopped before completion. OpenRocket may still have the current dialog open.')

        self._finish_run(stopped=stopped)

    def _finish_run(self, stopped: bool = False) -> None:
        if threading.get_ident() != self.ui_thread_id:
            self.after(0, lambda: self._finish_run(stopped=stopped))
            return
        self.stop_event.clear()
        self.run_button.configure(state='normal')
        self.stop_button.configure(state='disabled')
        self.status_var.set('Idle')
        if not stopped:
            self._log('Batch complete.')


if __name__ == '__main__':
    app = App()
    app.mainloop()

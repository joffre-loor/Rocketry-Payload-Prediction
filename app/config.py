from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / 'config.json'


@dataclass
class Calibration:
    new_sim_button: tuple[int, int] | None = None
    confirm_sim_button: tuple[int, int] | None = None
    windspeed_field: tuple[int, int] | None = None
    wind_stddev_field: tuple[int, int] | None = None
    turbulence_field: tuple[int, int] | None = None
    direction_field: tuple[int, int] | None = None
    temperature_field: tuple[int, int] | None = None
    pressure_field: tuple[int, int] | None = None
    latitude_field: tuple[int, int] | None = None
    longitude_field: tuple[int, int] | None = None
    launch_altitude_field: tuple[int, int] | None = None
    rod_length_field: tuple[int, int] | None = None
    rod_angle_field: tuple[int, int] | None = None
    rod_direction_field: tuple[int, int] | None = None
    plot_export_button: tuple[int, int] | None = None
    export_data_button: tuple[int, int] | None = None
    select_all_button: tuple[int, int] | None = None
    export_button: tuple[int, int] | None = None
    filename_field: tuple[int, int] | None = None
    save_button: tuple[int, int] | None = None
    close_button: tuple[int, int] | None = None


@dataclass
class Settings:
    batch_size: int = 10
    click_delay_seconds: float = 0.6
    simulate_wait_seconds: float = 2.0
    export_prefix: str = 'simulation_'
    aggregate_directory: str = 'data/aggregate'
    filtered_directory: str = 'data/filtered'
    windspeed_min: float = 0.0
    windspeed_max: float = 10.0
    wind_stddev_min: float | None = None
    wind_stddev_max: float | None = None
    turbulence_min: float = 0.0
    turbulence_max: float = 100.0
    direction_min: float = 0.0
    direction_max: float = 360.0
    temperature_min: float | None = None
    temperature_max: float | None = None
    pressure_min: float | None = None
    pressure_max: float | None = None
    latitude_min: float | None = None
    latitude_max: float | None = None
    longitude_min: float | None = None
    longitude_max: float | None = None
    launch_altitude_min: float | None = None
    launch_altitude_max: float | None = None
    rod_length_min: float | None = None
    rod_length_max: float | None = None
    rod_angle_min: float | None = None
    rod_angle_max: float | None = None
    rod_direction_min: float | None = None
    rod_direction_max: float | None = None
    selected_columns: list[str] = field(default_factory=list)


@dataclass
class AppConfig:
    calibration: Calibration
    settings: Settings


def default_config() -> AppConfig:
    return AppConfig(calibration=Calibration(), settings=Settings())


def load_config() -> AppConfig:
    if not CONFIG_PATH.exists():
        return default_config()
    data = json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
    calibration_data = _filter_dataclass_fields(Calibration, data.get('calibration', {}))
    settings_data = _filter_dataclass_fields(Settings, data.get('settings', {}))
    calibration = Calibration(**calibration_data)
    settings = Settings(**settings_data)
    settings.aggregate_directory = _normalize_path_setting(settings.aggregate_directory, 'data/aggregate')
    settings.filtered_directory = _normalize_path_setting(settings.filtered_directory, 'data/filtered')
    return AppConfig(calibration=calibration, settings=settings)


def save_config(config: AppConfig) -> None:
    data = asdict(config)
    settings = data.get('settings', {})
    settings['aggregate_directory'] = _normalize_path_setting(settings.get('aggregate_directory'), 'data/aggregate')
    settings['filtered_directory'] = _normalize_path_setting(settings.get('filtered_directory'), 'data/filtered')
    CONFIG_PATH.write_text(json.dumps(data, indent=2), encoding='utf-8')


def _filter_dataclass_fields(cls: type, data: dict) -> dict:
    allowed = {field.name for field in fields(cls)}
    return {key: value for key, value in data.items() if key in allowed}


def _normalize_path_setting(value: str | None, default: str) -> str:
    if not value:
        return default
    normalized = value.replace('\\', '/').strip()
    return normalized or default

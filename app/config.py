from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / 'config.json'


@dataclass
class Calibration:
    new_sim_button: tuple[int, int] | None = None
    confirm_sim_button: tuple[int, int] | None = None
    windspeed_field: tuple[int, int] | None = None
    turbulence_field: tuple[int, int] | None = None
    direction_field: tuple[int, int] | None = None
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
    aggregate_directory: str = 'data\\aggregate'
    windspeed_min: float = 0.0
    windspeed_max: float = 10.0
    turbulence_min: float = 0.0
    turbulence_max: float = 100.0
    direction_min: float = 0.0
    direction_max: float = 360.0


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
    return AppConfig(calibration=calibration, settings=settings)


def save_config(config: AppConfig) -> None:
    CONFIG_PATH.write_text(json.dumps(asdict(config), indent=2), encoding='utf-8')


def _filter_dataclass_fields(cls: type, data: dict) -> dict:
    allowed = {field.name for field in fields(cls)}
    return {key: value for key, value in data.items() if key in allowed}

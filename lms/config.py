import json
import os
from pathlib import Path

DEFAULTS = {
    "database_path": "data/library.db",
    "synthetic_data_path": "data/synthetic_loans.csv",
    "model_report_path": "reports/model_metrics.json",
    "random_seed": 42,
    "synthetic_rows": 1200,
    "test_size": 0.2,
}
ENV_MAP = {
    "database_path": "LMS_DATABASE_PATH",
    "synthetic_data_path": "LMS_SYNTHETIC_DATA_PATH",
    "model_report_path": "LMS_MODEL_REPORT_PATH",
    "random_seed": "LMS_RANDOM_SEED",
    "synthetic_rows": "LMS_SYNTHETIC_ROWS",
    "test_size": "LMS_TEST_SIZE",
}


def load_config(path="config.json"):
    config = DEFAULTS.copy()
    config_path = Path(path)
    if config_path.exists():
        try:
            loaded = json.loads(config_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise ValueError(f"Cannot read configuration file {path}: {exc}") from exc
        if not isinstance(loaded, dict):
            raise ValueError("Configuration must be a JSON object.")
        config.update(loaded)
    for key, env_name in ENV_MAP.items():
        if os.getenv(env_name) is not None:
            config[key] = os.environ[env_name]
    for key in ("random_seed", "synthetic_rows"):
        try:
            config[key] = int(config[key])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{key} must be an integer.") from exc
    try:
        config["test_size"] = float(config["test_size"])
    except (TypeError, ValueError) as exc:
        raise ValueError("test_size must be numeric.") from exc
    if config["synthetic_rows"] < 50:
        raise ValueError("synthetic_rows must be at least 50.")
    if not 0.05 <= config["test_size"] <= 0.5:
        raise ValueError("test_size must be between 0.05 and 0.5.")
    for key in ("database_path", "synthetic_data_path", "model_report_path"):
        if not isinstance(config[key], str) or not config[key].strip():
            raise ValueError(f"{key} must be a non-empty path string.")
    return config

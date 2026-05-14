import json
import os
from pathlib import Path
import sys

class Config:
    """
    Manages the configuration for the AirSense CLI tool.

    This includes API settings, favorite locations, and user preferences.
    Configuration data is stored in a JSON file in a platform-specific
    user configuration directory (e.g., ~/.config/airsense_cli on Linux,
    ~/Library/Application Support/airsense_cli on macOS,
    %LOCALAPPDATA%/airsense_cli on Windows).
    """

    APP_NAME = "airsense_cli"
    CONFIG_FILE_NAME = "config.json"

    # Default API settings for OpenAQ v2
    DEFAULT_API_BASE_URL = "https://api.openaq.org/v2/"
    DEFAULT_API_KEY = None # OpenAQ v2 often doesn't require a key for basic access

    # Default user settings
    DEFAULT_SETTINGS = {
        "default_output_format": "table", # Options: "table", "json"
        "default_historical_days": 7,     # Default days for historical data queries
    }

    def __init__(self):
        """
        Initializes the Config manager.
        Determines the configuration file path, loads existing configuration,
        or creates a default one if none exists.
        """
        self._config_dir = self._get_config_dir()
        self._config_file_path = self._get_config_file_path()
        self._config_data = self._load_config()

    def _get_config_dir(self) -> Path:
        """
        Determines the appropriate configuration directory based on the operating system.
        Creates the directory if it does not exist.
        """
        if sys.platform == "win32":
            # Windows: C:\Users\<user>\AppData\Local\airsense_cli
            config_dir = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        elif sys.platform == "darwin":
            # macOS: ~/Library/Application Support/airsense_cli
            config_dir = Path.home() / "Library" / "Application Support"
        else:
            # Linux/other Unix: ~/.config/airsense_cli
            config_dir = Path.home() / ".config"

        app_config_dir = config_dir / self.APP_NAME
        app_config_dir.mkdir(parents=True, exist_ok=True)
        return app_config_dir

    def _get_config_file_path(self) -> Path:
        """
        Returns the full path to the configuration file.
        """
        return self._config_dir / self.CONFIG_FILE_NAME

    def _load_config(self) -> dict:
        """
        Loads configuration from the file. If the file does not exist,
        it creates a default configuration and saves it.
        Handles potential JSON decoding errors.
        """
        if self._config_file_path.exists():
            try:
                with open(self._config_file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                # Merge with default config to ensure all keys exist,
                # especially if new defaults are added in future versions.
                return self._merge_with_defaults(data)
            except json.JSONDecodeError as e:
                print(f"Warning: Could not decode config file '{self._config_file_path}'. "
                      f"Using default configuration. Error: {e}", file=sys.stderr)
                return self._get_default_config()
            except Exception as e:
                print(f"Warning: Could not load config file '{self._config_file_path}'. "
                      f"Using default configuration. Error: {e}", file=sys.stderr)
                return self._get_default_config()
        else:
            default_config = self._get_default_config()
            self._save_config(default_config)
            return default_config

    def _get_default_config(self) -> dict:
        """
        Generates a dictionary with default configuration settings.
        """
        return {
            "api": {
                "base_url": self.DEFAULT_API_BASE_URL,
                "api_key": self.DEFAULT_API_KEY,
            },
            "favorites": [], # List of favorite location dictionaries
            "settings": self.DEFAULT_SETTINGS.copy()
        }

    def _merge_with_defaults(self, current_config: dict) -> dict:
        """
        Recursively merges the current configuration with the default configuration
        to ensure all expected keys are present. This helps in evolving the config
        schema without breaking existing user configurations.
        """
        default = self._get_default_config()

        for key, default_value in default.items():
            if key not in current_config:
                current_config[key] = default_value
            elif isinstance(default_value, dict) and isinstance(current_config.get(key), dict):
                # Recursively merge dictionary sub-sections
                current_config[key] = self._merge_with_defaults(current_config[key])
            elif isinstance(default_value, list) and not isinstance(current_config.get(key), list):
                # If a list type is corrupted, reset it to default empty list.
                current_config[key] = default_value

        return current_config


    def _save_config(self, config_data: dict = None):
        """
        Saves the current configuration data to the file.
        If `config_data` is not provided, it saves the instance's `_config_data`.
        """
        data_to_save = config_data if config_data is not None else self._config_data
        try:
            with open(self._config_file_path, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, indent=4)
        except Exception as e:
            print(f"Error: Could not save configuration to '{self._config_file_path}'. Error: {e}", file=sys.stderr)

    @property
    def api_base_url(self) -> str:
        """Get the base URL for the air quality API."""
        return self._config_data["api"]["base_url"]

    @api_base_url.setter
    def api_base_url(self, url: str):
        """Set the base URL for the air quality API. Saves changes immediately."""
        if not isinstance(url, str) or not url.strip():
            raise ValueError("API base URL cannot be empty.")
        self._config_data["api"]["base_url"] = url.strip()
        self._save_config()

    @property
    def api_key(self) -> str | None:
        """Get the API key for the air quality API."""
        return self._config_data["api"]["api_key"]

    @api_key.setter
    def api_key(self, key: str | None):
        """Set the API key for the air quality API. Saves changes immediately."""
        self._config_data["api"]["api_key"] = key
        self._save_config()

    @property
    def favorites(self) -> list[dict]:
        """Get the list of favorite locations."""
        return self._config_data["favorites"]

    def add_favorite(self, name: str, city: str = None, country: str = None, latitude: float = None, longitude: float = None) -> bool:
        """
        Adds a new favorite location to the configuration.
        A location must have at least a city/country or latitude/longitude specified.
        Returns True if the favorite was added, False if a similar favorite already
        exists (case-insensitive name check) or if input is invalid.
        """
        if not name:
            print("Error: Favorite name cannot be empty.", file=sys.stderr)
            return False

        if not (city or country or (latitude is not None and longitude is not None)):
            print("Error: Favorite location must specify at least city/country or latitude/longitude.", file=sys.stderr)
            return False

        new_favorite = {
            "name": name,
            "city": city,
            "country": country,
            "latitude": latitude,
            "longitude": longitude
        }

        # Check for existing favorite by name (case-insensitive)
        for fav in self._config_data["favorites"]:
            if fav["name"].lower() == name.lower():
                print(f"Warning: Favorite '{name}' already exists. Not added.", file=sys.stderr)
                return False

        self._config_data["favorites"].append(new_favorite)
        self._save_config()
        return True

    def remove_favorite(self, name: str) -> bool:
        """
        Removes a favorite location by its name (case-insensitive).
        Returns True if the favorite was removed, False if not found.
        """
        initial_count = len(self._config_data["favorites"])
        self._config_data["favorites"] = [
            fav for fav in self._config_data["favorites"]
            if fav["name"].lower() != name.lower()
        ]
        if len(self._config_data["favorites"]) < initial_count:
            self._save_config()
            return True
        return False

    def get_favorite(self, name: str) -> dict | None:
        """
        Retrieves a favorite location by its name (case-insensitive).
        Returns the favorite dictionary if found, otherwise None.
        """
        for fav in self._config_data["favorites"]:
            if fav["name"].lower() == name.lower():
                return fav
        return None

    @property
    def default_output_format(self) -> str:
        """Get the default output format (e.g., 'table', 'json')."""
        return self._config_data["settings"]["default_output_format"]

    @default_output_format.setter
    def default_output_format(self, fmt: str):
        """Set the default output format. Valid options: 'table', 'json'. Saves changes immediately."""
        valid_formats = ["table", "json"]
        if not isinstance(fmt, str) or fmt.lower() not in valid_formats:
            raise ValueError(f"Invalid output format '{fmt}'. Must be one of: {', '.join(valid_formats)}")
        self._config_data["settings"]["default_output_format"] = fmt.lower()
        self._save_config()

    @property
    def default_historical_days(self) -> int:
        """Get the default number of days for historical data queries."""
        return self._config_data["settings"]["default_historical_days"]

    @default_historical_days.setter
    def default_historical_days(self, days: int):
        """Set the default number of days for historical data queries. Saves changes immediately."""
        if not isinstance(days, int) or days <= 0:
            raise ValueError("Default historical days must be a positive integer.")
        self._config_data["settings"]["default_historical_days"] = days
        self._save_config()

    def get_all_settings(self) -> dict:
        """Returns a copy of all current configuration settings."""
        return self._config_data.copy()

    def reset_to_defaults(self):
        """
        Resets the entire configuration to its default state and saves it.
        This will overwrite the existing configuration file.
        """
        self._config_data = self._get_default_config()
        self._save_config()
        print("Configuration has been reset to defaults.")
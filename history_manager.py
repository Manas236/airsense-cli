import json
import os
import datetime

class HistoryManager:
    """
    Manages the history of user queries and favorite locations for the AirSense CLI.

    This class handles the persistence of data to a JSON file, storing favorite locations
    and a log of past queries. It automatically creates a configuration directory
    (default: ~/.airsense) and handles file loading/saving with error checking.
    """

    DEFAULT_CONFIG_DIR_NAME = ".airsense"
    DEFAULT_HISTORY_FILENAME = "history.json"
    MAX_QUERY_HISTORY_LENGTH = 50 # Limit the number of historical queries to store

    def __init__(self, config_dir: str = None):
        """
        Initializes the HistoryManager.

        Args:
            config_dir (str, optional): Custom directory to store the history file.
                                        If None, it defaults to ~/.airsense.
        """
        self._history_file_path = self._get_history_file_path(config_dir)
        self._data = self._initialize_data_structure()
        self._ensure_config_dir_exists()
        self._load_history()

    def _get_history_file_path(self, config_dir: str | None) -> str:
        """
        Constructs the full path to the history file.
        """
        if config_dir:
            # Use the provided custom directory directly
            config_path = os.path.abspath(config_dir)
        else:
            # Default to a hidden directory in the user's home directory
            home_dir = os.path.expanduser("~")
            config_path = os.path.join(home_dir, self.DEFAULT_CONFIG_DIR_NAME)
        
        return os.path.join(config_path, self.DEFAULT_HISTORY_FILENAME)

    def _ensure_config_dir_exists(self):
        """
        Ensures the configuration directory for the history file exists.
        Creates it if it doesn't.
        """
        config_dir = os.path.dirname(self._history_file_path)
        if not os.path.exists(config_dir):
            try:
                os.makedirs(config_dir, exist_ok=True)
            except OSError as e:
                print(
                    f"Error: Could not create configuration directory '{config_dir}': {e}. "
                    "History and favorites will not be saved persistently.",
                    file=os.sys.stderr
                )
                # In a production CLI, you might want to set a flag to prevent saving later
                # or raise a custom exception to be handled upstream.
                # For this project, we'll allow execution to continue, but save operations may fail.

    def _initialize_data_structure(self) -> dict:
        """
        Returns the default empty data structure for history.
        """
        return {
            "favorites": [],
            "query_history": []
        }

    def _load_history(self):
        """
        Loads history data from the JSON file.
        If the file does not exist or is malformed, initializes with default data.
        """
        if os.path.exists(self._history_file_path):
            try:
                with open(self._history_file_path, 'r', encoding='utf-8') as f:
                    self._data = json.load(f)
                
                # Ensure the loaded data has the expected top-level keys
                if "favorites" not in self._data:
                    self._data["favorites"] = []
                if "query_history" not in self._data:
                    self._data["query_history"] = []

            except FileNotFoundError:
                # This should ideally be caught by os.path.exists, but included for robustness.
                print(f"Warning: History file '{self._history_file_path}' not found. Initializing new history.", file=os.sys.stderr)
                self._data = self._initialize_data_structure()
            except json.JSONDecodeError as e:
                print(
                    f"Warning: History file '{self._history_file_path}' is corrupt or malformed JSON. "
                    f"Resetting history. Error: {e}",
                    file=os.sys.stderr
                )
                self._data = self._initialize_data_structure()
            except Exception as e:
                print(
                    f"Warning: An unexpected error occurred while loading history from "
                    f"'{self._history_file_path}': {e}. Resetting history.",
                    file=os.sys.stderr
                )
                self._data = self._initialize_data_structure()
        else:
            # File does not exist, initialize with default empty structure
            self._data = self._initialize_data_structure()

    def _save_history(self):
        """
        Saves the current history data to the JSON file.
        """
        # Re-check directory existence before saving, in case it was deleted externally
        self._ensure_config_dir_exists() 
        try:
            with open(self._history_file_path, 'w', encoding='utf-8') as f:
                json.dump(self._data, f, indent=4)
        except IOError as e:
            print(f"Error: Could not save history to '{self._history_file_path}': {e}", file=os.sys.stderr)
        except Exception as e:
            print(f"Error: An unexpected error occurred while saving history to '{self._history_file_path}': {e}", file=os.sys.stderr)

    def add_favorite(self, name: str, query_string: str) -> bool:
        """
        Adds a location to favorites. Favorite names are case-insensitive unique.

        Args:
            name (str): A user-friendly name for the favorite location.
            query_string (str): The actual query string (e.g., "London, UK" or "51.5,-0.1").

        Returns:
            bool: True if the favorite was added, False if a favorite with the same name already exists.
        """
        # Check for case-insensitive duplicates
        if any(fav['name'].lower() == name.lower() for fav in self._data["favorites"]):
            print(f"Favorite '{name}' already exists. Use a different name or remove the existing one.", file=os.sys.stderr)
            return False
        
        self._data["favorites"].append({"name": name, "query": query_string})
        self._save_history()
        return True

    def remove_favorite(self, name: str) -> bool:
        """
        Removes a favorite location by name (case-insensitive).

        Args:
            name (str): The name of the favorite location to remove.

        Returns:
            bool: True if the favorite was removed, False if not found.
        """
        original_count = len(self._data["favorites"])
        self._data["favorites"] = [
            fav for fav in self._data["favorites"] if fav['name'].lower() != name.lower()
        ]
        if len(self._data["favorites"]) < original_count:
            self._save_history()
            return True
        return False

    def get_favorites(self) -> list[dict]:
        """
        Retrieves all favorite locations.

        Returns:
            list[dict]: A list of dictionaries, each containing 'name' and 'query' for a favorite.
                        Returns a copy to prevent direct external modification of the internal state.
        """
        return list(self._data["favorites"])

    def get_favorite_query(self, name: str) -> str | None:
        """
        Retrieves the query string for a specific favorite by name (case-insensitive).

        Args:
            name (str): The name of the favorite location.

        Returns:
            str | None: The query string if a favorite with the given name is found, None otherwise.
        """
        for fav in self._data["favorites"]:
            if fav['name'].lower() == name.lower():
                return fav['query']
        return None

    def add_query_to_history(self, query_string: str):
        """
        Adds a new query to the history. Stores the query string along with a UTC timestamp.
        The history is limited to `MAX_QUERY_HISTORY_LENGTH` entries.

        Args:
            query_string (str): The query string executed by the user.
        """
        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        self._data["query_history"].append({"timestamp": timestamp, "query": query_string})
        
        # Keep only the N most recent queries
        if len(self._data["query_history"]) > self.MAX_QUERY_HISTORY_LENGTH:
            self._data["query_history"] = self._data["query_history"][-self.MAX_QUERY_HISTORY_LENGTH:]
        
        self._save_history()

    def get_query_history(self, limit: int | None = None) -> list[dict]:
        """
        Retrieves the query history, sorted by most recent first.

        Args:
            limit (int, optional): The maximum number of historical queries to return.
                                   If None, all stored history is returned.

        Returns:
            list[dict]: A list of dictionaries, each containing 'timestamp' and 'query'.
                        The list is sorted in descending order of timestamp (most recent first).
        """
        # Sort by timestamp in descending order (most recent first)
        sorted_history = sorted(
            self._data["query_history"], 
            key=lambda x: x.get('timestamp', ''), # Use .get to safely handle potentially missing timestamps
            reverse=True
        )
        return sorted_history[:limit] if limit is not None else sorted_history

    def clear_history(self):
        """
        Clears all stored query history.
        """
        self._data["query_history"] = []
        self._save_history()

    def clear_favorites(self):
        """
        Clears all stored favorite locations.
        """
        self._data["favorites"] = []
        self._save_history()

    def reset_all(self):
        """
        Clears all history and favorites, effectively resetting the manager to its initial state.
        """
        self._data = self._initialize_data_structure()
        self._save_history()
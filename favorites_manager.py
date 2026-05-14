import json
from pathlib import Path
import os
from typing import List, Dict, Optional

class FavoritesManager:
    """
    Manages saving, retrieving, adding, and removing favorite locations for AirSense CLI.
    Favorites are stored in a JSON file within the user's home directory.
    """

    def __init__(self, config_dir_name: str = ".airsense", favorites_filename: str = "favorites.json"):
        """
        Initializes the FavoritesManager.

        Args:
            config_dir_name (str): The name of the configuration directory
                                   (e.g., '.airsense' will be created in the user's home).
            favorites_filename (str): The name of the file where favorites will be stored.
        """
        home_dir = Path.home()
        self.config_dir = home_dir / config_dir_name
        self.favorites_filepath = self.config_dir / favorites_filename
        self._favorites: List[Dict[str, str]] = []  # Internal cache of favorites

        # Ensure the configuration directory exists
        self.config_dir.mkdir(parents=True, exist_ok=True)

        self._load_favorites()

    def _load_favorites(self) -> None:
        """
        Loads favorite locations from the JSON file into the internal cache.
        Handles file not found and JSON decoding errors by initializing an empty list.
        """
        if not self.favorites_filepath.exists():
            self._favorites = []
            self._save_favorites()  # Create an empty file for future use
            return

        try:
            with open(self.favorites_filepath, 'r', encoding='utf-8') as f:
                loaded_data = json.load(f)

            # Basic validation: ensure the loaded data is a list of dictionaries
            if not isinstance(loaded_data, list):
                print(f"Warning: Favorites file '{self.favorites_filepath}' is malformed (not a list). Resetting favorites.")
                self._favorites = []
                self._save_favorites()
                return

            cleaned_favorites = []
            for item in loaded_data:
                if isinstance(item, dict) and 'name' in item and 'query' in item:
                    cleaned_favorites.append(item)
                else:
                    print(f"Warning: Favorites file '{self.favorites_filepath}' contains a malformed entry. Skipping.")
            self._favorites = cleaned_favorites

            if len(loaded_data) != len(self._favorites):
                self._save_favorites() # Save the cleaned list if any entries were malformed

        except json.JSONDecodeError:
            print(f"Error: Favorites file '{self.favorites_filepath}' contains invalid JSON. Resetting favorites.")
            self._favorites = []
            self._save_favorites()  # Overwrite with an empty list
        except Exception as e:
            print(f"An unexpected error occurred while loading favorites: {e}. Resetting favorites.")
            self._favorites = []
            self._save_favorites()

    def _save_favorites(self) -> None:
        """
        Saves the current internal list of favorites to the JSON file.
        """
        try:
            with open(self.favorites_filepath, 'w', encoding='utf-8') as f:
                json.dump(self._favorites, f, indent=4)
        except Exception as e:
            print(f"Error: Could not save favorites to '{self.favorites_filepath}': {e}")

    def add_favorite(self, name: str, query: str) -> bool:
        """
        Adds a new favorite location.
        A favorite is defined by a unique name and a query string.

        Args:
            name (str): A user-friendly name for the favorite (e.g., "My Home").
            query (str): The location query string (e.g., "London", "34.05,-118.25").

        Returns:
            bool: True if the favorite was added successfully, False otherwise (e.g., duplicate name).
        """
        name = name.strip()
        query = query.strip()

        if not name or not query:
            print("Error: Favorite name and query cannot be empty.")
            return False

        # Check for duplicate name (case-insensitive)
        if any(fav['name'].lower() == name.lower() for fav in self._favorites):
            print(f"Error: A favorite named '{name}' already exists. Please choose a different name.")
            return False

        new_favorite = {"name": name, "query": query}
        self._favorites.append(new_favorite)
        self._save_favorites()
        print(f"Favorite '{name}' added successfully.")
        return True

    def remove_favorite(self, name: str) -> bool:
        """
        Removes a favorite location by its name.

        Args:
            name (str): The name of the favorite to remove.

        Returns:
            bool: True if the favorite was removed, False if not found.
        """
        name = name.strip()
        initial_count = len(self._favorites)
        # Filter out the favorite with the matching name (case-insensitive)
        self._favorites = [fav for fav in self._favorites if fav['name'].lower() != name.lower()]

        if len(self._favorites) < initial_count:
            self._save_favorites()
            print(f"Favorite '{name}' removed successfully.")
            return True
        else:
            print(f"Error: Favorite '{name}' not found.")
            return False

    def get_favorite(self, name: str) -> Optional[Dict[str, str]]:
        """
        Retrieves a favorite location by its name.

        Args:
            name (str): The name of the favorite to retrieve.

        Returns:
            Optional[Dict[str, str]]: The favorite dictionary if found, None otherwise.
        """
        name = name.strip()
        for fav in self._favorites:
            if fav['name'].lower() == name.lower():
                return fav
        return None

    def list_favorites(self) -> List[Dict[str, str]]:
        """
        Returns a list of all saved favorite locations.

        Returns:
            List[Dict[str, str]]: A list where each item is a dictionary
                                  like {'name': 'FavName', 'query': 'LocationQuery'}.
        """
        # Return a copy to prevent external modification of the internal list
        return list(self._favorites)

    def clear_favorites(self) -> bool:
        """
        Removes all favorite locations after user confirmation.

        Returns:
            bool: True if favorites were cleared, False if the operation was cancelled.
        """
        if not self._favorites:
            print("No favorites to clear.")
            return False

        confirm = input("Are you sure you want to clear ALL favorites? This action cannot be undone. (yes/no): ").lower()
        if confirm == 'yes':
            self._favorites = []
            self._save_favorites()
            print("All favorites cleared.")
            return True
        else:
            print("Operation cancelled.")
            return False
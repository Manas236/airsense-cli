import csv
import json
import os
from typing import List, Dict, Union, Any

def _ensure_directory_exists(file_path: str) -> None:
    """
    Ensures that the directory for the given file path exists.
    If the directory does not exist, it will be created.

    Args:
        file_path (str): The full path to the file.

    Raises:
        IOError: If there's an issue creating the directory.
    """
    directory = os.path.dirname(file_path)
    if directory and not os.path.exists(directory):
        try:
            os.makedirs(directory)
        except OSError as e:
            raise IOError(f"Failed to create directory '{directory}': {e}")

def export_to_csv(data: List[Dict[str, Any]], file_path: str, fieldnames: List[str] | None = None) -> None:
    """
    Exports a list of dictionaries to a CSV file.

    Args:
        data (List[Dict[str, Any]]): The data to export, where each dictionary
                                     represents a row in the CSV.
        file_path (str): The path to the output CSV file.
        fieldnames (List[str] | None, optional): A list of field names to use as
                                                 headers and to order columns.
                                                 If None, fieldnames are inferred
                                                 from the keys of the first dictionary
                                                 in the data. Defaults to None.

    Raises:
        ValueError: If the data is empty and fieldnames are not provided.
        IOError: If there's an issue creating the directory or writing the file.
        RuntimeError: For other unexpected errors during the export process.
    """
    if not data:
        if not fieldnames:
            raise ValueError("Cannot export empty data without specified fieldnames.")
        # If data is empty but fieldnames are provided, we can still create an empty CSV with headers.
        data_to_write = []
    else:
        data_to_write = data

    if not fieldnames and data_to_write:
        # Infer fieldnames from the first dictionary's keys
        fieldnames = list(data_to_write[0].keys())
    elif not fieldnames and not data_to_write:
        # This case implies data is empty and no fieldnames, already handled above.
        # This branch acts as a safeguard.
        pass
    
    if not fieldnames:
        # If we reach here, it means data is empty and fieldnames are still None.
        # This should have been caught by the initial ValueError if `data` was empty.
        # If `data` has elements but `fieldnames` became empty unexpectedly, it's an issue.
        # For robustness, ensuring `fieldnames` is not None when `data_to_write` is non-empty.
        if data_to_write:
            fieldnames = list(data_to_write[0].keys())
        else: # Both data and fieldnames are empty, create an empty CSV with no headers if fieldnames remains None
            fieldnames = [] # Or could decide to raise error here too. For now, creating a file with 0 rows.

    try:
        _ensure_directory_exists(file_path)
        with open(file_path, mode='w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            if fieldnames: # Only write header if fieldnames are actually defined
                writer.writeheader()
            writer.writerows(data_to_write)
        print(f"Data successfully exported to '{os.path.abspath(file_path)}'")
    except IOError as e:
        raise IOError(f"Error writing CSV file '{file_path}': {e}")
    except Exception as e:
        raise RuntimeError(f"An unexpected error occurred during CSV export: {e}")

def export_to_json(data: Union[List[Dict[str, Any]], Dict[str, Any]], file_path: str) -> None:
    """
    Exports data (list or dictionary) to a JSON file.

    Args:
        data (Union[List[Dict[str, Any]], Dict[str, Any]]): The data to export.
        file_path (str): The path to the output JSON file.

    Raises:
        IOError: If there's an issue creating the directory or writing the file.
        RuntimeError: For other unexpected errors during the export process.
    """
    try:
        _ensure_directory_exists(file_path)
        with open(file_path, mode='w', encoding='utf-8') as jsonfile:
            json.dump(data, jsonfile, indent=4, ensure_ascii=False)
        print(f"Data successfully exported to '{os.path.abspath(file_path)}'")
    except IOError as e:
        raise IOError(f"Error writing JSON file '{file_path}': {e}")
    except Exception as e:
        raise RuntimeError(f"An unexpected error occurred during JSON export: {e}")
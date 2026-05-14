import requests
from typing import Optional, Tuple

# --- Configuration for Nominatim API ---
# Nominatim is OpenStreetMap's geocoding service. It's free and public.
# It requires a clear User-Agent header for fair usage.
# See: https://operations.osmfoundation.org/policies/nominatim/
NOMINATIM_API_URL = "https://nominatim.openstreetmap.org/search"
# Replace with a real contact (e.g., your project's GitHub URL or an email)
# for AirSense CLI to comply with Nominatim's usage policy.
USER_AGENT = "AirSenseCLI/1.0 (air.sense.cli@example.com)"

def get_coordinates_from_location(location_name: str) -> Optional[Tuple[float, float]]:
    """
    Converts a human-readable location name (e.g., "London", "Paris, France", "Tokyo, Japan")
    into geographic coordinates (latitude and longitude) using the Nominatim OpenStreetMap API.

    This function attempts to find the most relevant coordinates for the given location.

    Args:
        location_name: The string name of the location to geocode.

    Returns:
        A tuple of (latitude, longitude) as floats if the location is successfully found.
        Returns None if the location cannot be found, if there's an API error,
        or if the input `location_name` is empty.
    """
    if not location_name:
        print("Warning: Location name cannot be empty.")
        return None

    params = {
        "q": location_name,
        "format": "json",  # Request JSON response
        "limit": 1         # Get only the top (most relevant) result
    }
    headers = {
        "User-Agent": USER_AGENT
    }

    try:
        # Make the GET request to the Nominatim API
        # Set a timeout to prevent the request from hanging indefinitely
        response = requests.get(NOMINATIM_API_URL, params=params, headers=headers, timeout=10)
        response.raise_for_status()  # Raise an HTTPError for bad responses (4xx or 5xx)

        data = response.json()

        # Check if the API returned any results
        if data and len(data) > 0:
            # Extract latitude and longitude from the first result
            # Nominatim returns 'lat' and 'lon' as strings, convert them to float
            result = data[0]
            lat = float(result.get("lat"))
            lon = float(result.get("lon"))
            return lat, lon
        else:
            print(f"Error: No geographic coordinates found for '{location_name}'.")
            return None

    except requests.exceptions.HTTPError as e:
        # Handle HTTP errors (e.g., 404 Not Found, 500 Server Error)
        print(f"Error: Geocoding API returned an HTTP error for '{location_name}': {e}")
        return None
    except requests.exceptions.ConnectionError as e:
        # Handle network-related errors (e.g., DNS failure, refused connection)
        print(f"Error: Could not connect to the geocoding API for '{location_name}'. Please check your internet connection. {e}")
        return None
    except requests.exceptions.Timeout:
        # Handle request timeout error
        print(f"Error: Geocoding API request timed out for '{location_name}'. The server took too long to respond.")
        return None
    except requests.exceptions.RequestException as e:
        # Catch any other requests-related exceptions that might occur
        print(f"Error: An unexpected request error occurred during geocoding for '{location_name}': {e}")
        return None
    except (ValueError, TypeError) as e:
        # Handle errors if 'lat' or 'lon' are missing from the response, or cannot be converted to float
        print(f"Error: Malformed or unexpected response structure from geocoding API for '{location_name}'. Details: {e}")
        return None
    except Exception as e:
        # Catch any other unforeseen exceptions
        print(f"Error: An unexpected error occurred while geocoding '{location_name}': {e}")
        return None
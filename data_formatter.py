import datetime
from collections import defaultdict
from typing import Dict, List, Any, Optional, Tuple


def _format_datetime_display(iso_timestamp: Optional[str]) -> str:
    """
    Formats an ISO 8601 timestamp string into a human-readable local time string.
    Returns 'N/A' if the timestamp is None or invalid.
    """
    if not iso_timestamp:
        return "N/A"
    try:
        # datetime.fromisoformat handles 'Z' since Python 3.11.
        # For earlier versions, replacing 'Z' with '+00:00' ensures compatibility.
        dt_object = datetime.datetime.fromisoformat(iso_timestamp.replace('Z', '+00:00'))
        return dt_object.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    except (ValueError, TypeError):
        return "Invalid Date"


def _get_location_grouping_key(item: Dict[str, Any]) -> Tuple[str, str, str, Optional[float], Optional[float]]:
    """
    Generates a robust tuple key for grouping measurements by location.
    This ensures that measurements from the same geographical point (or named station)
    are grouped together, even if specific location details vary slightly across API responses.
    """
    city = item.get('city') or ''
    country = item.get('country') or ''
    location = item.get('location') or ''
    latitude = item.get('coordinates', {}).get('latitude')
    longitude = item.get('coordinates', {}).get('longitude')
    # Using a tuple as a key for defaultdict is safe and ensures uniqueness for grouping.
    return (city, country, location, latitude, longitude)


def _get_display_location_string(item: Dict[str, Any]) -> str:
    """
    Generates a human-readable display string for a location from a measurement item.
    Prioritizes specific 'location' name, then 'city, country', then 'coordinates'.
    Attempts to avoid redundancy if 'location' name is similar to 'city'.
    """
    location_name = item.get('location')
    city = item.get('city')
    country = item.get('country')
    coordinates = item.get('coordinates')

    primary_parts = []
    secondary_parts = []
    
    # Prioritize specific location name if it's not empty or a common generic placeholder
    if location_name and location_name.strip().lower() not in ["", "unnamed sensor", "unspecified", "null"]:
        primary_parts.append(location_name)
    
    city_country_str = ""
    if city and country:
        city_country_str = f"{city}, {country}"
    elif city:
        city_country_str = city
    elif country:
        city_country_str = country

    # Add city/country as a primary identifier if no specific location name
    # or as a secondary detail if it's distinct from the location name.
    if city_country_str:
        if primary_parts:
            # Check if city_country_str is significantly different from primary_parts[0]
            # to avoid redundancy like "London (London, GB)". A simple lower() comparison works.
            if primary_parts[0].lower() != city_country_str.lower():
                secondary_parts.append(city_country_str)
        else:
            primary_parts.append(city_country_str)

    # Add coordinates as a fallback primary identifier or as a secondary detail
    coord_str = ""
    if coordinates:
        lat = coordinates.get('latitude')
        lon = coordinates.get('longitude')
        if lat is not None and lon is not None:
            coord_str = f"Lat: {lat:.4f}, Lon: {lon:.4f}"
    
    if coord_str:
        if not primary_parts: # If no named location or city/country, coordinates become primary
            primary_parts.append(coord_str)
        # Only add coordinates to secondary if they haven't been implicitly covered by a strong primary ID
        elif coord_str not in " ".join(primary_parts) and coord_str not in " ".join(secondary_parts):
            secondary_parts.append(coord_str)

    # Combine primary and secondary parts for the final display string
    display_string_parts = primary_parts
    if secondary_parts:
        display_string_parts.append(f"({' / '.join(secondary_parts)})")
    
    if not display_string_parts:
        return "Unknown Location"
    
    return " ".join(display_string_parts).strip()


def format_current_air_quality(data: Dict[str, Any]) -> str:
    """
    Formats raw air quality data (e.g., from OpenAQ /latest endpoint) into a
    human-readable string for current conditions.

    Args:
        data: A dictionary containing 'results', where each result is a
              measurement item.

    Returns:
        A formatted string summarizing current air quality, or a message
        indicating no data.
    """
    results = data.get('results', [])
    if not results:
        return "No current air quality data available for the specified criteria."

    # Use a defaultdict where the key is a tuple representing the location
    # and the value is a dictionary to hold consolidated info for that location.
    grouped_data: Dict[Tuple, Dict[str, Any]] = defaultdict(lambda: {
        'display_name': '',  # Human-readable name for display
        'parameters': {},    # Consolidated parameters and their values/units
        'lastUpdated': None, # Most recent update timestamp across all parameters for this location
        'coordinates': None  # Raw coordinates from the API response
    })

    for item in results:
        grouping_key = _get_location_grouping_key(item)
        
        # Populate display_name and coordinates once per group (first item encountered for this key)
        if not grouped_data[grouping_key]['display_name']:
            grouped_data[grouping_key]['display_name'] = _get_display_location_string(item)
            grouped_data[grouping_key]['coordinates'] = item.get('coordinates')

        param = item.get('parameter', 'unknown').lower()
        value = item.get('value')
        unit = item.get('unit')
        
        # Keep track of the latest `lastUpdated` timestamp for the location
        item_last_updated = item.get('lastUpdated')
        current_last_updated = grouped_data[grouping_key]['lastUpdated']
        
        if item_last_updated:
            # Compare ISO strings directly (lexicographical comparison works for ISO 8601)
            if current_last_updated is None or item_last_updated > current_last_updated:
                grouped_data[grouping_key]['lastUpdated'] = item_last_updated

        # Only add parameter if value is present and this parameter hasn't been added yet
        # (to avoid showing redundant entries for the same parameter from different sensors at the same loc)
        if value is not None and param not in grouped_data[grouping_key]['parameters']:
            formatted_value = f"{value:.2f}" if isinstance(value, (int, float)) else str(value)
            grouped_data[grouping_key]['parameters'][param] = f"{formatted_value} {unit if unit else ''}".strip()

    output_lines = ["--- Current Air Quality Report ---"]

    # Iterate through sorted keys for consistent output order
    for grouping_key in sorted(grouped_data.keys()):
        loc_data = grouped_data[grouping_key]
        
        output_lines.append(f"\nLocation: {loc_data['display_name']}")
        
        if loc_data['coordinates']:
            lat = loc_data['coordinates'].get('latitude')
            lon = loc_data['coordinates'].get('longitude')
            if lat is not None and lon is not None:
                output_lines.append(f"  Coordinates: Lat {lat:.4f}, Lon {lon:.4f}")
        
        if loc_data['lastUpdated']:
            output_lines.append(f"  Last Updated: {_format_datetime_display(loc_data['lastUpdated'])}")
        
        if loc_data['parameters']:
            output_lines.append("  Parameters:")
            # Sort parameters alphabetically for consistent display
            for param in sorted(loc_data['parameters'].keys()):
                val_unit_str = loc_data['parameters'][param]
                output_lines.append(f"    - {param.upper()}: {val_unit_str}")
        else:
            output_lines.append("  No specific parameter data available for this location.")

    return "\n".join(output_lines)


def format_historical_air_quality(data: Dict[str, Any], limit_per_parameter: int = 5) -> str:
    """
    Formats raw air quality data for historical trends or snapshots.
    Assumes data from an endpoint like /measurements which provides
    multiple readings over time for various parameters.

    Args:
        data: A dictionary containing 'results', where each result is a
              measurement item.
        limit_per_parameter: The maximum number of historical entries to show
                             for each parameter at a given location.

    Returns:
        A formatted string summarizing historical air quality, or a message
        indicating no data.
    """
    results = data.get('results', [])
    if not results:
        return "No historical air quality data available for the specified criteria."

    # Group data first by location, then by parameter
    grouped_data: Dict[Tuple, Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    # Store display names and coordinates separately to avoid redundancy for each measurement
    location_details: Dict[Tuple, Dict[str, Any]] = {}

    for item in results:
        grouping_key = _get_location_grouping_key(item)
        
        # Store location display info once per grouping key
        if grouping_key not in location_details:
            location_details[grouping_key] = {
                'display_name': _get_display_location_string(item),
                'coordinates': item.get('coordinates', {})
            }
        
        param = item.get('parameter', 'unknown').lower()
        
        measurement_entry = {
            'value': item.get('value'),
            'unit': item.get('unit'),
            'lastUpdated': item.get('lastUpdated')
        }
        grouped_data[grouping_key][param].append(measurement_entry)
    
    output_lines = ["--- Historical Air Quality Report ---"]

    # Iterate through sorted keys for consistent output order
    for grouping_key in sorted(grouped_data.keys()):
        loc_info = location_details[grouping_key]
        
        output_lines.append(f"\nLocation: {loc_info['display_name']}")
        if loc_info['coordinates']:
            lat = loc_info['coordinates'].get('latitude')
            lon = loc_info['coordinates'].get('longitude')
            if lat is not None and lon is not None:
                output_lines.append(f"  Coordinates: Lat {lat:.4f}, Lon {lon:.4f}")
        
        if not grouped_data[grouping_key]:
            output_lines.append("  No historical parameter data available for this location.")
            continue

        output_lines.append("  Parameters History:")
        for param in sorted(grouped_data[grouping_key].keys()): # Sort parameters alphabetically
            measurements = grouped_data[grouping_key][param]
            
            # Sort measurements by timestamp, newest first
            sorted_measurements = sorted(
                measurements,
                key=lambda x: x.get('lastUpdated', '') if x.get('lastUpdated') else '',
                reverse=True
            )
            
            output_lines.append(f"    - {param.upper()}:")
            if not sorted_measurements:
                output_lines.append("      No data points.")
                continue

            # Display a limited number of the most recent entries
            for entry in sorted_measurements[:limit_per_parameter]:
                value = entry.get('value')
                unit = entry.get('unit')
                last_updated = entry.get('lastUpdated')

                formatted_value = f"{value:.2f}" if isinstance(value, (int, float)) else str(value)
                val_unit_str = f"{formatted_value} {unit if unit else ''}".strip()
                time_str = _format_datetime_display(last_updated)

                output_lines.append(f"      - {time_str}: {val_unit_str}")
            
            if len(sorted_measurements) > limit_per_parameter:
                output_lines.append(f"      (and {len(sorted_measurements) - limit_per_parameter} more entries, showing {limit_per_parameter} most recent.)")

    return "\n".join(output_lines)
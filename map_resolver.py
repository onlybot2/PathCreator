# map_resolver.py

"""
Handles map position data lookups using local CSV files.

This module loads map data from CSV files into memory at startup and provides
functions to fetch map data either by map ID or by coordinates. Results are
cached to optimize repeated lookups.

CSV Files:
- all_maps.csv: Contains all maps in the game (used for mapID → coordinates)
- all_world_visible_maps.csv: Contains visible world maps (used for coordinates → mapID)
"""

import csv
from typing import Optional, Dict, Any, List

# In-memory caches
MAP_ID_TO_DATA_CACHE: Dict[str, Optional[Dict[str, Any]]] = {}
COORD_TO_DATA_CACHE: Dict[str, List[Dict[str, Any]]] = {}

# CSV data loaded at module initialization
ALL_MAPS_BY_ID: Dict[str, Dict[str, Any]] = {}
WORLD_MAPS_BY_COORD: Dict[str, List[Dict[str, Any]]] = {}


def _load_csv_data():
    """
    Loads map data from CSV files into memory dictionaries.
    
    This function is called once at module initialization to populate:
    - ALL_MAPS_BY_ID: Dictionary mapping map IDs to map data
    - WORLD_MAPS_BY_COORD: Dictionary mapping coordinates to lists of maps
    """
    global ALL_MAPS_BY_ID, WORLD_MAPS_BY_COORD
    
    # Load all_maps.csv for map ID lookups
    try:
        with open('all_maps.csv', 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                map_id = row['id']
                ALL_MAPS_BY_ID[map_id] = {
                    'id': map_id,
                    'posX': int(row['posX']),
                    'posY': int(row['posY']),
                    'subAreaId': int(row['subAreaId']),
                    'nameId': int(row['nameId']),
                    'regionName': row['regionName']
                }
        print(f"[MapResolver] Loaded {len(ALL_MAPS_BY_ID)} maps from all_maps.csv")
    except FileNotFoundError:
        print("[MapResolver] Warning: all_maps.csv not found")
    except Exception as e:
        print(f"[MapResolver] Error loading all_maps.csv: {e}")
    
    # Load all_world_visible_maps.csv for coordinate lookups
    try:
        with open('all_world_visible_maps.csv', 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                x = int(row['posX'])
                y = int(row['posY'])
                coord_key = f"{x},{y}"
                
                map_data = {
                    'id': row['id'],
                    'posX': x,
                    'posY': y,
                    'subAreaId': int(row['subAreaId']),
                    'nameId': int(row['nameId']),
                    'regionName': row['regionName']
                }
                
                if coord_key not in WORLD_MAPS_BY_COORD:
                    WORLD_MAPS_BY_COORD[coord_key] = []
                WORLD_MAPS_BY_COORD[coord_key].append(map_data)
        
        print(f"[MapResolver] Loaded {len(WORLD_MAPS_BY_COORD)} coordinate entries from all_world_visible_maps.csv")
    except FileNotFoundError:
        print("[MapResolver] Warning: all_world_visible_maps.csv not found")
    except Exception as e:
        print(f"[MapResolver] Error loading all_world_visible_maps.csv: {e}")


def fetch_data_by_mapid(map_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetches map data for a given map ID from the CSV data.
    
    Args:
        map_id: The map ID as a string
    
    Returns:
        A dictionary containing map data with keys: 'id', 'posX', 'posY', 
        'subAreaId', 'nameId', 'regionName'.
        Returns None if the map ID is not found.
    """
    # Check the cache first
    if map_id in MAP_ID_TO_DATA_CACHE:
        return MAP_ID_TO_DATA_CACHE[map_id]

    # Look up the map in the CSV data
    if map_id in ALL_MAPS_BY_ID:
        map_data = ALL_MAPS_BY_ID[map_id]
        
        # Cache the result for future lookups
        MAP_ID_TO_DATA_CACHE[map_id] = map_data
        
        return map_data
    else:
        # Map ID not found in CSV data
        print(f"[MapResolver] Map ID {map_id} not found in CSV data")
        
        # Cache the negative result to avoid repeated lookups
        MAP_ID_TO_DATA_CACHE[map_id] = None
        
        return None


def fetch_data_by_coord(x: int, y: int) -> List[Dict[str, Any]]:
    """
    Fetches a list of maps at a specific coordinate from the CSV data.
    
    Multiple maps can exist at the same coordinate (e.g., different dungeons,
    different floors of the same area).
    
    Args:
        x: The x coordinate
        y: The y coordinate
    
    Returns:
        A list of map data dictionaries at the given coordinate.
        Each dictionary contains keys: 'id', 'posX', 'posY', 'subAreaId', 
        'nameId', 'regionName'.
        Returns an empty list if no maps are found at the coordinate.
    """
    coord_key = f"{x},{y}"
    
    # Check the cache first
    if coord_key in COORD_TO_DATA_CACHE:
        return COORD_TO_DATA_CACHE[coord_key]
    
    # Look up the coordinate in the CSV data
    maps_at_coord = WORLD_MAPS_BY_COORD.get(coord_key, [])
    
    # Cache the result (even if empty)
    COORD_TO_DATA_CACHE[coord_key] = maps_at_coord
    
    return maps_at_coord


# Load CSV data when the module is imported
_load_csv_data()
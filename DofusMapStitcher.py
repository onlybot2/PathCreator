import requests
from PIL import Image
from io import BytesIO
import concurrent.futures
import sys

class MapDownloadError(Exception):
    """Custom exception to halt execution on download failure."""
    pass

class DofusMapStitcher:
    """
    Orchestrates the downloading and stitching of Dofus map tiles.
    """
    
    BASE_URL = "https://api.dofusdb.fr/img/worlds"
    TILE_SIZE = 250
    
    # Grid configuration: Zoom Level -> (Columns, Rows)
    # Note: Keys are numbers. 1 matches 1.0 in Python dictionary lookups.
    GRID_CONFIG = {
        1: {'cols': 40, 'rows': 32},
        0.8: {'cols': 32, 'rows': 26},
    }

    def __init__(self, world_id=1, zoom=1, output_filename="dofus_world_map.png"):
        """
        Initialize the stitcher.
        """
        # Ensure zoom is treated as a number for config lookup
        if zoom not in self.GRID_CONFIG:
            raise ValueError(f"Zoom level {zoom} is not configured. Available: {list(self.GRID_CONFIG.keys())}")

        self.world_id = world_id
        self.zoom = zoom
        self.output_filename = output_filename
        
        self.cols = self.GRID_CONFIG[zoom]['cols']
        self.rows = self.GRID_CONFIG[zoom]['rows']
        self.total_tiles = self.cols * self.rows

    def _get_tile_url(self, img_id):
        """
        Generates the API URL.
        Crucial Fix: Formats 1.0 as "1" and 0.8 as "0.8".
        """
        # :g removes insignificant trailing zeros
        zoom_str = f"{self.zoom:g}"
        return f"{self.BASE_URL}/{self.world_id}/{zoom_str}/{img_id}.jpg"

    def _download_tile(self, img_id):
        """
        Downloads a single tile.
        Raises MapDownloadError immediately if status != 200.
        """
        url = self._get_tile_url(img_id)
        try:
            response = requests.get(url, timeout=10)
            
            if response.status_code != 200:
                # STOP IMMEDIATELY
                raise MapDownloadError(f"HTTP {response.status_code} at URL: {url}")
                
            img = Image.open(BytesIO(response.content))
            img.load()  # Force load into memory
            return img_id, img
            
        except requests.RequestException as e:
            raise MapDownloadError(f"Network error at {url}: {str(e)}")

    def build_map(self):
        full_width = self.cols * self.TILE_SIZE
        full_height = self.rows * self.TILE_SIZE
        
        print(f"--- Starting Map Build ---")
        print(f"Zoom: {self.zoom:g}")
        print(f"Grid: {self.cols}x{self.rows} ({self.total_tiles} tiles)")
        
        canvas = Image.new('RGB', (full_width, full_height))
        tile_ids = list(range(1, self.total_tiles + 1))

        print("Downloading tiles...")

        # We use a ThreadPoolExecutor.
        # If an exception occurs, we must catch it and exit.
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
                # Map futures to IDs
                future_to_id = {executor.submit(self._download_tile, tid): tid for tid in tile_ids}
                
                completed = 0
                for future in concurrent.futures.as_completed(future_to_id):
                    # Result() will re-raise the MapDownloadError if one occurred
                    img_id, tile_img = future.result()
                    
                    # Calculate position (ID is 1-based)
                    idx = img_id - 1
                    row = idx // self.cols
                    col = idx % self.cols
                    
                    x = col * self.TILE_SIZE
                    y = row * self.TILE_SIZE
                    
                    canvas.paste(tile_img, (x, y))
                    
                    completed += 1
                    if completed % 50 == 0:
                        sys.stdout.write(f"\rProgress: {completed}/{self.total_tiles}")
                        sys.stdout.flush()

            print(f"\r\nStitching complete. Saving to {self.output_filename}...")
            canvas.save(self.output_filename, format="PNG", optimize=True)
            print("Done!")

        except MapDownloadError as e:
            print(f"\n\n[CRITICAL ERROR] Download failed.")
            print(f"Reason: {e}")
            print("Aborting script to prevent invalid map generation.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\n[UNEXPECTED ERROR] {e}")
            sys.exit(1)

if __name__ == "__main__":
    # Configured for Zoom 1 (Integer)
    zoom=0.8
    stitcher = DofusMapStitcher(zoom=zoom, output_filename="dofus_map_zoom_" + str(zoom) + ".png")
    stitcher.build_map()
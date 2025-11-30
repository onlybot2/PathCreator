import pygame
import sys
import argparse
import tkinter as tk
from tkinter import filedialog, messagebox
import re
import csv

# --- 1. Argument Parsing ---
def parse_coord(coord_string):
    """
    Helper function for argparse to validate 'x,y' coordinate strings.
    """
    try:
        x, y = map(int, coord_string.split(','))
        return (x, y)
    except ValueError:
        raise argparse.ArgumentTypeError(f"Coordinates must be in 'x,y' format, not '{coord_string}'")

def parse_args():
    """
    Sets up and parses command-line arguments.
    """
    parser = argparse.ArgumentParser(
        description="A Pygame tool to draw paths on a pan-able, infinite grid.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument(
        '-c', '--center', type=parse_coord, default='0,0',
        help="The logical coordinate to center the view on at startup."
    )
    parser.add_argument(
        '-o', '--output', type=str, default='saved_path.lua',
        help="The default filename for the saved Lua path."
    )
    return parser.parse_args()

# --- 2. Pygame Constants ---

CELL_WIDTH = 60
CELL_HEIGHT = 43

BUTTON_PANEL_HEIGHT = 50 
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (220, 220, 220)
GAP_LINE_COLOR = (128, 128, 128)
BUTTON_COLOR_RESET = (220, 0, 0)
BUTTON_COLOR_SAVE = (0, 150, 0)
BUTTON_COLOR_LOAD = (0, 100, 200)
BUTTON_TEXT_COLOR = (255, 255, 255)


NON_EXISTING_CSV_FILE = 'dofus_maps_non_existing.csv'
# Dark Gray with Alpha (R, G, B, A). A=150 is approx 60% opacity (0-255).
NON_EXISTING_COLOR_RGBA = (40, 40, 40, 150) 

GREEN_LINE = (0, 175, 0)
BLUE_LINE = (0, 0, 200)
PURPLE_LINE = (150, 0, 150)
ORANGE_LINE = (200, 100, 0)
SELECTABLE_COLORS = [GREEN_LINE, BLUE_LINE, PURPLE_LINE, ORANGE_LINE]

GRID_WIDTH_DISPLAY = 20
GRID_HEIGHT_DISPLAY = 20

LEGEND_PANEL_WIDTH = 120
LEGEND_BG_COLOR = (240, 240, 240)

# --- Special Coordinates ---
HAVENBAG_COORD = (0, 0) 
HAVENBAG_MAP_ID = "162791424" 
LIGHT_BLUE = (173, 216, 230)
ZAAP_COORDS = {
(-78, -41): '54172969',
 (-77, -73): '54172489',
 (-67, 29): '179306497',
 (-46, 18): '154642',
 (-34, -8): '100270593',
 (-31, -56): '212600323',
 (-27, -36): '142087694',
 (-26, 37): '212861955',
 (-25, 12): '171967506',
 (-21, -58): '158859268',
 (-20, -20): '164364304',
 (-17, -47): '147590153',
 (-16, 1): '73400320',
 (-15, 25): '179831296',
 (-13, -28): '165152263',
 (-12, 19): '64487936',
 (-12, 29): '180355584',
 (-11, -36): '165153537',
 (-5, -23): '84806401',
 (-5, -8): '185860609',
 (-3, -42): '156240386',
 (-2, 0): '88213271',
 (-1, 13): '88212746',
 (-1, 24): '88212481',
 (0, -56): '126094107',
 (1, -32): '120062979',
 (3, -5): '68552706',
 (5, -18): '191105026',
 (5, 7): '88082704',
 (7, -4): '68419587',
 (10, 22): '88085249',
 (13, 26): '95422468',
 (13, 35): '115083777',
 (15, -58): '173278210',
 (20, -29): '207619076',
 (25, -4): '99615238',
 (27, -14): '115737095',
 (35, 12): '156762120',
 (39, -82): '223349001',
 (40, -44): '207095811'
 }

# --- Background Map Config ---
MAP_IMAGE_PATH = 'world_map.png' 
MAP_IMAGE_LOGICAL_ORIGIN = (-94, -100)
# ---------------------------------

# --- 3. Load Logic ---
def load_non_existing_maps(filename):
    """
    [New Function] Loads coordinates from a CSV file into a set.
    Format expected: x,y (with optional header)
    Exits the program if the file is not found (Option A).
    """
    coords_set = set()
    print(f"[Init] Loading non-existing maps from {filename}...")
    
    try:
        with open(filename, 'r', newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 2:
                    try:
                        x = int(row[0])
                        y = int(row[1])
                        coords_set.add((x, y))
                    except ValueError:
                        continue
                        
    except FileNotFoundError:
        print(f"\n[CRITICAL ERROR] The file '{filename}' was not found.")
        print("Please ensure the CSV file is in the same directory as this script.")
        print("Exiting program.")
        sys.exit(1)
    except Exception as e:
        print(f"\n[CRITICAL ERROR] An unexpected error occurred loading '{filename}': {e}")
        sys.exit(1)
        
    print(f"[Init] Successfully loaded {len(coords_set)} non-existing map coordinates.")
    return coords_set

def load_path_from_lua():
    """Opens a file dialog and loads paths from a Lua file."""
    root = tk.Tk()
    root.withdraw()
    
    filename = filedialog.askopenfilename(
        title="Select Lua file to load",
        filetypes=[("Lua files", "*.lua"), ("All files", "*.*")],
        defaultextension=".lua"
    )
    
    if not filename:
        print("Load cancelled - no file selected")
        root.destroy()
        return None
    
    print(f"Attempting to load: {filename}")
    
    try:
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            print("UTF-8 encoding failed. Retrying with 'latin-1'.")
            with open(filename, 'r', encoding='latin-1') as f:
                content = f.read()
        
        move_function_pattern = r'function\s+move\s*\([^)]*\)([\s\S]*?)end\s*(?=function|\Z)'
        match = re.search(move_function_pattern, content)
        
        if match:
            print("Found 'move' function, searching for chemins within it.")
            search_content = match.group(1)
        else:
            print("No 'move' function found, searching entire file for chemins.")
            search_content = content
            
        print(f"File read successfully, length: {len(content)} chars")
        
        paths = []
        chemin_blocks = re.split(r'(?:^|\n)\s*(?:if|elseif)\s+chemin\s*==\s*(\d+)\s+then', search_content)
        
        for i in range(1, len(chemin_blocks), 2):
            if i + 1 >= len(chemin_blocks):
                break
            
            chemin_num = int(chemin_blocks[i])
            block_content = chemin_blocks[i + 1]
            
            map_pattern_coords = r'map\s*=\s*"(-?\d+),(-?\d+)"'
            coords = [(int(x), int(y)) for x, y in re.findall(map_pattern_coords, block_content)]
            
            if not coords:
                print(f"  Chemin {chemin_num}: No 'map=\"x,y\"' found. Trying comment format '... --x,y'.")
                map_pattern_comments = r'map\s*=\s*".*?".*?--\s*(-?\d+),(-?\d+)'
                coords = [(int(x), int(y)) for x, y in re.findall(map_pattern_comments, block_content)]
            
            print(f"  Chemin {chemin_num}: {len(coords)} coordinates found")
            
            if coords:
                color_index = (chemin_num - 1) % len(SELECTABLE_COLORS)
                paths.append({
                    'coords': coords,
                    'color': SELECTABLE_COLORS[color_index]
                })
        
        print(f"Found {len(paths)} total paths with coordinates")
        root.destroy()
        
        if paths:
            root2 = tk.Tk()
            root2.withdraw()
            replace = messagebox.askyesno(
                "Load Paths",
                f"Found {len(paths)} path(s) in {filename}.\n\nReplace current paths or append to them?",
                detail="Click 'Yes' to REPLACE, 'No' to APPEND"
            )
            root2.destroy()
            print(f"User chose: {'REPLACE' if replace else 'APPEND'}")
            return {'paths': paths, 'replace': replace, 'filename': filename}
        else:
            print("No valid paths found in file")
            root2 = tk.Tk()
            root2.withdraw()
            messagebox.showwarning("No Paths Found", f"No valid paths found in {filename}")
            root2.destroy()
            return None
            
    except Exception as e:
        print(f"ERROR loading file: {e}")
        import traceback
        traceback.print_exc()
        root2 = tk.Tk()
        root2.withdraw()
        messagebox.showerror("Load Error", f"Error loading file:\n{str(e)}")
        root2.destroy()
        return None

# --- 4. Save Logic ---
try:
    from map_resolver import fetch_data_by_coord
except ImportError:
    print("[Warning] map_resolver not found. Save logic may fail if advanced features are needed.")
    def fetch_data_by_coord(x, y): return []

def get_direction(current_coord, next_coord):
    x1, y1 = current_coord
    x2, y2 = next_coord
    dx, dy = x2 - x1, y2 - y1
    if dx == 1 and dy == 0: return "right"
    if dx == -1 and dy == 0: return "left"
    if dx == 0 and dy == 1: return "bottom"
    if dx == 0 and dy == -1: return "top"
    return f"goto:{x2},{y2}" 

def save_path_to_lua(all_paths, default_filename):
    root = tk.Tk()
    root.withdraw()
    
    filename = filedialog.asksaveasfilename(
        title="Save paths as",
        defaultextension=".lua",
        initialfile=default_filename,
        filetypes=[("Lua files", "*.lua"), ("All files", "*.*")]
    )
    
    root.destroy()
    
    if not filename:
        print("Save cancelled.")
        return None
    
    print(f"Attempting to save path segments to {filename}...")
    default_header = [
        "chemin = 1",
        "MAX_PODS = 90",
        "",
    ]

    default_footer = [
        "end",
        "end",
        "-- End of auto-generated path file"
    ]
    
    if not all_paths:
        print("Path is empty. Nothing to save.")
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                for line in default_header:
                    f.write(line + "\n")
                f.write("function move()\n")
                f.write("    -- No paths saved.\n")
                f.write("end\n")
                for line in default_footer:
                    f.write(line + "\n")
            print("Saved empty file.")
        except Exception as e:
            print(f"An error occurred writing to {filename}: {e}")
        return filename

    lua_output_lines = default_header.copy()
    lua_output_lines.append("function move()")

    for i, path_dict in enumerate(all_paths):
        chemin_number = i + 1
        coords_list = path_dict['coords']
        if chemin_number == 1:
            lua_output_lines.append(f"if chemin == {chemin_number} then")
        else:
            lua_output_lines.append(f"elseif chemin == {chemin_number} then")
        lua_output_lines.append("    return {")
        
        segment_lua_lines = []
        print(f"[SavePath] Chemin {chemin_number}: Checking for special coords...")
        for coord in coords_list:
            if coord in ZAAP_COORDS:
                target_map_id = ZAAP_COORDS[coord] 
                comment = f"-- Havenbag to {coord}"
                line = f'        {{ map = "{HAVENBAG_MAP_ID}", changeMap = "usezaap:{target_map_id}" }}, {comment}'
                if line not in segment_lua_lines:
                    segment_lua_lines.append(line)
                    print(f"  Added HB link to {coord} (MapID: {target_map_id})")
        if len(coords_list) >= 2:
            try:
                first_x, first_y = coords_list[0]
                current_maps_list = fetch_data_by_coord(first_x, first_y)
            except Exception as e:
                print(f"[SavePath] Error fetching initial coord data for {coords_list[0]}: {e}")
                current_maps_list = [] 

            for j in range(len(coords_list) - 1):
                current_coord = coords_list[j]
                next_coord = coords_list[j+1]
                comment_str = f"-- {current_coord[0]},{current_coord[1]}"
                
                is_special_jump = False
                if not is_adjacent(current_coord, next_coord) and (current_coord in ZAAP_COORDS or next_coord in ZAAP_COORDS):
                    if current_coord == (5, 5) and next_coord in ZAAP_COORDS:
                        target_zaap_name = ZAAP_COORDS[next_coord]
                        target_maps = fetch_data_by_coord(next_coord[0], next_coord[1])
                        if target_maps:
                            target_map_id = target_maps[0]['id'] 
                            comment = f"-- Havenbag to {target_zaap_name} {next_coord}"
                            line = f'        {{ map = "{HAVENBAG_MAP_ID}", changeMap = "usezaap:{target_map_id}" }}, {comment}'
                            segment_lua_lines.append(line)
                            current_maps_list = target_maps 
                            is_special_jump = True

                    elif current_coord in ZAAP_COORDS and next_coord in ZAAP_COORDS:
                        current_zaap_name = ZAAP_COORDS[current_coord]
                        target_zaap_name = ZAAP_COORDS[next_coord]
                        current_maps = fetch_data_by_coord(current_coord[0], current_coord[1])
                        target_maps = fetch_data_by_coord(next_coord[0], next_coord[1])

                        if current_maps and target_maps:
                            current_map_id = current_maps[0]['id']
                            target_map_id = target_maps[0]['id']
                            comment = f"-- Zaap {current_zaap_name} to {target_zaap_name}"
                            line = f'        {{ map = "{current_map_id}", changeMap = "usezaap:{target_map_id}" }}, {comment}'
                            segment_lua_lines.append(line)
                            current_maps_list = target_maps 
                            is_special_jump = True

                if is_special_jump:
                    continue 
                
                try:
                    next_x, next_y = next_coord
                    next_maps_list = fetch_data_by_coord(next_x, next_y)
                except Exception as e:
                    print(f"[SavePath] Error fetching next coord data for {next_coord}: {e}")
                    next_maps_list = []

                found_pairs = []
                if len(current_maps_list) == 1 and len(next_maps_list) == 1:
                    try:
                        current_map_id = current_maps_list[0]['id']
                        next_map_id = next_maps_list[0]['id']
                        line = f'        {{ map = "{current_map_id}", changeMap = "goto:{next_map_id}", gather = true }}, {comment_str}'
                        segment_lua_lines.append(line)
                    except (KeyError, IndexError) as e:
                        print(f"[SavePath] ERROR: Failed to process Simple Path for {current_coord} -> {next_coord}: {e}")
                
                elif current_maps_list and next_maps_list:
                    for current_map in current_maps_list:
                        current_sub_area = current_map.get('subAreaId')
                        current_map_id = current_map.get('id')
                        if not current_sub_area or not current_map_id: continue 
                            
                        for next_map in next_maps_list:
                            if next_map.get('subAreaId') == current_sub_area:
                                next_map_id = next_map.get('id')
                                if not next_map_id: continue
                                line = f'        {{ map = "{current_map_id}", changeMap = "goto:{next_map_id}", gather = true }}, {comment_str}'
                                found_pairs.append(line)
                                break 

                    if found_pairs:
                        segment_lua_lines.extend(found_pairs)
                    else:
                        map_str = f"{current_coord[0]},{current_coord[1]}"
                        direction = get_direction(current_coord, next_coord)
                        line = f'        {{ map = "{map_str}", changeMap = "{direction}", gather = true }}, {comment_str}'
                        segment_lua_lines.append(line)
                else:
                    if current_coord not in ZAAP_COORDS:
                        map_str = f"{current_coord[0]},{current_coord[1]}"
                        direction = get_direction(current_coord, next_coord)
                        line = f'        {{ map = "{map_str}", changeMap = "{direction}", gather = true }}, {comment_str}'
                        segment_lua_lines.append(line)

                current_maps_list = next_maps_list
        
        segment_lua_lines = list(dict.fromkeys(segment_lua_lines))
        lua_output_lines.extend(segment_lua_lines)
        lua_output_lines.append("    }")
    
    if all_paths:
        lua_output_lines.append("end")
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            for line in lua_output_lines:
                f.write(line + "\n")
        print(f"\nSuccessfully saved path to {filename}!")
        return filename
    except Exception as e:
        print(f"An error occurred writing to {filename}: {e}")
        return None

# --- 5. Main Game ---
def main_game(center_coord, default_output_filename, non_existing_coords):
    """
    Main Pygame application loop.
    [Updated] Accepts non_existing_coords set.
    """
    # --- 5a. Setup Grid Dimensions ---
    start_x = center_coord[0] - (GRID_WIDTH_DISPLAY // 2)
    start_y = center_coord[1] - (GRID_HEIGHT_DISPLAY // 2)
    initial_start_coord = (start_x, start_y)
    
    GRID_PIXEL_WIDTH = CELL_WIDTH * GRID_WIDTH_DISPLAY
    GRID_PIXEL_HEIGHT = CELL_HEIGHT * GRID_HEIGHT_DISPLAY
    
    WINDOW_WIDTH = LEGEND_PANEL_WIDTH + GRID_PIXEL_WIDTH
    WINDOW_HEIGHT = GRID_PIXEL_HEIGHT + BUTTON_PANEL_HEIGHT

    # --- 5b. Setup Pygame ---
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    # We create a single cell-sized surface with Alpha, fill it once,
    # and blit it multiple times. This is efficient.
    non_existing_cell_surface = pygame.Surface((CELL_WIDTH, CELL_HEIGHT), pygame.SRCALPHA)
    non_existing_cell_surface.fill(NON_EXISTING_COLOR_RGBA)

    try:
        map_image = pygame.image.load(MAP_IMAGE_PATH).convert()
        print(f"Successfully loaded map image: {MAP_IMAGE_PATH}")
    except pygame.error as e:
        print(f"Warning: Could not load map image '{MAP_IMAGE_PATH}'. Check file? {e}")
        map_image = None

    try:
        GRID_FONT = pygame.font.SysFont('Arial', 12)
        BUTTON_FONT = pygame.font.SysFont('Arial', 20, bold=True)
        LEGEND_FONT = pygame.font.SysFont('Arial', 14)
    except:
        GRID_FONT = pygame.font.SysFont(None, 15)
        BUTTON_FONT = pygame.font.SysFont(None, 24)
        LEGEND_FONT = pygame.font.SysFont(None, 18)

    # --- 5c. Main Variables ---
    all_paths = [] 
    visited_set = {}
    drawing = False
    pending_split_paths = None
    erasing = False
    active_path_index = None 
    last_cell_erased = None 
    
    current_active_color = GREEN_LINE
    current_filename = default_output_filename
    
    camera_logical_coord = initial_start_coord 
    panning = False
    pan_start_pos = None 
    pan_start_camera_logical = None 
    prioritized_path_index = None
    
    # --- Button Layout ---
    button_width, button_height = 100, 30
    button_y = GRID_PIXEL_HEIGHT + (BUTTON_PANEL_HEIGHT - button_height) // 2
    
    color_cycle_button_size = 30
    color_cycle_button_y = GRID_PIXEL_HEIGHT + (BUTTON_PANEL_HEIGHT - color_cycle_button_size) // 2
    color_cycle_button_x = LEGEND_PANEL_WIDTH + 10
    color_cycle_button_rect = pygame.Rect(
        color_cycle_button_x,
        color_cycle_button_y,
        color_cycle_button_size,
        color_cycle_button_size
    )
    
    load_button_rect = pygame.Rect(color_cycle_button_x + color_cycle_button_size + 20, button_y, button_width, button_height)
    reset_button_rect = pygame.Rect((WINDOW_WIDTH // 2) - 50, button_y, button_width, button_height)
    save_button_rect = pygame.Rect((WINDOW_WIDTH * 3 // 4), button_y, button_width, button_height)

    # --- 5d. Helper & Drawing Functions ---
    
    def rebuild_visited_set():
        new_visited = {}
        for path_dict in all_paths:
            color = path_dict['color']
            for coord in path_dict['coords']:
                new_visited[coord] = color
        return new_visited

    def handle_erase(coord_to_erase):
        nonlocal all_paths 
        for path_dict in all_paths:
            if coord_to_erase in path_dict['coords']:
                path_dict['coords'] = [
                    coord for coord in path_dict['coords'] 
                    if coord != coord_to_erase
                ]
        
        all_paths = [
            path_dict for path_dict in all_paths 
            if path_dict['coords']
        ]

    def draw_legend(all_paths_list, prioritized_index):
        legend_rect = pygame.Rect(0, 0, LEGEND_PANEL_WIDTH, GRID_PIXEL_HEIGHT)
        pygame.draw.rect(screen, LEGEND_BG_COLOR, legend_rect)
        
        title_surf = LEGEND_FONT.render("Chemins", True, BLACK)
        screen.blit(title_surf, (10, 10))
        
        start_y = 40
        swatch_size = 15
        line_height = 20
        legend_entries = [] 
        
        for i, path_dict in enumerate(all_paths_list):
            chemin_number = i + 1
            color = path_dict['color']
            
            if start_y + line_height > GRID_PIXEL_HEIGHT:
                break 
                
            is_prioritized = (i == prioritized_index)
            entry_rect = pygame.Rect(5, start_y - 2, LEGEND_PANEL_WIDTH - 10, line_height)
            
            if is_prioritized:
                pygame.draw.rect(screen, (255, 255, 200), entry_rect, border_radius=3)
                
            swatch_rect = pygame.Rect(10, start_y, swatch_size, swatch_size)
            pygame.draw.rect(screen, color, swatch_rect)
            
            text_str = f"Chemin {chemin_number}"
            text_surf = LEGEND_FONT.render(text_str, True, BLACK)
            screen.blit(text_surf, (10 + swatch_size + 5, start_y))
            
            legend_entries.append((entry_rect, i))
            
            start_y += line_height
        
        return legend_entries

    def draw_map_background(map_image, camera_logical_coord):
        if map_image is None:
            return
        
        cam_x, cam_y = camera_logical_coord
        map_origin_x, map_origin_y = MAP_IMAGE_LOGICAL_ORIGIN
        
        delta_cells_x = map_origin_x - cam_x
        delta_cells_y = map_origin_y - cam_y
        
        draw_px = delta_cells_x * CELL_WIDTH
        draw_py = delta_cells_y * CELL_HEIGHT
        
        final_draw_x = draw_px + LEGEND_PANEL_WIDTH
        final_draw_y = draw_py
        
        screen.blit(map_image, (final_draw_x, final_draw_y))

    def draw_non_existing_cells(camera_logical_coord):
        """
        [New Helper] Draws the transparent dark overlay on non-existing maps.
        """
        cam_x, cam_y = camera_logical_coord
        
        # Only iterate through the visible grid cells checking if they exist in the set is O(1).
        for col in range(GRID_WIDTH_DISPLAY):
            for row in range(GRID_HEIGHT_DISPLAY):
                logical_x, logical_y = col + cam_x, row + cam_y
                
                if (logical_x, logical_y) in non_existing_coords:
                    rect_x = (col * CELL_WIDTH) + LEGEND_PANEL_WIDTH
                    rect_y = row * CELL_HEIGHT
                    
                    # Blit the pre-made semi-transparent surface
                    screen.blit(non_existing_cell_surface, (rect_x, rect_y))

    def draw_special_cells(camera_logical_coord):
        cam_x, cam_y = camera_logical_coord
        for col in range(GRID_WIDTH_DISPLAY):
            for row in range(GRID_HEIGHT_DISPLAY):
                logical_x, logical_y = col + cam_x, row + cam_y
                
                if (logical_x, logical_y) in ZAAP_COORDS:
                    rect_x = (col * CELL_WIDTH) + LEGEND_PANEL_WIDTH
                    rect_y = row * CELL_HEIGHT
                    pygame.draw.rect(screen, LIGHT_BLUE, (rect_x, rect_y, CELL_WIDTH, CELL_HEIGHT))

    def draw_grid():
        for x_offset in range(0, GRID_PIXEL_WIDTH + 1, CELL_WIDTH):
            x = x_offset + LEGEND_PANEL_WIDTH
            pygame.draw.line(screen, GRAY, (x, 0), (x, GRID_PIXEL_HEIGHT))
        for y in range(0, GRID_PIXEL_HEIGHT + 1, CELL_HEIGHT):
             pygame.draw.line(screen, GRAY, (LEGEND_PANEL_WIDTH, y), (WINDOW_WIDTH, y))

    def draw_coordinate_text():
        cam_x, cam_y = camera_logical_coord

        for col in range(GRID_WIDTH_DISPLAY):
            for row in range(GRID_HEIGHT_DISPLAY):
                logical_x, logical_y = col + cam_x, row + cam_y
                
                text_str = f"{logical_x},{logical_y}"
                text_surface = GRID_FONT.render(text_str, True, BLACK)
            
                rect_x = (col * CELL_WIDTH) + LEGEND_PANEL_WIDTH
                rect_y = row * CELL_HEIGHT
                
                text_rect = text_surface.get_rect(midtop=(rect_x + CELL_WIDTH // 2, rect_y + 3))

                screen.blit(text_surface, text_rect)

    def draw_path_lines(all_paths_list, active_color):
        cam_x, cam_y = camera_logical_coord

        def get_pixel_center(logical_coord):
            col = logical_coord[0] - cam_x
            row = logical_coord[1] - cam_y
        
            px = (col * CELL_WIDTH) + (CELL_WIDTH // 2) + LEGEND_PANEL_WIDTH
            py = (row * CELL_HEIGHT) + (CELL_HEIGHT // 2)
            return (px, py)
        
        paths_to_draw_first = []
        paths_to_draw_last = []

        for path_dict in all_paths_list:
            if path_dict['color'] == active_color:
                paths_to_draw_last.append(path_dict)
            else:
                paths_to_draw_first.append(path_dict)
        
        ordered_paths_to_draw = paths_to_draw_first + paths_to_draw_last

        for path_dict in ordered_paths_to_draw:
            coords_list = path_dict['coords']
            color = path_dict['color']
            if len(coords_list) < 2:
                continue 
            
            for i in range(len(coords_list) - 1):
                start_coord = coords_list[i]
                end_coord = coords_list[i+1]
                
                start_pos = get_pixel_center(start_coord)
                end_pos = get_pixel_center(end_coord)
                
                if is_adjacent(start_coord, end_coord):
                    pygame.draw.line(screen, color, start_pos, end_pos, 3)
                else:
                    pygame.draw.line(screen, GAP_LINE_COLOR, start_pos, end_pos, 2)
                    pygame.draw.circle(screen, GAP_LINE_COLOR, start_pos, 5, 2)
                    pygame.draw.circle(screen, GAP_LINE_COLOR, end_pos, 5, 2)

    def draw_ui():
        pygame.draw.rect(screen, current_active_color, color_cycle_button_rect)
        pygame.draw.rect(screen, BLACK, color_cycle_button_rect, 3) 
        
        pygame.draw.rect(screen, BUTTON_COLOR_LOAD, load_button_rect, border_radius=5)
        text_surface = BUTTON_FONT.render("LOAD", True, BUTTON_TEXT_COLOR)
        text_rect = text_surface.get_rect(center=load_button_rect.center)
        screen.blit(text_surface, text_rect)
        
        pygame.draw.rect(screen, BUTTON_COLOR_RESET, reset_button_rect, border_radius=5)
        text_surface = BUTTON_FONT.render("RESET", True, BUTTON_TEXT_COLOR)
        text_rect = text_surface.get_rect(center=reset_button_rect.center)
        screen.blit(text_surface, text_rect)
        
        pygame.draw.rect(screen, BUTTON_COLOR_SAVE, save_button_rect, border_radius=5)
        text_surface = BUTTON_FONT.render("SAVE", True, BUTTON_TEXT_COLOR)
        text_rect = text_surface.get_rect(center=save_button_rect.center)
        screen.blit(text_surface, text_rect)

    # --- 5e. Main Game Loop ---
    legend_entries = []
    
    while True:
        cam_x, cam_y = camera_logical_coord
        
        # --- Event Handling ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                print("--- Final Path Segments (for Save) ---")
                print(all_paths)
                pygame.quit()
                sys.exit()

            elif event.type == pygame.MOUSEBUTTONDOWN:
                pos = pygame.mouse.get_pos()
                prioritized_path_index = None
                
                # --- Left Click ---
                if event.button == 1: 
                    
                    if color_cycle_button_rect.collidepoint(pos):
                        current_color_index = SELECTABLE_COLORS.index(current_active_color)
                        next_color_index = (current_color_index + 1) % len(SELECTABLE_COLORS)
                        current_active_color = SELECTABLE_COLORS[next_color_index]
                        print(f"--- Color changed to {current_active_color} ---")
                    
                    elif pos[0] < LEGEND_PANEL_WIDTH:
                        for entry_rect, path_index in legend_entries:
                            if entry_rect.collidepoint(pos):
                                prioritized_path_index = path_index
                                current_active_color = all_paths[path_index]['color'] 
                                print(f"--- Prioritizing path {path_index} (Color: {current_active_color}) ---")
                                break
                    
                    elif load_button_rect.collidepoint(pos):
                        result = load_path_from_lua()
                        if result:
                            if result['replace']:
                                all_paths = result['paths']
                            else:
                                all_paths.extend(result['paths'])
                            visited_set = rebuild_visited_set()
                            current_filename = result['filename']
                            print(f"Total paths now: {len(all_paths)}")
                    
                    elif reset_button_rect.collidepoint(pos):
                        all_paths.clear() 
                        visited_set.clear()
                        active_path_index = None
                        current_active_color = GREEN_LINE
                        print("--- Path Reset ---")
                    
                    elif save_button_rect.collidepoint(pos):
                        saved_file = save_path_to_lua(all_paths, current_filename)
                        if saved_file:
                            current_filename = saved_file
                        if 'entry_rect' in locals() and entry_rect.collidepoint(pos):
                            prioritized_path_index = path_index
                    
                    elif pos[0] >= LEGEND_PANEL_WIDTH:
                        col = (pos[0] - LEGEND_PANEL_WIDTH) // CELL_WIDTH
                        row = pos[1] // CELL_HEIGHT
                        
                        if 0 <= col < GRID_WIDTH_DISPLAY and 0 <= row < GRID_HEIGHT_DISPLAY:
                            logical_x, logical_y = col + cam_x, row + cam_y
                            clicked_coord = (logical_x, logical_y)
                            
                            color_at_cell = visited_set.get(clicked_coord)
                            is_occupied_same_color = (color_at_cell == current_active_color)
                            
                            drawing = True 
                            found_path_to_continue = False
                            active_path_index = None

                            for i, path_dict in enumerate(all_paths):
                                path_coords = path_dict['coords']
                                path_color = path_dict['color']
                                
                                if not path_coords or path_color != current_active_color:
                                    continue 

                                if path_coords[-1] == clicked_coord:
                                    active_path_index = i
                                    found_path_to_continue = True
                                    print(f"Continuing path {i} from END.")
                                    break 
                                
                                if path_coords[0] == clicked_coord:
                                    path_dict['coords'].reverse()
                                    active_path_index = i
                                    found_path_to_continue = True
                                    print(f"Continuing path {i} from START (reversed).")
                                    break
                            
                            if color_at_cell == current_active_color and not found_path_to_continue:
                                print(f"Clicked on midpoint {clicked_coord} of the same color. Checking for gap...")
                                path_to_split_index = None
                                coord_internal_index = None
                                original_path_dict = None
                                
                                for i, path_dict in enumerate(all_paths):
                                    if path_dict['color'] != current_active_color:
                                        continue
                                    try:
                                        internal_index = path_dict['coords'].index(clicked_coord)
                                        if internal_index == 0 or internal_index == len(path_dict['coords']) - 1:
                                            continue
                                        path_to_split_index = i
                                        coord_internal_index = internal_index
                                        original_path_dict = path_dict
                                        break
                                    except ValueError:
                                        continue 

                                if path_to_split_index is not None:
                                    original_coords = original_path_dict['coords']
                                    prev_coord = original_coords[coord_internal_index - 1]
                                    next_coord = original_coords[coord_internal_index + 1]
                                    
                                    is_prev_adjacent = is_adjacent(prev_coord, clicked_coord)
                                    is_next_adjacent = is_adjacent(clicked_coord, next_coord)

                                    if is_prev_adjacent and is_next_adjacent:
                                        print(f"Clicked on a continuous midpoint. Ignoring click.")
                                        drawing = False 
                                        active_path_index = None
                                        found_path_to_continue = True 
                                    
                                    else:
                                        print(f"Clicked on a Gap Edge. Splitting path {path_to_split_index}.")
                                        original_color = original_path_dict['color']
                                        
                                        path_A_coords = original_coords[0 : coord_internal_index + 1] 
                                        path_B_coords = original_coords[coord_internal_index + 1 : ] 
                                        
                                        all_paths.pop(path_to_split_index)
                                        
                                        path_B_index = None
                                        if path_B_coords:
                                            all_paths.append({'coords': path_B_coords, 'color': original_color})
                                            path_B_index = len(all_paths) - 1 
                                        
                                        all_paths.append({'coords': path_A_coords, 'color': original_color})
                                        
                                        path_A_index = len(all_paths) - 1 
                                        active_path_index = path_A_index
                                        found_path_to_continue = True
                                        
                                        if path_B_index is not None:
                                            pending_split_paths = (path_A_index, path_B_index)
                                            print(f"  ... Stored pending split: ({path_A_index}, {path_B_index})")
                                        else:
                                            pending_split_paths = None
                                
                                else:
                                    print(f"Could not find path for occupied cell {clicked_coord}. Ignoring.")
                                    drawing = False
                                    active_path_index = None
                                    found_path_to_continue = True 

                            if not found_path_to_continue:
                                if is_occupied_same_color:
                                    print(f"Clicked on occupied cell {clicked_coord} *of the same color*. No action.")
                                    drawing = False 
                                    active_path_index = None
                                else:
                                    print(f"Creating new path at {clicked_coord} (on top of {color_at_cell}).")
                                    new_path = {'coords': [clicked_coord], 'color': current_active_color}
                                    all_paths.append(new_path)
                                    active_path_index = len(all_paths) - 1
                            
                            if drawing: 
                                visited_set = rebuild_visited_set()
                
                # --- Middle Click (Pan) ---
                elif event.button == 2: 
                    if pos[0] >= LEGEND_PANEL_WIDTH: 
                        panning = True
                        pan_start_pos = pos
                        pan_start_camera_logical = camera_logical_coord
                
                # --- Right Click (Erase) ---
                elif event.button == 3: 
                    if pos[0] >= LEGEND_PANEL_WIDTH:
                    
                        col = (pos[0] - LEGEND_PANEL_WIDTH) // CELL_WIDTH
                        row = pos[1] // CELL_HEIGHT
                        
                        if 0 <= col < GRID_WIDTH_DISPLAY and 0 <= row < GRID_HEIGHT_DISPLAY:
                            erasing = True
                            logical_x, logical_y = col + cam_x, row + cam_y
                            coord_to_erase = (logical_x, logical_y)
                            
                            if coord_to_erase in visited_set:
                                handle_erase(coord_to_erase)
                                visited_set = rebuild_visited_set() 
                            last_cell_erased = coord_to_erase

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    if pending_split_paths is not None:
                        try:
                            path_A_index, path_B_index = pending_split_paths
                            path_A_dict = all_paths[path_A_index]
                            path_B_dict = all_paths[path_B_index]
                            print(f"Re-stitching pending split: {path_A_index} and {path_B_index}")
                            new_coords = path_A_dict['coords']
                            new_coords.extend(path_B_dict['coords'])
                            stitched_path = {
                                'coords': new_coords,
                                'color': path_A_dict['color']
                            }
                            idx_high, idx_low = sorted([path_A_index, path_B_index], reverse=True)
                            all_paths.pop(idx_high)
                            all_paths.pop(idx_low)
                            all_paths.append(stitched_path)
                        except Exception as e:
                            print(f"ERROR: Failed to re-stitch path: {e}")
                        pending_split_paths = None

                    if drawing:
                        print(f"Path segments updated. Total segments: {len(all_paths)}")
                        visited_set = rebuild_visited_set()
                    drawing = False
                    active_path_index = None
                    
                elif event.button == 2:
                    panning = False
                elif event.button == 3:
                    erasing = False
                    last_cell_erased = None

            elif event.type == pygame.MOUSEMOTION:
                pos = pygame.mouse.get_pos()
            
                col = (pos[0] - LEGEND_PANEL_WIDTH) // CELL_WIDTH
                row = pos[1] // CELL_HEIGHT
                
                if panning:
                    current_pos = pos
                    dx_pixel = current_pos[0] - pan_start_pos[0]
                    dy_pixel = current_pos[1] - pan_start_pos[1]
                    
                    dx_cells, dy_cells = dx_pixel // CELL_WIDTH, dy_pixel // CELL_HEIGHT
                    
                    if dx_cells != 0 or dy_cells != 0:
                        new_camera_x = pan_start_camera_logical[0] - dx_cells
                        new_camera_y = pan_start_camera_logical[1] - dy_cells
                        camera_logical_coord = (new_camera_x, new_camera_y)
                        
                        pan_start_pos = (
                            pan_start_pos[0] + (dx_cells * CELL_WIDTH), 
                            pan_start_pos[1] + (dy_cells * CELL_HEIGHT)
                        )
                        pan_start_camera_logical = camera_logical_coord
                
                elif drawing and active_path_index is not None:
                    if 0 <= col < GRID_WIDTH_DISPLAY and 0 <= row < GRID_HEIGHT_DISPLAY:
                        current_coord = (col + cam_x, row + cam_y)
                        try:
                            while True: 
                                try:
                                    current_path_dict = all_paths[active_path_index]
                                    current_coords_list = current_path_dict['coords']
                                    active_color = current_path_dict['color']
                                except IndexError:
                                    print(f"Error: Active path index {active_path_index} is invalid. Stopping draw.")
                                    drawing = False
                                    break 

                                if not current_coords_list:
                                    drawing = False
                                    break 

                                last_coord = current_coords_list[-1]
                                if last_coord == current_coord:
                                    break 

                                path_to_merge_index = None
                                merge_type = None 
                                
                                for i, path_dict in enumerate(all_paths):
                                    if i == active_path_index: continue
                                    path_coords = path_dict['coords']
                                    path_color = path_dict['color']
                                    if not path_coords or path_color != active_color:
                                        continue

                                    if path_coords[0] == current_coord:
                                        path_to_merge_index = i
                                        merge_type = 'start'
                                        break
                                    if path_coords[-1] == current_coord:
                                        path_to_merge_index = i
                                        merge_type = 'end'
                                        break

                                if path_to_merge_index is not None:
                                    pending_split_paths = None
                                    print(f"MERGING active path {active_path_index} with path {path_to_merge_index}")
                                    idx_low, idx_high = sorted([active_path_index, path_to_merge_index])
                                    path_to_merge_dict = all_paths.pop(idx_high)
                                    active_path_dict = all_paths.pop(idx_low)
                                    
                                    active_coords = active_path_dict['coords']
                                    merge_coords = path_to_merge_dict['coords']
                                    
                                    if merge_type == 'end':
                                        active_coords.extend(reversed(merge_coords))
                                    else: 
                                        active_coords.extend(merge_coords)
                                    
                                    all_paths.append({
                                        'coords': active_coords,
                                        'color': active_color
                                    })
                                    active_path_index = len(all_paths) - 1
                                    visited_set = rebuild_visited_set()
                                    break
                                
                                elif is_adjacent(last_coord, current_coord):
                                    is_start_cell = (
                                        current_coords_list and 
                                        current_coord == current_coords_list[0]
                                    )
                                    color_at_cell = visited_set.get(current_coord)

                                    if (color_at_cell is None) or \
                                       (color_at_cell != active_color) or \
                                       (is_start_cell):
                                        
                                        current_coords_list.append(current_coord)
                                        visited_set[current_coord] = active_color 
                                        if is_start_cell:
                                            print("--- Loop manually closed ---")
                                            drawing = False
                                            active_path_index = None
                                            break
                                    else:
                                        print(f"Blocked draw to occupied cell: {current_coord}")
                                        drawing = False
                                        active_path_index = None
                                    break 
                                else:
                                    break 
                        except (IndexError, KeyError, TypeError) as e:
                            print(f"Error during draw/merge: {e}. Stopping draw.")
                            drawing = False
                            active_path_index = None
                
                elif erasing: 
                    if 0 <= col < GRID_WIDTH_DISPLAY and 0 <= row < GRID_HEIGHT_DISPLAY:
                        coord_to_erase = (col + cam_x, row + cam_y)
                        if coord_to_erase != last_cell_erased and coord_to_erase in visited_set:
                            handle_erase(coord_to_erase)
                            visited_set = rebuild_visited_set()
                            last_cell_erased = coord_to_erase

        # --- 5f. Drawing ---
        screen.fill(WHITE)
        
        legend_entries = draw_legend(all_paths, prioritized_path_index)

        grid_clip_rect = pygame.Rect(
            LEGEND_PANEL_WIDTH, 
            0, 
            GRID_PIXEL_WIDTH, 
            GRID_PIXEL_HEIGHT
        )
        screen.set_clip(grid_clip_rect)

        draw_map_background(map_image, camera_logical_coord)
        
        draw_non_existing_cells(camera_logical_coord)
        draw_special_cells(camera_logical_coord)
        draw_grid()
        draw_path_lines(all_paths, current_active_color)
        draw_coordinate_text()
        
        screen.set_clip(None)
        draw_ui() 

        pygame.display.set_caption(f"Path Tool [Viewport @ {cam_x},{cam_y}]")
        pygame.display.flip()
        clock.tick(60)

# --- 6. Helper & Main Execution ---

def is_adjacent(coord1, coord2):
    x1, y1 = coord1
    x2, y2 = coord2
    return abs(x1 - x2) + abs(y1 - y2) == 1

if __name__ == "__main__":
    args = parse_args()
    center = (args.center[0], args.center[1])
    output_file = args.output
    
    print(f"Starting grid. Viewport centered at {center}.")
    print(f"Default save filename: {output_file}")
    
    print(f"--- Loaded {len(ZAAP_COORDS)} special coordinates ---")
    for coord, map_id in ZAAP_COORDS.items():
        print(f"  {coord}: {map_id}")
    print("-------------------------------------------------")
        
    
    non_existing_set = load_non_existing_maps(NON_EXISTING_CSV_FILE)
    
    main_game(center, output_file, non_existing_set)
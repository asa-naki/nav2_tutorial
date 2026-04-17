#!/usr/bin/env python3
"""
Generate keepout zone and speed limit mask PGM files for the tutorial map.

The original map is 10x10m, resolution 0.05m, origin (-4.966, -4.959).
Map image size: 200x200 pixels (approximately).

Keepout mask: White (255) = free, Black (0) = keepout zone
Speed limit mask: Grayscale value encodes speed limit percentage (0-100)
  - 0 (black) = no limit
  - 100 = max limit (e.g., full speed reduction percentage)
"""

import struct
import os


def create_pgm(filename, width, height, pixels):
    """Create a PGM (P5 binary) file."""
    with open(filename, 'wb') as f:
        header = f'P5\n{width} {height}\n255\n'
        f.write(header.encode('ascii'))
        f.write(bytes(pixels))


def world_to_pixel(wx, wy, origin_x, origin_y, resolution, height):
    """Convert world coordinates to pixel coordinates."""
    px = int((wx - origin_x) / resolution)
    py = height - 1 - int((wy - origin_y) / resolution)
    return px, py


def fill_rect(pixels, width, height, x1, y1, x2, y2, value):
    """Fill a rectangle in the pixel array (pixel coordinates)."""
    for py in range(max(0, y1), min(height, y2 + 1)):
        for px in range(max(0, x1), min(width, x2 + 1)):
            pixels[py * width + px] = value


def main():
    # Map parameters (match my_map.yaml)
    resolution = 0.05
    origin_x = -4.966
    origin_y = -4.959
    width = 200
    height = 200

    script_dir = os.path.dirname(os.path.abspath(__file__))
    maps_dir = os.path.join(script_dir, '..', 'maps')
    os.makedirs(maps_dir, exist_ok=True)

    # === Keepout Mask ===
    # 254 = free (OccupancyGrid free), 0 = occupied (keepout)
    keepout_pixels = [254] * (width * height)

    # Keepout zone 1: Area around the red box at world (2, 2)
    # Create a 1.5m x 1.5m keepout zone centered at (2, 2)
    kx1, ky1 = world_to_pixel(1.25, 1.25, origin_x, origin_y, resolution, height)
    kx2, ky2 = world_to_pixel(2.75, 2.75, origin_x, origin_y, resolution, height)
    fill_rect(keepout_pixels, width, height, min(kx1, kx2), min(ky1, ky2), max(kx1, kx2), max(ky1, ky2), 0)

    # Keepout zone 2: Rectangular zone along Y=-3 to Y=-1, X=-4 to X=-2
    kx1, ky1 = world_to_pixel(-4.0, -3.0, origin_x, origin_y, resolution, height)
    kx2, ky2 = world_to_pixel(-2.0, -1.0, origin_x, origin_y, resolution, height)
    fill_rect(keepout_pixels, width, height, min(kx1, kx2), min(ky1, ky2), max(kx1, kx2), max(ky1, ky2), 0)

    keepout_file = os.path.join(maps_dir, 'keepout_mask.pgm')
    create_pgm(keepout_file, width, height, keepout_pixels)
    print(f'Created: {keepout_file}')

    # === Speed Limit Mask ===
    # For CostmapFilterInfo with type=1 (speed filter):
    # OccupancyGrid values 0-100 represent the speed limit percentage
    # 0 = no speed limit, 100 = maximum speed reduction
    # Free space (no limit) should be 0 (or use the "free" value 254 which map_server interprets)
    #
    # We use raw occupancy values:
    #   0 = no speed limit (free)
    #   50 = 50% speed limit
    #   70 = 70% speed limit
    speed_pixels = [254] * (width * height)  # 254 = free (no speed limit area)

    # Speed limit zone 1: Corridor area X=-1 to X=1, Y=-4 to Y=4 -> 30% speed limit
    sx1, sy1 = world_to_pixel(-1.0, -4.0, origin_x, origin_y, resolution, height)
    sx2, sy2 = world_to_pixel(1.0, 4.0, origin_x, origin_y, resolution, height)
    fill_rect(speed_pixels, width, height, min(sx1, sx2), min(sy1, sy2), max(sx1, sx2), max(sy1, sy2), 30)

    # Speed limit zone 2: Near green cylinder at (-2, -2), 2m x 2m -> 70% speed limit
    sx1, sy1 = world_to_pixel(-3.0, -3.0, origin_x, origin_y, resolution, height)
    sx2, sy2 = world_to_pixel(-1.0, -1.0, origin_x, origin_y, resolution, height)
    fill_rect(speed_pixels, width, height, min(sx1, sx2), min(sy1, sy2), max(sx1, sx2), max(sy1, sy2), 70)

    speed_file = os.path.join(maps_dir, 'speed_limit_mask.pgm')
    create_pgm(speed_file, width, height, speed_pixels)
    print(f'Created: {speed_file}')

    # === Create YAML files for the masks ===
    keepout_yaml = os.path.join(maps_dir, 'keepout_mask.yaml')
    with open(keepout_yaml, 'w') as f:
        f.write(f'image: keepout_mask.pgm\n')
        f.write(f'mode: trinary\n')
        f.write(f'resolution: {resolution}\n')
        f.write(f'origin: [{origin_x}, {origin_y}, 0]\n')
        f.write(f'negate: 0\n')
        f.write(f'occupied_thresh: 0.65\n')
        f.write(f'free_thresh: 0.196\n')
    print(f'Created: {keepout_yaml}')

    speed_yaml = os.path.join(maps_dir, 'speed_limit_mask.yaml')
    with open(speed_yaml, 'w') as f:
        f.write(f'image: speed_limit_mask.pgm\n')
        f.write(f'mode: scale\n')
        f.write(f'resolution: {resolution}\n')
        f.write(f'origin: [{origin_x}, {origin_y}, 0]\n')
        f.write(f'negate: 0\n')
        f.write(f'occupied_thresh: 0.65\n')
        f.write(f'free_thresh: 0.196\n')
    print(f'Created: {speed_yaml}')


if __name__ == '__main__':
    main()

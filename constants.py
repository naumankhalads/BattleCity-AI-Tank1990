"""
Battle City (Tank 1990) - Game Constants
AL2002 Artificial Intelligence Lab | Spring 2026
"""

import pygame

# ─── Window & Grid ───────────────────────────────────────────────
GRID_SIZE = 26
TILE_SIZE = 24          # pixels per tile
SIDEBAR_WIDTH = 200     # info panel on right
WINDOW_WIDTH = GRID_SIZE * TILE_SIZE + SIDEBAR_WIDTH
WINDOW_HEIGHT = GRID_SIZE * TILE_SIZE
FPS = 60

# ─── Boss Arena ──────────────────────────────────────────────────
BOSS_GRID_SIZE = 12
BOSS_TILE_SIZE = TILE_SIZE * 2   # bigger tiles for arena feel

# ─── Terrain Values ──────────────────────────────────────────────
EMPTY = 0
BRICK = 1
STEEL = 2
WATER = 3
FOREST = 4
EAGLE = 5

# ─── A* Movement Costs ──────────────────────────────────────────
COST = {
    EMPTY:  1,
    BRICK:  3,          # shoot + wait penalty
    STEEL:  float('inf'),
    WATER:  float('inf'),
    FOREST: 1,
    EAGLE:  1,           # goal tile
}

# ─── Directions ──────────────────────────────────────────────────
UP    = (0, -1)
DOWN  = (0,  1)
LEFT  = (-1, 0)
RIGHT = (1,  0)
DIRECTIONS = [UP, DOWN, LEFT, RIGHT]

# ─── Colors ──────────────────────────────────────────────────────
BLACK       = (10,  10,  10)
WHITE       = (240, 240, 240)
GRAY        = (100, 100, 100)
DARK_GRAY   = (40,  40,  40)
RED         = (220, 50,  50)
GREEN       = (50,  200, 80)
BLUE        = (50,  120, 220)
YELLOW      = (255, 220, 50)
ORANGE      = (255, 160, 40)
CYAN        = (0,   200, 200)
PURPLE      = (160, 80,  220)

# Terrain colors
COLOR_EMPTY  = (30,  30,  30)
COLOR_BRICK  = (160, 80,  40)
COLOR_BRICK_LIGHT = (190, 110, 60)
COLOR_STEEL  = (170, 170, 180)
COLOR_STEEL_DARK = (120, 120, 130)
COLOR_WATER  = (30,  80,  180)
COLOR_WATER_LIGHT = (60, 110, 210)
COLOR_FOREST = (20,  120, 40)
COLOR_FOREST_DARK = (10, 80, 25)
COLOR_EAGLE  = (255, 215, 0)

# Tank colors
COLOR_PLAYER      = (255, 220, 50)
COLOR_BASIC_TANK  = (180, 180, 180)
COLOR_FAST_TANK   = (80,  200, 255)
COLOR_ARMOR_TANK  = (50,  180, 80)
COLOR_ARMOR_HIT1  = (100, 200, 100)
COLOR_ARMOR_HIT2  = (200, 200, 50)
COLOR_ARMOR_HIT3  = (220, 100, 50)
COLOR_BOSS_TANK   = (200, 30,  30)
COLOR_POWER_TANK  = (200, 100, 220)

# Bullet color
COLOR_BULLET = (255, 255, 200)

# ─── Tank Stats ──────────────────────────────────────────────────
# (hp, speed_ticks, fire_rate_ticks)
# speed_ticks: how many game ticks between moves (lower = faster)
# fire_rate_ticks: how many game ticks between shots

PLAYER_STATS    = {"hp": 1, "speed": 16, "fire_rate": 20, "bullet_speed": 4}
BASIC_STATS     = {"hp": 1, "speed": 32, "fire_rate": 180, "bullet_speed": 6}  # 3s @ 60fps
FAST_STATS      = {"hp": 1, "speed": 16, "fire_rate": 90,  "bullet_speed": 4}  # 1.5s
ARMOR_STATS     = {"hp": 4, "speed": 24, "fire_rate": 120, "bullet_speed": 6}  # 2s
POWER_STATS     = {"hp": 2, "speed": 24, "fire_rate": 90,  "bullet_speed": 4}  # 1.5s
BOSS_STATS      = {"hp": 10, "speed": 24, "fire_rate": 60,  "bullet_speed": 4}

# ─── Spawning ────────────────────────────────────────────────────
SPAWN_POINTS = [(0, 0), (12, 0), (24, 0)]      # top-left, top-center, top-right
PLAYER_SPAWN = (4, 24)
EAGLE_POS    = (12, 24)
MAX_ACTIVE_ENEMIES = 3
SPAWN_DELAY_TICKS = 120   # 2 seconds at 60fps
FAIRNESS_DISTANCE = 10    # Manhattan dist for spawn fairness

# ─── Level Configs ───────────────────────────────────────────────
LEVEL_CONFIGS = {
    1: {
        "name": "Brick Maze",
        "enemies": ["basic"] * 7 + ["fast"] * 5,
        "brick_density": 0.30,
        "steel_density": 0.03,
        "forest_density": 0.08,
        "water_density": 0.03,
        "eagle_protection_layers": 2,
    },
    2: {
        "name": "Steel Fortress",
        "enemies": ["fast"] * 4 + ["armor"] * 3 + ["power"] * 2,
        "brick_density": 0.15,
        "steel_density": 0.12,
        "forest_density": 0.05,
        "water_density": 0.04,
        "eagle_protection_layers": 1,
    },
}

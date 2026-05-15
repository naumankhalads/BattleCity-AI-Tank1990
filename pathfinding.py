"""
Battle City - Module B: Search Algorithms
BFS, Greedy Best-First, A* implementations for enemy tank pathfinding.

Each algorithm is tied to a specific tank type:
  BFS           → Basic Tank  (Simple Reflex Agent)
  Greedy BFS    → Fast Tank   (Goal-Based Agent)
  A* Search     → Armor Tank  (Model-Based Reflex Agent)
"""

import heapq
from collections import deque
from constants import (
    EMPTY, BRICK, STEEL, WATER, FOREST, EAGLE,
    COST, DIRECTIONS, GRID_SIZE, BOSS_GRID_SIZE,
)


def manhattan_distance(a, b):
    """Admissible heuristic: Manhattan distance."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def get_neighbors(pos, grid, grid_size=GRID_SIZE):
    """Get passable neighbor tiles (empty, forest, brick, eagle)."""
    x, y = pos
    neighbors = []
    for dx, dy in DIRECTIONS:
        nx, ny = x + dx, y + dy
        if 0 <= nx < grid_size and 0 <= ny < grid_size:
            tile = grid[ny][nx]
            if tile not in (STEEL, WATER):  # can potentially move/shoot through
                neighbors.append((nx, ny))
    return neighbors


def get_passable_neighbors(pos, grid, grid_size=GRID_SIZE, include_brick=False):
    """Get neighbors that a tank can actually move into."""
    x, y = pos
    neighbors = []
    for dx, dy in DIRECTIONS:
        nx, ny = x + dx, y + dy
        if 0 <= nx < grid_size and 0 <= ny < grid_size:
            tile = grid[ny][nx]
            passable = {EMPTY, FOREST, EAGLE}
            if include_brick:
                passable.add(BRICK)
            if tile in passable:
                neighbors.append((nx, ny))
    return neighbors


# ─────────────────────────────────────────────────────────────────
# BFS — Breadth-First Search (Basic Tank)
# ─────────────────────────────────────────────────────────────────

def bfs_path(start, goal, grid, grid_size=GRID_SIZE, occupied=None):
    """
    Standard queue-based BFS.
    Finds shortest-hop path (ignores terrain cost).
    All passable tiles have equal cost = 1.
    
    Args:
        start: (x, y) start position
        goal: (x, y) goal position
        grid: 2D grid[y][x]
        occupied: set of (x,y) positions occupied by other tanks
    
    Returns:
        List of (x,y) positions from start to goal (inclusive),
        or empty list if no path found.
    """
    if start == goal:
        return [start]
    
    if occupied is None:
        occupied = set()
    
    visited = {start}
    queue = deque([(start, [start])])
    
    while queue:
        (x, y), path = queue.popleft()
        
        for dx, dy in DIRECTIONS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < grid_size and 0 <= ny < grid_size and (nx, ny) not in visited:
                tile = grid[ny][nx]
                if tile in (EMPTY, FOREST, EAGLE) and (nx, ny) not in occupied:
                    visited.add((nx, ny))
                    new_path = path + [(nx, ny)]
                    if (nx, ny) == goal:
                        return new_path
                    queue.append(((nx, ny), new_path))
    
    return []  # No path found


# ─────────────────────────────────────────────────────────────────
# Greedy Best-First Search (Fast Tank)
# ─────────────────────────────────────────────────────────────────

def greedy_best_first_next_step(pos, goal, grid, grid_size=GRID_SIZE, occupied=None):
    """
    Greedy Best-First: pick the neighbor with lowest h(n) = Manhattan distance.
    Single-step decision — no full path computation.
    Can get stuck in local minima (intentional).
    
    Returns:
        (nx, ny) — the best neighbor to move to, or None if stuck.
    """
    if occupied is None:
        occupied = set()
    
    x, y = pos
    best_neighbor = None
    best_h = float('inf')
    
    for dx, dy in DIRECTIONS:
        nx, ny = x + dx, y + dy
        if 0 <= nx < grid_size and 0 <= ny < grid_size:
            tile = grid[ny][nx]
            if (nx, ny) in occupied:
                continue
            if tile in (EMPTY, FOREST, EAGLE):
                h = manhattan_distance((nx, ny), goal)
                if h < best_h:
                    best_h = h
                    best_neighbor = (nx, ny)
            elif tile == BRICK:
                # Fast tank shoots through brick — return brick tile
                # to signal "shoot this direction"
                h = manhattan_distance((nx, ny), goal)
                if h < best_h:
                    best_h = h
                    best_neighbor = (nx, ny)
    
    return best_neighbor


def greedy_best_first_full(start, goal, grid, grid_size=GRID_SIZE, occupied=None):
    """
    Full Greedy Best-First Search using priority queue.
    Used when Fast Tank needs a full path (fallback).
    f(n) = h(n) only — no cost component.
    """
    if start == goal:
        return [start]
    
    if occupied is None:
        occupied = set()
    
    open_set = []
    heapq.heappush(open_set, (manhattan_distance(start, goal), start, [start]))
    visited = {start}
    
    while open_set:
        _, current, path = heapq.heappop(open_set)
        
        for dx, dy in DIRECTIONS:
            nx, ny = current[0] + dx, current[1] + dy
            if 0 <= nx < grid_size and 0 <= ny < grid_size and (nx, ny) not in visited:
                tile = grid[ny][nx]
                if tile in (EMPTY, FOREST, EAGLE) and (nx, ny) not in occupied:
                    visited.add((nx, ny))
                    new_path = path + [(nx, ny)]
                    if (nx, ny) == goal:
                        return new_path
                    h = manhattan_distance((nx, ny), goal)
                    heapq.heappush(open_set, (h, (nx, ny), new_path))
    
    return []


# ─────────────────────────────────────────────────────────────────
# A* Search (Armor Tank)
# ─────────────────────────────────────────────────────────────────

def astar_path(start, goal, grid, grid_size=GRID_SIZE, occupied=None):
    """
    A* Search with cost-aware pathfinding.
    g(n): actual cost  |  h(n): Manhattan distance  |  f(n) = g(n) + h(n)
    
    Costs:
        Empty/Forest = 1, Brick = 3 (shoot+wait), Steel/Water = ∞
    
    Key insight: A* may choose to path through brick walls (cost 3)
    instead of long detours (cost 6+).
    
    Returns:
        List of (x,y) from start to goal, or empty list.
    """
    if start == goal:
        return [start]
    
    if occupied is None:
        occupied = set()
    
    open_set = []
    counter = 0  # tie-breaker for heapq
    heapq.heappush(open_set, (0 + manhattan_distance(start, goal), counter, start, [start], 0))
    g_scores = {start: 0}
    
    while open_set:
        f, _, current, path, g = heapq.heappop(open_set)
        
        if current == goal:
            return path
        
        if g > g_scores.get(current, float('inf')):
            continue
        
        for dx, dy in DIRECTIONS:
            nx, ny = current[0] + dx, current[1] + dy
            if 0 <= nx < grid_size and 0 <= ny < grid_size:
                tile = grid[ny][nx]
                
                if tile in (STEEL, WATER):
                    continue  # impassable
                if (nx, ny) in occupied and tile != EAGLE:
                    continue
                
                move_cost = COST.get(tile, 1)
                new_g = g + move_cost
                
                if new_g < g_scores.get((nx, ny), float('inf')):
                    g_scores[(nx, ny)] = new_g
                    h = manhattan_distance((nx, ny), goal)
                    f = new_g + h
                    counter += 1
                    new_path = path + [(nx, ny)]
                    heapq.heappush(open_set, (f, counter, (nx, ny), new_path, new_g))
    
    return []


def find_nearest_steel_cover(pos, grid, grid_size=GRID_SIZE):
    """
    BFS to find the nearest empty tile adjacent to a steel wall.
    Used by Armor Tank retreat behavior.
    """
    visited = {pos}
    queue = deque([(pos, [pos])])
    
    while queue:
        (x, y), path = queue.popleft()
        
        # Check if any neighbor is steel
        for dx, dy in DIRECTIONS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < grid_size and 0 <= ny < grid_size:
                if grid[ny][nx] == STEEL and grid[y][x] in (EMPTY, FOREST):
                    return path  # current tile is adjacent to steel
        
        for dx, dy in DIRECTIONS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < grid_size and 0 <= ny < grid_size and (nx, ny) not in visited:
                tile = grid[ny][nx]
                if tile in (EMPTY, FOREST):
                    visited.add((nx, ny))
                    queue.append(((nx, ny), path + [(nx, ny)]))
    
    return []  # No steel cover found

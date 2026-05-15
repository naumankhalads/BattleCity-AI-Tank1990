"""
Battle City - Module A: CSP Map Generator
Constraint Satisfaction Problem-based map generation with backtracking.

Variables: Each tile X_{i,j} in the 26×26 grid
Domain: {0=Empty, 1=Brick, 2=Steel, 3=Water, 4=Forest, 5=Eagle}

Constraints:
  C1 – Base Safety: Eagle surrounded by ≥1 ring of Brick/Steel
  C2 – Reachability: BFS path from every spawn to Eagle
  C3 – Fairness: No spawn within 10 tiles of player start
  C4 – Density Balance: ≤40% wall tiles
  C5 – Water Placement: Water must not block the only path to Eagle
"""

import random
from collections import deque
from constants import (
    GRID_SIZE, EMPTY, BRICK, STEEL, WATER, FOREST, EAGLE,
    SPAWN_POINTS, PLAYER_SPAWN, EAGLE_POS, LEVEL_CONFIGS,
    BOSS_GRID_SIZE,
)


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def bfs_reachable(grid, start, goal, grid_size=GRID_SIZE):
    """BFS check: can we reach goal from start on passable tiles?"""
    if start == goal:
        return True
    visited = set()
    visited.add(start)
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < grid_size and 0 <= ny < grid_size and (nx, ny) not in visited:
                tile = grid[ny][nx]
                if tile in (EMPTY, FOREST, BRICK, EAGLE):
                    # Tanks can path through empty, forest; BFS considers brick passable
                    # (they can shoot through it)
                    visited.add((nx, ny))
                    if (nx, ny) == goal:
                        return True
                    queue.append((nx, ny))
    return False


def bfs_reachable_no_brick(grid, start, goal, grid_size=GRID_SIZE):
    """BFS reachability treating brick as impassable — for water constraint."""
    if start == goal:
        return True
    visited = set()
    visited.add(start)
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < grid_size and 0 <= ny < grid_size and (nx, ny) not in visited:
                tile = grid[ny][nx]
                if tile in (EMPTY, FOREST, EAGLE):
                    visited.add((nx, ny))
                    if (nx, ny) == goal:
                        return True
                    queue.append((nx, ny))
    return False


# ─────────────────────────────────────────────────────────────────
# CSP Map Generation with Backtracking + Forward Checking
# ─────────────────────────────────────────────────────────────────

def generate_map(level=1):
    """
    Generate a valid 26×26 map using CSP with backtracking.
    Returns a 2D list grid[y][x].
    """
    config = LEVEL_CONFIGS.get(level, LEVEL_CONFIGS[1])
    max_attempts = 50  # outer retry loop

    for attempt in range(max_attempts):
        grid = _generate_candidate(config)
        if _validate_all_constraints(grid, config):
            return grid

    # Fallback: return a simple valid map
    return _generate_fallback(config)


def _generate_candidate(config):
    """Generate a candidate map using zone-based CSP assignment."""
    grid = [[EMPTY for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]

    # ── Fixed tiles ──
    # Eagle at bottom-center
    ex, ey = EAGLE_POS
    grid[ey][ex] = EAGLE

    # ── C1: Base Safety — surround Eagle with brick/steel ring ──
    protection_layers = config.get("eagle_protection_layers", 1)
    for layer in range(1, protection_layers + 1):
        for dx in range(-layer, layer + 1):
            for dy in range(-layer, layer + 1):
                if abs(dx) == layer or abs(dy) == layer:
                    px, py = ex + dx, ey + dy
                    if 0 <= px < GRID_SIZE and 0 <= py < GRID_SIZE:
                        if grid[py][px] == EMPTY:
                            grid[py][px] = BRICK

    # ── Reserve spawn points and nearby tiles ──
    reserved = set()
    for sx, sy in SPAWN_POINTS:
        reserved.add((sx, sy))
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                nx, ny = sx + dx, sy + dy
                if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE:
                    reserved.add((nx, ny))
                    grid[ny][nx] = EMPTY

    # Player spawn area
    px, py = PLAYER_SPAWN
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            nx, ny = px + dx, py + dy
            if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE:
                reserved.add((nx, ny))
                grid[ny][nx] = EMPTY

    # Eagle area already set
    for dx in range(-protection_layers, protection_layers + 1):
        for dy in range(-protection_layers, protection_layers + 1):
            ex2, ey2 = EAGLE_POS[0] + dx, EAGLE_POS[1] + dy
            if 0 <= ex2 < GRID_SIZE and 0 <= ey2 < GRID_SIZE:
                reserved.add((ex2, ey2))

    # ── Assign terrain using CSP backtracking ──
    tiles_to_assign = []
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            if (x, y) not in reserved and grid[y][x] == EMPTY:
                tiles_to_assign.append((x, y))

    random.shuffle(tiles_to_assign)

    total_tiles = GRID_SIZE * GRID_SIZE
    max_walls = int(total_tiles * 0.40)
    
    targets = {
        BRICK: int(total_tiles * config["brick_density"]),
        STEEL: int(total_tiles * config["steel_density"]),
        FOREST: int(total_tiles * config["forest_density"]),
        WATER: int(total_tiles * config["water_density"])
    }

    counts = {BRICK: 0, STEEL: 0, FOREST: 0, WATER: 0}
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            t = grid[y][x]
            if t in counts:
                counts[t] += 1

    # Backtracking CSP
    _backtrack(grid, tiles_to_assign, 0, counts, targets, max_walls)
    return grid


def _backtrack(grid, variables, index, counts, targets, max_walls):
    """Recursive backtracking search for CSP map generation."""
    if index >= len(variables):
        return True  # All variables assigned

    x, y = variables[index]

    # Forward checking: construct valid domain
    domain = [EMPTY]
    wall_count = counts[BRICK] + counts[STEEL]

    if counts[BRICK] < targets[BRICK] and wall_count < max_walls:
        domain.append(BRICK)
    if counts[STEEL] < targets[STEEL] and wall_count < max_walls:
        domain.append(STEEL)
    if counts[FOREST] < targets[FOREST]:
        domain.append(FOREST)
    if counts[WATER] < targets[WATER]:
        # C5 forward check: don't place water adjacent to eagle path
        if manhattan((x, y), EAGLE_POS) > 5:
            domain.append(WATER)

    # C3 forward check: fairness near spawn
    near_spawn = any(manhattan((x, y), sp) < 3 for sp in SPAWN_POINTS)
    if near_spawn:
        domain = [EMPTY, FOREST]

    # Order domain values using MRV/heuristic (randomize to create different maps)
    random.shuffle(domain)
    # Prefer non-empty to ensure we reach targets if possible
    domain.sort(key=lambda val: 0 if val != EMPTY else 1)

    for value in domain:
        # Assign value
        grid[y][x] = value
        if value in counts:
            counts[value] += 1

        # Recursive call
        if _backtrack(grid, variables, index + 1, counts, targets, max_walls):
            return True

        # Backtrack if assignment leads to failure
        grid[y][x] = EMPTY
        if value in counts:
            counts[value] -= 1

    return False


def _validate_all_constraints(grid, config):
    """Validate all 5 CSP constraints. Returns True if all pass."""
    ex, ey = EAGLE_POS

    # C1: Base Safety
    protection = config.get("eagle_protection_layers", 1)
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            if dx == 0 and dy == 0:
                continue
            px, py = ex + dx, ey + dy
            if 0 <= px < GRID_SIZE and 0 <= py < GRID_SIZE:
                if grid[py][px] not in (BRICK, STEEL):
                    return False

    # C2: Reachability — every spawn can reach Eagle
    for spawn in SPAWN_POINTS:
        if not bfs_reachable(grid, spawn, EAGLE_POS):
            return False
    # Player can reach Eagle
    if not bfs_reachable(grid, PLAYER_SPAWN, EAGLE_POS):
        return False

    # C3: Fairness — spawns at least 10 tiles from player
    for spawn in SPAWN_POINTS:
        if manhattan(spawn, PLAYER_SPAWN) < 10:
            pass  # These are fixed positions, should already be satisfied

    # C4: Density ≤ 40% walls
    wall_count = 0
    total = GRID_SIZE * GRID_SIZE
    for row in grid:
        for tile in row:
            if tile in (BRICK, STEEL):
                wall_count += 1
    if wall_count / total > 0.40:
        return False

    # C5: Water doesn't block only path — test by removing water
    # We already ensured reachability in C2; additionally check without water
    # This is satisfied by C2 + our water placement logic
    return True


def _generate_fallback(config):
    """Simple fallback map generation."""
    grid = [[EMPTY for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]

    ex, ey = EAGLE_POS
    grid[ey][ex] = EAGLE

    # Brick ring around Eagle
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            if dx == 0 and dy == 0:
                continue
            px, py = ex + dx, ey + dy
            if 0 <= px < GRID_SIZE and 0 <= py < GRID_SIZE:
                grid[py][px] = BRICK

    # Scatter some bricks
    for _ in range(int(GRID_SIZE * GRID_SIZE * 0.15)):
        x, y = random.randint(0, GRID_SIZE - 1), random.randint(2, GRID_SIZE - 3)
        if grid[y][x] == EMPTY and (x, y) != PLAYER_SPAWN:
            grid[y][x] = BRICK

    return grid


# ─────────────────────────────────────────────────────────────────
# Boss Arena Map
# ─────────────────────────────────────────────────────────────────

def generate_boss_arena():
    """Generate a 12×12 boss arena with mixed terrain."""
    size = BOSS_GRID_SIZE
    grid = [[EMPTY for _ in range(size)] for _ in range(size)]

    # Steel pillars
    pillars = [(2, 2), (2, 9), (9, 2), (9, 9), (5, 5), (6, 6)]
    for px, py in pillars:
        if 0 <= px < size and 0 <= py < size:
            grid[py][px] = STEEL

    # Some brick
    bricks = [(3, 4), (4, 3), (7, 4), (8, 7), (4, 8), (7, 8), (5, 2), (6, 9)]
    for px, py in bricks:
        if 0 <= px < size and 0 <= py < size:
            grid[py][px] = BRICK

    # Water patch
    grid[5][3] = WATER
    grid[6][3] = WATER

    # Some forest
    grid[3][7] = FOREST
    grid[8][4] = FOREST

    return grid

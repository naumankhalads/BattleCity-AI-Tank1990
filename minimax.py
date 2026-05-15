"""
Battle City - Module C: Adversarial Search
Minimax with Alpha-Beta Pruning for the Boss Tank.

MAX player: Boss Tank (maximises evaluation)
MIN player: Human Player (simulated — minimises Boss's heuristic)
Depth: Phase 1 = 2 | Phase 2 = 3 | Phase 3 = 4
Branching factor: ~5 (Up/Down/Left/Right/Shoot)
Alpha-Beta reduces O(5^d) to ~O(5^(d/2))
"""

from constants import (
    EMPTY, BRICK, STEEL, WATER, FOREST,
    DIRECTIONS, BOSS_GRID_SIZE,
)


# ─── Node Counter for Performance Analysis ──────────────────────
class MinimaxStats:
    """Track node evaluations for report data."""
    def __init__(self):
        self.nodes_with_pruning = 0
        self.nodes_without_pruning = 0
    
    def reset(self):
        self.nodes_with_pruning = 0
        self.nodes_without_pruning = 0


stats = MinimaxStats()

# Actions the boss/player can take
ACTIONS = ['up', 'down', 'left', 'right', 'shoot']


def get_direction(action):
    """Convert action string to direction tuple."""
    mapping = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}
    return mapping.get(action, (0, 0))


def is_valid_pos(x, y, grid, grid_size):
    """Check if position is within bounds and passable."""
    if 0 <= x < grid_size and 0 <= y < grid_size:
        return grid[y][x] in (EMPTY, FOREST)
    return False


def line_of_sight(pos1, pos2, grid, grid_size):
    """Check if pos1 has clear line of sight to pos2 (same row/col, no walls)."""
    x1, y1 = pos1
    x2, y2 = pos2
    
    if x1 == x2:
        # Same column
        step = 1 if y2 > y1 else -1
        for y in range(y1 + step, y2, step):
            if grid[y][x1] in (STEEL, BRICK):
                return False
        return True
    elif y1 == y2:
        # Same row
        step = 1 if x2 > x1 else -1
        for x in range(x1 + step, x2, step):
            if grid[y1][x] in (STEEL, BRICK):
                return False
        return True
    return False


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ─── Evaluation Heuristic ───────────────────────────────────────

def evaluate(boss_pos, player_pos, boss_hp, player_hp, grid, grid_size):
    """
    Boss Tank evaluation heuristic.
    Higher score = better for Boss.
    
    Factor                      Score    Reason
    Player within 3 tiles       +60      Very close — high chance to shoot
    Player in line-of-sight     +50      Can shoot immediately
    Boss adjacent to steel      +30      Has cover
    Player HP missing (per HP)  +20      Player is weakened
    Boss HP missing (per HP)    -40      Boss is losing
    Player in forest tile       -20      Cannot see player
    """
    score = 0
    
    dist = manhattan(boss_pos, player_pos)
    
    # Proximity bonus
    if dist <= 3:
        score += 60
    elif dist <= 6:
        score += 30
    
    # Line of sight bonus
    if line_of_sight(boss_pos, player_pos, grid, grid_size):
        score += 50
    
    # Cover bonus — adjacent to steel
    bx, by = boss_pos
    for dx, dy in DIRECTIONS:
        nx, ny = bx + dx, by + dy
        if 0 <= nx < grid_size and 0 <= ny < grid_size:
            if grid[ny][nx] == STEEL:
                score += 30
                break
    
    # Player damage bonus
    player_max_hp = 3  # player HP in boss fight
    player_missing = player_max_hp - player_hp
    score += player_missing * 20
    
    # Boss HP penalty
    boss_max_hp = 10
    boss_missing = boss_max_hp - boss_hp
    score -= boss_missing * 40
    
    # Forest penalty — can't see player
    px, py = player_pos
    if 0 <= px < grid_size and 0 <= py < grid_size:
        if grid[py][px] == FOREST:
            score -= 20
    
    # Distance penalty (prefer being closer)
    score -= dist * 5
    
    return score


# ─── Simulate Actions ───────────────────────────────────────────

def simulate_move(pos, action, grid, grid_size):
    """Simulate a move action, return new position."""
    if action == 'shoot':
        return pos  # shooting doesn't move
    
    dx, dy = get_direction(action)
    nx, ny = pos[0] + dx, pos[1] + dy
    
    if is_valid_pos(nx, ny, grid, grid_size):
        return (nx, ny)
    return pos  # stay in place if invalid


def simulate_shoot(shooter_pos, shooter_dir, target_pos, grid, grid_size):
    """Check if a shoot action would hit the target. Returns True if hit."""
    if shooter_dir is None:
        return False
    
    dx, dy = shooter_dir
    x, y = shooter_pos
    
    for _ in range(grid_size):
        x += dx
        y += dy
        if not (0 <= x < grid_size and 0 <= y < grid_size):
            return False
        if grid[y][x] in (STEEL, BRICK):
            return False
        if (x, y) == target_pos:
            return True
    return False


def get_facing_direction(current_pos, action):
    """Get the direction the entity faces after an action."""
    if action == 'shoot':
        return None  # keep previous direction
    return get_direction(action)


# ─── Minimax + Alpha-Beta Pruning ────────────────────────────────

def minimax_decision(boss_pos, player_pos, boss_hp, player_hp, grid,
                     grid_size, depth, boss_facing=(0, 1)):
    """
    Run Minimax with Alpha-Beta pruning to find the best action for the Boss.
    
    Returns:
        (best_action, best_score, nodes_evaluated, nodes_without_pruning)
    """
    stats.reset()
    
    best_score = float('-inf')
    best_action = 'up'
    alpha = float('-inf')
    beta = float('inf')
    
    for action in ACTIONS:
        new_boss_pos = simulate_move(boss_pos, action, grid, grid_size)
        new_boss_facing = get_facing_direction(boss_pos, action) or boss_facing
        
        # Check if boss shoot hits player
        new_player_hp = player_hp
        if action == 'shoot' and boss_facing is not None:
            if simulate_shoot(boss_pos, boss_facing, player_pos, grid, grid_size):
                new_player_hp = max(0, player_hp - 1)
        
        stats.nodes_with_pruning += 1
        
        score = _min_value(
            new_boss_pos, player_pos, boss_hp, new_player_hp,
            grid, grid_size, depth - 1, alpha, beta, new_boss_facing, (0, -1)
        )
        
        if score > best_score:
            best_score = score
            best_action = action
        
        alpha = max(alpha, score)
    
    # Also compute without pruning for comparison
    nodes_pruned = stats.nodes_with_pruning
    stats.nodes_without_pruning = _count_nodes_no_pruning(
        boss_pos, player_pos, boss_hp, player_hp,
        grid, grid_size, depth, boss_facing
    )
    
    return best_action, best_score, nodes_pruned, stats.nodes_without_pruning


def _max_value(boss_pos, player_pos, boss_hp, player_hp,
               grid, grid_size, depth, alpha, beta, boss_facing, player_facing):
    """MAX node: Boss's turn — maximize evaluation."""
    if depth == 0 or boss_hp <= 0 or player_hp <= 0:
        return evaluate(boss_pos, player_pos, boss_hp, player_hp, grid, grid_size)
    
    v = float('-inf')
    
    for action in ACTIONS:
        new_boss_pos = simulate_move(boss_pos, action, grid, grid_size)
        new_boss_facing = get_facing_direction(boss_pos, action) or boss_facing
        
        new_player_hp = player_hp
        if action == 'shoot' and boss_facing is not None:
            if simulate_shoot(boss_pos, boss_facing, player_pos, grid, grid_size):
                new_player_hp = max(0, player_hp - 1)
        
        stats.nodes_with_pruning += 1
        
        v = max(v, _min_value(
            new_boss_pos, player_pos, boss_hp, new_player_hp,
            grid, grid_size, depth - 1, alpha, beta, new_boss_facing, player_facing
        ))
        
        if v >= beta:
            return v  # Beta cutoff (pruning!)
        alpha = max(alpha, v)
    
    return v


def _min_value(boss_pos, player_pos, boss_hp, player_hp,
               grid, grid_size, depth, alpha, beta, boss_facing, player_facing):
    """MIN node: Player's simulated turn — minimize Boss's evaluation."""
    if depth == 0 or boss_hp <= 0 or player_hp <= 0:
        return evaluate(boss_pos, player_pos, boss_hp, player_hp, grid, grid_size)
    
    v = float('inf')
    
    for action in ACTIONS:
        new_player_pos = simulate_move(player_pos, action, grid, grid_size)
        new_player_facing = get_facing_direction(player_pos, action) or player_facing
        
        new_boss_hp = boss_hp
        if action == 'shoot' and player_facing is not None:
            if simulate_shoot(player_pos, player_facing, boss_pos, grid, grid_size):
                new_boss_hp = max(0, boss_hp - 1)
        
        stats.nodes_with_pruning += 1
        
        v = min(v, _max_value(
            boss_pos, new_player_pos, new_boss_hp, player_hp,
            grid, grid_size, depth - 1, alpha, beta, boss_facing, new_player_facing
        ))
        
        if v <= alpha:
            return v  # Alpha cutoff (pruning!)
        beta = min(beta, v)
    
    return v


# ─── Count nodes without pruning (for report) ───────────────────

def _count_nodes_no_pruning(boss_pos, player_pos, boss_hp, player_hp,
                             grid, grid_size, depth, boss_facing):
    """Count total nodes if we did NOT prune (full minimax)."""
    counter = [0]
    
    def _max_full(bp, pp, bhp, php, d, bf, pf):
        if d == 0 or bhp <= 0 or php <= 0:
            counter[0] += 1
            return evaluate(bp, pp, bhp, php, grid, grid_size)
        v = float('-inf')
        for action in ACTIONS:
            nbp = simulate_move(bp, action, grid, grid_size)
            nbf = get_facing_direction(bp, action) or bf
            nphp = php
            if action == 'shoot' and bf:
                if simulate_shoot(bp, bf, pp, grid, grid_size):
                    nphp = max(0, php - 1)
            counter[0] += 1
            v = max(v, _min_full(nbp, pp, bhp, nphp, d - 1, nbf, pf))
        return v
    
    def _min_full(bp, pp, bhp, php, d, bf, pf):
        if d == 0 or bhp <= 0 or php <= 0:
            counter[0] += 1
            return evaluate(bp, pp, bhp, php, grid, grid_size)
        v = float('inf')
        for action in ACTIONS:
            npp = simulate_move(pp, action, grid, grid_size)
            npf = get_facing_direction(pp, action) or pf
            nbhp = bhp
            if action == 'shoot' and pf:
                if simulate_shoot(pp, pf, bp, grid, grid_size):
                    nbhp = max(0, bhp - 1)
            counter[0] += 1
            v = min(v, _max_full(bp, npp, nbhp, php, d - 1, bf, npf))
        return v
    
    for action in ACTIONS:
        nbp = simulate_move(boss_pos, action, grid, grid_size)
        nbf = get_facing_direction(boss_pos, action) or boss_facing
        nphp = player_hp
        if action == 'shoot' and boss_facing:
            if simulate_shoot(boss_pos, boss_facing, player_pos, grid, grid_size):
                nphp = max(0, player_hp - 1)
        counter[0] += 1
        _min_full(nbp, player_pos, boss_hp, nphp, depth - 1, nbf, (0, -1))
    
    return counter[0]

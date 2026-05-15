"""
Battle City - Tank Types
All tank classes: Player, Basic, Fast, Armor, Power, Boss.
Each enemy tank implements the correct Agent Model and Search Algorithm.
"""

import random
from constants import (
    EMPTY, BRICK, STEEL, WATER, FOREST, EAGLE,
    DIRECTIONS, UP, DOWN, LEFT, RIGHT,
    GRID_SIZE, BOSS_GRID_SIZE,
    PLAYER_STATS, BASIC_STATS, FAST_STATS, ARMOR_STATS, POWER_STATS, BOSS_STATS,
    EAGLE_POS, COLOR_PLAYER, COLOR_BASIC_TANK, COLOR_FAST_TANK,
    COLOR_ARMOR_TANK, COLOR_ARMOR_HIT1, COLOR_ARMOR_HIT2, COLOR_ARMOR_HIT3,
    COLOR_BOSS_TANK, COLOR_POWER_TANK,
)
from pathfinding import (
    bfs_path, greedy_best_first_next_step, astar_path,
    find_nearest_steel_cover, manhattan_distance,
)
from minimax import minimax_decision


class Tank:
    """Base tank class."""
    
    def __init__(self, x, y, stats, color, tank_type="basic"):
        self.x = x
        self.y = y
        self.hp = stats["hp"]
        self.max_hp = stats["hp"]
        self.speed = stats["speed"]
        self.fire_rate = stats["fire_rate"]
        self.bullet_speed = stats["bullet_speed"]
        self.color = color
        self.tank_type = tank_type
        self.direction = DOWN  # facing direction
        self.alive = True
        self.move_timer = 0
        self.fire_timer = 0
        self.flash_timer = 0
        self.spawn_protection = 60  # 1 second invulnerability on spawn
    
    def take_hit(self):
        """Apply one hit of damage. Returns True if destroyed."""
        if self.spawn_protection > 0:
            return False
        self.hp -= 1
        self.flash_timer = 10
        if self.hp <= 0:
            self.alive = False
            return True
        return False
    
    def can_move(self):
        self.move_timer += 1
        if self.move_timer >= self.speed:
            self.move_timer = 0
            return True
        return False
    
    def can_fire(self):
        if self.fire_timer >= self.fire_rate:
            self.fire_timer = 0
            return True
        return False
    
    def try_move(self, dx, dy, grid, tanks, grid_size=GRID_SIZE):
        """Attempt to move in direction. Returns True if moved."""
        nx, ny = self.x + dx, self.y + dy
        if 0 <= nx < grid_size and 0 <= ny < grid_size:
            tile = grid[ny][nx]
            if tile in (EMPTY, FOREST, EAGLE):
                # Check collision with other tanks
                for tank in tanks:
                    if tank is not self and tank.alive and tank.x == nx and tank.y == ny:
                        return False
                self.x = nx
                self.y = ny
                return True
        return False
    
    def update_timers(self):
        self.fire_timer += 1
        if self.spawn_protection > 0:
            self.spawn_protection -= 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
    
    def get_shoot_pos(self):
        """Get bullet spawn position (one tile in front)."""
        return (self.x + self.direction[0], self.y + self.direction[1])
    
    def has_line_of_sight(self, target_x, target_y, grid, grid_size=GRID_SIZE):
        """Check if this tank can see the target (same row/col, no walls)."""
        if self.x == target_x:
            step = 1 if target_y > self.y else -1
            for y in range(self.y + step, target_y, step):
                if grid[y][self.x] in (STEEL, BRICK):
                    return False
            return True
        elif self.y == target_y:
            step = 1 if target_x > self.x else -1
            for x in range(self.x + step, target_x, step):
                if grid[self.y][x] in (STEEL, BRICK):
                    return False
            return True
        return False


class PlayerTank(Tank):
    """Player-controlled tank."""
    
    def __init__(self, x, y):
        super().__init__(x, y, PLAYER_STATS, COLOR_PLAYER, "player")
        self.lives = 10
        self.score = 0
    
    def respawn(self, x, y):
        """Respawn after death."""
        self.lives -= 1
        if self.lives > 0:
            self.x = x
            self.y = y
            self.hp = self.max_hp
            self.alive = True
            self.spawn_protection = 120
            self.direction = UP


# ═══════════════════════════════════════════════════════════════
# BASIC TANK — Simple Reflex Agent + BFS
# ═══════════════════════════════════════════════════════════════

class BasicTank(Tank):
    """
    Simple Reflex Agent — no memory, no planning, pure reaction.
    Uses BFS for shortest-hop pathfinding to Eagle.
    
    Rule Set:
      IF player in same row/col AND no wall between → SHOOT
      IF BFS path to Eagle exists → follow next step
      ELSE → random direction
      IF next tile is Brick → shoot to destroy, then resume
    """
    
    def __init__(self, x, y):
        super().__init__(x, y, BASIC_STATS, COLOR_BASIC_TANK, "basic")
        self.path = []
        self.path_timer = 0
        self.bfs_interval = 300  # re-run BFS every 5 seconds
    
    def update(self, grid, player, all_tanks, bullet_manager, grid_size=GRID_SIZE):
        """Simple reflex agent decision loop."""
        self.update_timers()
        if not self.alive:
            return
        
        goal = EAGLE_POS
        
        # ── Primary Rule: shoot if player in line of sight ──
        if player and player.alive:
            if self._check_shoot_player(player, grid, bullet_manager, grid_size):
                return
        
        # ── Movement: follow BFS path ──
        if not self.can_move():
            return
        
        # Re-compute BFS periodically or if path is empty
        self.path_timer += self.speed
        if not self.path or self.path_timer >= self.bfs_interval:
            self.path_timer = 0
            occupied = {(t.x, t.y) for t in all_tanks if t is not self and t.alive}
            self.path = bfs_path((self.x, self.y), goal, grid, grid_size, occupied)
            if self.path and len(self.path) > 1:
                self.path = self.path[1:]  # skip current position
        
        if self.path:
            next_tile = self.path[0]
            dx = next_tile[0] - self.x
            dy = next_tile[1] - self.y
            self.direction = (dx, dy)
            
            # Wall Rule: shoot brick walls in the way
            nx, ny = self.x + dx, self.y + dy
            if 0 <= nx < grid_size and 0 <= ny < grid_size and grid[ny][nx] == BRICK:
                if self.can_fire():
                    bullet_manager.add_bullet(self.x, self.y, self.direction,
                                              self.bullet_speed, 'enemy')
                return
            
            if self.try_move(dx, dy, grid, all_tanks, grid_size):
                self.path.pop(0)
        else:
            # Random direction fallback
            d = random.choice(DIRECTIONS)
            self.direction = d
            self.try_move(d[0], d[1], grid, all_tanks, grid_size)
    
    def _check_shoot_player(self, player, grid, bullet_manager, grid_size):
        """IF player in same row/col AND no wall → shoot."""
        if self.has_line_of_sight(player.x, player.y, grid, grid_size):
            # Face toward player
            if player.x == self.x:
                self.direction = DOWN if player.y > self.y else UP
            else:
                self.direction = RIGHT if player.x > self.x else LEFT
            
            if self.can_fire():
                bullet_manager.add_bullet(self.x, self.y, self.direction,
                                          self.bullet_speed, 'enemy')
            return True
        return False


# ═══════════════════════════════════════════════════════════════
# FAST TANK — Goal-Based Agent + Greedy Best-First
# ═══════════════════════════════════════════════════════════════

class FastTank(Tank):
    """
    Goal-Based Agent — single goal: reach and destroy the Eagle.
    Uses Greedy Best-First Search (heuristic only, no cost).
    
    Rule Set:
      Goal: Destroy Eagle. Ignores player completely.
      Movement: Pick neighbor with lowest Manhattan distance to Eagle.
      Wall: IF next tile is Brick → shoot it. Do NOT detour.
    
    Can get stuck in local minima (intentional — demonstrates greedy weakness).
    """
    
    def __init__(self, x, y):
        super().__init__(x, y, FAST_STATS, COLOR_FAST_TANK, "fast")
        self.stuck_counter = 0
        self.last_pos = (x, y)
    
    def update(self, grid, player, all_tanks, bullet_manager, grid_size=GRID_SIZE):
        """Goal-based agent: always move toward Eagle."""
        self.update_timers()
        if not self.alive:
            return
        
        if not self.can_move():
            return
        
        goal = EAGLE_POS
        occupied = {(t.x, t.y) for t in all_tanks if t is not self and t.alive}
        if player and player.alive:
            occupied.add((player.x, player.y))
        
        # Greedy: pick best neighbor
        next_pos = greedy_best_first_next_step(
            (self.x, self.y), goal, grid, grid_size, occupied
        )
        
        if next_pos is None:
            # Stuck — random move
            d = random.choice(DIRECTIONS)
            self.direction = d
            self.try_move(d[0], d[1], grid, all_tanks, grid_size)
            return
        
        dx = next_pos[0] - self.x
        dy = next_pos[1] - self.y
        self.direction = (dx, dy)
        
        # Check if target is brick — shoot it
        if grid[next_pos[1]][next_pos[0]] == BRICK:
            if self.can_fire():
                bullet_manager.add_bullet(self.x, self.y, self.direction,
                                          self.bullet_speed, 'enemy')
            return
        
        moved = self.try_move(dx, dy, grid, all_tanks, grid_size)
        
        # Detect stuck state
        if (self.x, self.y) == self.last_pos:
            self.stuck_counter += 1
            if self.stuck_counter > 10:
                # Force random direction to escape
                d = random.choice(DIRECTIONS)
                self.direction = d
                self.try_move(d[0], d[1], grid, all_tanks, grid_size)
                self.stuck_counter = 0
        else:
            self.stuck_counter = 0
        self.last_pos = (self.x, self.y)
        
        # Shoot periodically while moving
        if self.can_fire():
            bullet_manager.add_bullet(self.x, self.y, self.direction,
                                      self.bullet_speed, 'enemy')


# ═══════════════════════════════════════════════════════════════
# ARMOR TANK — Model-Based Reflex Agent + A*
# ═══════════════════════════════════════════════════════════════

class ArmorTank(Tank):
    """
    Model-Based Reflex Agent — maintains internal state (hit counter).
    Uses A* for cost-optimal pathfinding.
    
    State Variable: hitCount (0-3). Behavior changes based on state.
    
    Rule 1 (0-2 hits): Navigate toward Eagle via A*. Shoot player if in LOS.
    Rule 2 (3rd hit): RETREAT — abandon path, find nearest steel cover.
    Rule 3 (after retreat): Wait 2s behind cover, then resume A* to Eagle.
    
    A* costs: Empty=1, Forest=1, Brick=3 (shoot+wait), Steel=∞, Water=∞
    """
    
    def __init__(self, x, y):
        super().__init__(x, y, ARMOR_STATS, COLOR_ARMOR_TANK, "armor")
        self.hit_count = 0
        self.path = []
        self.state = 'attack'  # 'attack', 'retreat', 'cover_wait'
        self.cover_wait_timer = 0
        self.retreat_path = []
    
    def take_hit(self):
        """Override to track hit count for model-based behavior."""
        if self.spawn_protection > 0:
            return False
        self.hp -= 1
        self.hit_count += 1
        self.flash_timer = 15
        
        # Update color based on damage
        if self.hit_count == 1:
            self.color = COLOR_ARMOR_HIT1
        elif self.hit_count == 2:
            self.color = COLOR_ARMOR_HIT2
        elif self.hit_count >= 3:
            self.color = COLOR_ARMOR_HIT3
            # Trigger retreat on 3rd hit
            if self.state == 'attack':
                self.state = 'retreat'
                self.path = []  # Abandon current path
        
        if self.hp <= 0:
            self.alive = False
            return True
        return False
    
    def update(self, grid, player, all_tanks, bullet_manager, grid_size=GRID_SIZE):
        """Model-based reflex agent with state-dependent behavior."""
        self.update_timers()
        if not self.alive:
            return
        
        if not self.can_move():
            return
        
        if self.state == 'retreat':
            self._do_retreat(grid, all_tanks, bullet_manager, grid_size)
        elif self.state == 'cover_wait':
            self._do_cover_wait(grid, all_tanks, bullet_manager, grid_size)
        else:
            self._do_attack(grid, player, all_tanks, bullet_manager, grid_size)
    
    def _do_attack(self, grid, player, all_tanks, bullet_manager, grid_size):
        """Rule 1: Navigate to Eagle via A*. Shoot player if in LOS."""
        goal = EAGLE_POS
        
        # Shoot player if in line of sight
        if player and player.alive:
            if self.has_line_of_sight(player.x, player.y, grid, grid_size):
                if player.x == self.x:
                    self.direction = DOWN if player.y > self.y else UP
                else:
                    self.direction = RIGHT if player.x > self.x else LEFT
                if self.can_fire():
                    bullet_manager.add_bullet(self.x, self.y, self.direction,
                                              self.bullet_speed, 'enemy')
                return
        
        # Compute A* path
        if not self.path:
            occupied = {(t.x, t.y) for t in all_tanks if t is not self and t.alive}
            self.path = astar_path((self.x, self.y), goal, grid, grid_size, occupied)
            if self.path and len(self.path) > 1:
                self.path = self.path[1:]
        
        if self.path:
            next_tile = self.path[0]
            dx = next_tile[0] - self.x
            dy = next_tile[1] - self.y
            self.direction = (dx, dy)
            
            # Shoot through brick walls (A* considers brick cost = 3)
            nx, ny = self.x + dx, self.y + dy
            if 0 <= nx < grid_size and 0 <= ny < grid_size and grid[ny][nx] == BRICK:
                if self.can_fire():
                    bullet_manager.add_bullet(self.x, self.y, self.direction,
                                              self.bullet_speed, 'enemy')
                return
            
            if self.try_move(dx, dy, grid, all_tanks, grid_size):
                self.path.pop(0)
        else:
            d = random.choice(DIRECTIONS)
            self.direction = d
            self.try_move(d[0], d[1], grid, all_tanks, grid_size)
    
    def _do_retreat(self, grid, all_tanks, bullet_manager, grid_size):
        """Rule 2: Retreat to nearest steel wall cover."""
        if not self.retreat_path:
            self.retreat_path = find_nearest_steel_cover(
                (self.x, self.y), grid, grid_size
            )
            if self.retreat_path and len(self.retreat_path) > 1:
                self.retreat_path = self.retreat_path[1:]
        
        if self.retreat_path:
            next_tile = self.retreat_path[0]
            dx = next_tile[0] - self.x
            dy = next_tile[1] - self.y
            self.direction = (dx, dy)
            
            if self.try_move(dx, dy, grid, all_tanks, grid_size):
                self.retreat_path.pop(0)
                if not self.retreat_path:
                    # Reached cover
                    self.state = 'cover_wait'
                    self.cover_wait_timer = 120  # 2 seconds
        else:
            # No steel cover found, go back to attack
            self.state = 'attack'
    
    def _do_cover_wait(self, grid, all_tanks, bullet_manager, grid_size):
        """Rule 3: Wait behind cover, then resume attack."""
        self.cover_wait_timer -= self.speed
        if self.cover_wait_timer <= 0:
            self.state = 'attack'
            self.path = []  # Force A* recalculation


# ═══════════════════════════════════════════════════════════════
# POWER TANK (bonus type for Level 2)
# ═══════════════════════════════════════════════════════════════

class PowerTank(Tank):
    """
    Stronger tank variant for Level 2.
    Uses A* pathfinding with aggressive behavior.
    """
    
    def __init__(self, x, y):
        super().__init__(x, y, POWER_STATS, COLOR_POWER_TANK, "power")
        self.path = []
    
    def update(self, grid, player, all_tanks, bullet_manager, grid_size=GRID_SIZE):
        self.update_timers()
        if not self.alive:
            return
        
        if not self.can_move():
            return
        
        # Shoot at player if in LOS
        if player and player.alive:
            if self.has_line_of_sight(player.x, player.y, grid, grid_size):
                if player.x == self.x:
                    self.direction = DOWN if player.y > self.y else UP
                else:
                    self.direction = RIGHT if player.x > self.x else LEFT
                if self.can_fire():
                    bullet_manager.add_bullet(self.x, self.y, self.direction,
                                              self.bullet_speed, 'enemy')
                return
        
        # A* to Eagle
        if not self.path:
            occupied = {(t.x, t.y) for t in all_tanks if t is not self and t.alive}
            self.path = astar_path((self.x, self.y), EAGLE_POS, grid, grid_size, occupied)
            if self.path and len(self.path) > 1:
                self.path = self.path[1:]
        
        if self.path:
            next_tile = self.path[0]
            dx = next_tile[0] - self.x
            dy = next_tile[1] - self.y
            self.direction = (dx, dy)
            
            nx, ny = self.x + dx, self.y + dy
            if 0 <= nx < grid_size and 0 <= ny < grid_size and grid[ny][nx] == BRICK:
                if self.can_fire():
                    bullet_manager.add_bullet(self.x, self.y, self.direction,
                                              self.bullet_speed, 'enemy')
                return
            
            if self.try_move(dx, dy, grid, all_tanks, grid_size):
                self.path.pop(0)
        else:
            d = random.choice(DIRECTIONS)
            self.direction = d
            self.try_move(d[0], d[1], grid, all_tanks, grid_size)
        
        if self.can_fire():
            bullet_manager.add_bullet(self.x, self.y, self.direction,
                                      self.bullet_speed, 'enemy')


# ═══════════════════════════════════════════════════════════════
# BOSS TANK — Adversarial Agent + Minimax + Alpha-Beta
# ═══════════════════════════════════════════════════════════════

class BossTank(Tank):
    """
    Adversarial Agent using Minimax with Alpha-Beta Pruning.
    
    Phase System:
      Phase 1 (10-7 HP): Aggressive push. Minimax depth 2.
      Phase 2 (6-3 HP):  Balanced attack + seek cover. Minimax depth 3.
      Phase 3 (2-1 HP):  Desperate rush. Minimax depth 4.
    
    The boss simulates player responses before making decisions.
    """
    
    def __init__(self, x, y):
        super().__init__(x, y, BOSS_STATS, COLOR_BOSS_TANK, "boss")
        self.phase = 1
        self.decision_timer = 0
        self.decision_interval = 15  # decide every 15 ticks
        self.last_action = 'down'
        self.minimax_log = []  # for report: (nodes_pruned, nodes_full, speedup)
    
    def get_depth(self):
        """Depth varies by phase."""
        if self.hp >= 7:
            self.phase = 1
            return 2
        elif self.hp >= 3:
            self.phase = 2
            return 3
        else:
            self.phase = 3
            return 4
    
    def update(self, grid, player, all_tanks, bullet_manager, grid_size=BOSS_GRID_SIZE):
        """Run Minimax to decide action."""
        self.update_timers()
        if not self.alive or player is None or not player.alive:
            return
        
        self.decision_timer += 1
        if self.decision_timer < self.decision_interval:
            # Continue last action
            if self.can_move():
                action = self.last_action
                if action != 'shoot':
                    dx, dy = self._action_to_dir(action)
                    self.direction = (dx, dy)
                    self.try_move(dx, dy, grid, all_tanks, grid_size)
            return
        
        self.decision_timer = 0
        
        depth = self.get_depth()
        
        best_action, score, nodes_pruned, nodes_full = minimax_decision(
            (self.x, self.y), (player.x, player.y),
            self.hp, player.hp, grid, grid_size, depth,
            self.direction
        )
        
        # Log for report
        speedup = nodes_full / max(1, nodes_pruned)
        self.minimax_log.append({
            'phase': self.phase,
            'depth': depth,
            'nodes_with_pruning': nodes_pruned,
            'nodes_without_pruning': nodes_full,
            'speedup': round(speedup, 2),
            'action': best_action,
            'score': score,
        })
        
        self.last_action = best_action
        
        # Execute action
        if best_action == 'shoot':
            if self.can_fire():
                bullet_manager.add_bullet(self.x, self.y, self.direction,
                                          self.bullet_speed, 'boss')
        else:
            dx, dy = self._action_to_dir(best_action)
            self.direction = (dx, dy)
            if self.can_move():
                self.try_move(dx, dy, grid, all_tanks, grid_size)
    
    def _action_to_dir(self, action):
        mapping = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}
        return mapping.get(action, (0, 1))


# ═══════════════════════════════════════════════════════════════
# Factory Function
# ═══════════════════════════════════════════════════════════════

def create_tank(tank_type, x, y):
    """Factory to create tank by type string."""
    constructors = {
        'basic': BasicTank,
        'fast': FastTank,
        'armor': ArmorTank,
        'power': PowerTank,
        'boss': BossTank,
    }
    cls = constructors.get(tank_type, BasicTank)
    return cls(x, y)

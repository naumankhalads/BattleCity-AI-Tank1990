"""
Battle City - Game State Manager
Handles level initialization, game loop updates, collisions, and state transitions.
"""

import random
from constants import (
    GRID_SIZE, BOSS_GRID_SIZE, LEVEL_CONFIGS, SPAWN_POINTS, PLAYER_SPAWN,
    EAGLE_POS, MAX_ACTIVE_ENEMIES, SPAWN_DELAY_TICKS, FAIRNESS_DISTANCE,
    EMPTY, BRICK, STEEL, WATER, FOREST, EAGLE
)
from map_generator import generate_map, generate_boss_arena
from tanks import PlayerTank, create_tank
from bullet import BulletManager
from pathfinding import manhattan_distance


class GameState:
    def __init__(self):
        self.state = 'playing'  # playing, game_over, victory, game_won
        self.current_level = 1
        
        self.grid = []
        self.player = None
        self.enemies = []
        self.enemy_pool = []
        self.bullet_manager = BulletManager()
        
        self.ticks = 0
        self.spawn_timer = 0
        
        # Will store results for report
        self.report_data = {
            'minimax_logs': []
        }
        
    def start_level(self, level_num):
        """Initialize a level."""
        self.current_level = level_num
        self.state = 'playing'
        self.ticks = 0
        self.spawn_timer = SPAWN_DELAY_TICKS
        
        self.enemies = []
        self.bullet_manager.clear()
        
        if self.is_boss_level():
            self.grid = generate_boss_arena()
            self.enemy_pool = ['boss']
        else:
            self.grid = generate_map(self.current_level)
            config = LEVEL_CONFIGS.get(self.current_level, LEVEL_CONFIGS[1])
            self.enemy_pool = list(config['enemies'])
            random.shuffle(self.enemy_pool)  # randomize spawn order
            
        spawn_pos = (5, 10) if self.is_boss_level() else PLAYER_SPAWN
        # Initialize or respawn player
        if self.player is None:
            self.player = PlayerTank(*spawn_pos)
        else:
            self.player.respawn(*spawn_pos)

    def is_boss_level(self):
        return self.current_level == 3
        
    def get_grid_size(self):
        return BOSS_GRID_SIZE if self.is_boss_level() else GRID_SIZE
        
    def update(self):
        """Main game loop update. Runs every tick."""
        if self.state != 'playing':
            return
            
        self.ticks += 1
        grid_size = self.get_grid_size()
        
        # 1. Update Spawning
        self._update_spawning()
        
        # 2. Update Bullets
        bullet_events = self.bullet_manager.update(self.grid, self.enemies, self.player, grid_size)
        
        if bullet_events['eagle_hit']:
            self.state = 'game_over'
            return
            
        if bullet_events['player_hit'] and self.player:
            destroyed = self.player.take_hit()
            if destroyed:
                if self.player.lives > 0:
                    spawn_pos = (5, 10) if self.is_boss_level() else PLAYER_SPAWN
                    self.player.respawn(*spawn_pos)
                else:
                    self.state = 'game_over'
                    return
                    
        for tank in bullet_events['tanks_hit']:
            destroyed = tank.take_hit()
            if destroyed:
                self.player.score += 100
                if tank.tank_type == 'boss':
                    # Save boss minimax log for report
                    self.report_data['minimax_logs'].extend(tank.minimax_log)
        
        # Clean up dead tanks
        self.enemies = [t for t in self.enemies if t.alive]
        
        # Check win condition
        if not self.enemy_pool and not self.enemies:
            if self.is_boss_level():
                self.state = 'game_won'
            else:
                self.state = 'victory'
            return
            
        # 3. Update Enemy AI
        if self.player and self.player.alive:
            self.player.update_timers()
            
        for enemy in self.enemies:
            enemy.update(self.grid, self.player, self.enemies, self.bullet_manager, grid_size)
            
    def handle_player_input(self, keys):
        """Process keyboard input for player tank."""
        if self.state != 'playing' or not self.player or not self.player.alive:
            return
            
        import pygame
        
        # Handle movement
        moved = False
        if self.player.can_move():
            dx, dy = 0, 0
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                dx, dy = 0, -1
            elif keys[pygame.K_s] or keys[pygame.K_DOWN]:
                dx, dy = 0, 1
            elif keys[pygame.K_a] or keys[pygame.K_LEFT]:
                dx, dy = -1, 0
            elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                dx, dy = 1, 0
                
            if dx != 0 or dy != 0:
                self.player.direction = (dx, dy)
                self.player.try_move(dx, dy, self.grid, self.enemies, self.get_grid_size())
                moved = True
                
        # Handle shooting
        if keys[pygame.K_SPACE]:
            if self.player.can_fire():
                self.bullet_manager.add_bullet(
                    self.player.x, self.player.y, 
                    self.player.direction, 
                    self.player.bullet_speed, 
                    'player'
                )

    def _update_spawning(self):
        """Handle enemy spawning logic."""
        if not self.enemy_pool:
            return
            
        active_count = len([t for t in self.enemies if t.alive])
        if active_count >= MAX_ACTIVE_ENEMIES and not self.is_boss_level():
            return
            
        self.spawn_timer -= 1
        if self.spawn_timer <= 0:
            if self.is_boss_level():
                # Boss spawn
                boss_type = self.enemy_pool.pop(0)
                boss = create_tank(boss_type, 5, 2)
                self.enemies.append(boss)
            else:
                # Regular spawn
                # Find valid spawn point (fairness check)
                valid_spawns = []
                for sx, sy in SPAWN_POINTS:
                    if self.player and manhattan_distance((sx, sy), (self.player.x, self.player.y)) < FAIRNESS_DISTANCE:
                        continue
                        
                    # Check if spawn is blocked by another tank
                    blocked = False
                    for enemy in self.enemies:
                        if enemy.x == sx and enemy.y == sy:
                            blocked = True
                            break
                    
                    if not blocked:
                        valid_spawns.append((sx, sy))
                
                if valid_spawns:
                    sx, sy = random.choice(valid_spawns)
                    enemy_type = self.enemy_pool.pop(0)
                    enemy = create_tank(enemy_type, sx, sy)
                    self.enemies.append(enemy)
                    self.spawn_timer = SPAWN_DELAY_TICKS
                else:
                    # Delay if all spawns blocked
                    self.spawn_timer = 30

"""
Battle City - Bullet System
Handles bullet creation, movement, and collision detection.
"""

from constants import (
    EMPTY, BRICK, STEEL, WATER, FOREST, EAGLE,
    DIRECTIONS, GRID_SIZE, BOSS_GRID_SIZE,
)


class Bullet:
    """A single bullet fired by a tank."""
    
    def __init__(self, x, y, direction, speed=2, owner=None):
        self.x = x
        self.y = y
        self.direction = direction  # (dx, dy)
        self.speed = speed
        self.owner = owner  # 'player' or 'enemy' or 'boss'
        self.active = True
        self.move_counter = 0
    
    def update(self, grid, grid_size=GRID_SIZE):
        """
        Move bullet and check collisions with terrain.
        Returns: 'wall_destroyed' if brick destroyed, 'steel_hit', 'eagle_hit',
                 'out_of_bounds', or None if still flying.
        """
        self.move_counter += 1
        if self.move_counter < self.speed:
            return None
        self.move_counter = 0
        
        dx, dy = self.direction
        self.x += dx
        self.y += dy
        
        # Out of bounds
        if not (0 <= self.x < grid_size and 0 <= self.y < grid_size):
            self.active = False
            return 'out_of_bounds'
        
        tile = grid[self.y][self.x]
        
        if tile == BRICK:
            # Destroy brick wall → becomes empty
            grid[self.y][self.x] = EMPTY
            self.active = False
            return 'wall_destroyed'
        elif tile == STEEL:
            # Bullet destroyed, wall stays
            self.active = False
            return 'steel_hit'
        elif tile == WATER:
            # Bullets pass through water
            return None
        elif tile == EAGLE:
            self.active = False
            return 'eagle_hit'
        
        return None
    
    def get_tile_pos(self):
        return (self.x, self.y)


class BulletManager:
    """Manages all active bullets."""
    
    def __init__(self):
        self.bullets = []
    
    def add_bullet(self, x, y, direction, speed=2, owner='enemy'):
        self.bullets.append(Bullet(x, y, direction, speed, owner))
    
    def update(self, grid, tanks, player, grid_size=GRID_SIZE):
        """
        Update all bullets. Check for tank hits and bullet-bullet collisions.
        
        Returns:
            dict with events: {
                'eagle_hit': bool,
                'walls_destroyed': [(x,y), ...],
                'tanks_hit': [tank_ref, ...],
                'player_hit': bool,
            }
        """
        events = {
            'eagle_hit': False,
            'walls_destroyed': [],
            'tanks_hit': [],
            'player_hit': False,
        }
        
        # Update each bullet
        for bullet in self.bullets:
            if not bullet.active:
                continue
            
            result = bullet.update(grid, grid_size)
            
            if result == 'eagle_hit':
                events['eagle_hit'] = True
            elif result == 'wall_destroyed':
                events['walls_destroyed'].append((bullet.x, bullet.y))
        
        # Check bullet vs tank collisions
        for bullet in self.bullets:
            if not bullet.active:
                continue
            
            bx, by = bullet.get_tile_pos()
            
            # Bullet vs player
            if bullet.owner != 'player' and player is not None:
                if (bx, by) == (player.x, player.y):
                    events['player_hit'] = True
                    bullet.active = False
                    continue
            
            # Bullet vs enemy tanks
            if bullet.owner == 'player':
                for tank in tanks:
                    if tank.alive and (bx, by) == (tank.x, tank.y):
                        events['tanks_hit'].append(tank)
                        bullet.active = False
                        break
        
        # Bullet vs bullet collision
        active_bullets = [b for b in self.bullets if b.active]
        for i in range(len(active_bullets)):
            for j in range(i + 1, len(active_bullets)):
                b1, b2 = active_bullets[i], active_bullets[j]
                if b1.active and b2.active:
                    if b1.get_tile_pos() == b2.get_tile_pos():
                        b1.active = False
                        b2.active = False
        
        # Remove inactive bullets
        self.bullets = [b for b in self.bullets if b.active]
        
        return events
    
    def clear(self):
        self.bullets = []

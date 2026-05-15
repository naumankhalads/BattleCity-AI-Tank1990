"""
Battle City - Renderer
Handles drawing the game grid, tanks, bullets, and UI sidebar using Pygame.
"""

import pygame
from constants import (
    GRID_SIZE, TILE_SIZE, SIDEBAR_WIDTH, WINDOW_WIDTH, WINDOW_HEIGHT,
    BOSS_GRID_SIZE, BOSS_TILE_SIZE,
    EMPTY, BRICK, STEEL, WATER, FOREST, EAGLE,
    COLOR_EMPTY, COLOR_BRICK, COLOR_BRICK_LIGHT, COLOR_STEEL, COLOR_STEEL_DARK,
    COLOR_WATER, COLOR_WATER_LIGHT, COLOR_FOREST, COLOR_FOREST_DARK, COLOR_EAGLE,
    COLOR_PLAYER, COLOR_BULLET, WHITE, BLACK, RED, GREEN, BLUE, GRAY, DARK_GRAY, YELLOW, CYAN
)

class Renderer:
    def __init__(self, screen, font):
        self.screen = screen
        self.font = font
    
    def draw(self, game_state):
        """Main draw function."""
        self.screen.fill(BLACK)
        
        # Draw game grid
        self._draw_grid(game_state)
        
        # Draw entities
        self._draw_bullets(game_state.bullet_manager.bullets, game_state.is_boss_level())
        self._draw_tanks(game_state)
        
        # Draw overlay (like forest which hides tanks)
        self._draw_forest_overlay(game_state)
        
        # Draw UI
        self._draw_sidebar(game_state)
        
        # Draw message if game over / level transition
        self._draw_messages(game_state)
        
        pygame.display.flip()
    
    def _get_tile_size(self, is_boss_level):
        return BOSS_TILE_SIZE if is_boss_level else TILE_SIZE

    def _draw_grid(self, game_state):
        grid = game_state.grid
        size = len(grid)
        tile_size = self._get_tile_size(game_state.is_boss_level())
        
        for y in range(size):
            for x in range(size):
                tile = grid[y][x]
                rect = pygame.Rect(x * tile_size, y * tile_size, tile_size, tile_size)
                
                if tile == EMPTY:
                    pygame.draw.rect(self.screen, COLOR_EMPTY, rect)
                elif tile == BRICK:
                    pygame.draw.rect(self.screen, COLOR_BRICK, rect)
                    # Brick pattern
                    pygame.draw.line(self.screen, COLOR_BRICK_LIGHT, (rect.x, rect.y + tile_size//2), (rect.right, rect.y + tile_size//2))
                    pygame.draw.line(self.screen, COLOR_BRICK_LIGHT, (rect.x + tile_size//2, rect.y), (rect.x + tile_size//2, rect.y + tile_size//2))
                elif tile == STEEL:
                    pygame.draw.rect(self.screen, COLOR_STEEL, rect)
                    pygame.draw.rect(self.screen, COLOR_STEEL_DARK, rect.inflate(-4, -4))
                elif tile == WATER:
                    # Animate water slightly based on ticks
                    offset = (game_state.ticks // 30) % 2
                    color = COLOR_WATER_LIGHT if offset == 0 else COLOR_WATER
                    pygame.draw.rect(self.screen, color, rect)
                elif tile == FOREST:
                    # Base layer, drawn over later
                    pygame.draw.rect(self.screen, COLOR_FOREST_DARK, rect)
                elif tile == EAGLE:
                    pygame.draw.rect(self.screen, BLACK, rect)
                    pygame.draw.polygon(self.screen, COLOR_EAGLE, [
                        (rect.centerx, rect.top + 2),
                        (rect.right - 2, rect.bottom - 2),
                        (rect.left + 2, rect.bottom - 2)
                    ])

    def _draw_forest_overlay(self, game_state):
        grid = game_state.grid
        size = len(grid)
        tile_size = self._get_tile_size(game_state.is_boss_level())
        
        # Forest is drawn translucent over tanks
        forest_surface = pygame.Surface((tile_size, tile_size), pygame.SRCALPHA)
        pygame.draw.rect(forest_surface, (*COLOR_FOREST, 180), forest_surface.get_rect())
        
        for y in range(size):
            for x in range(size):
                if grid[y][x] == FOREST:
                    self.screen.blit(forest_surface, (x * tile_size, y * tile_size))

    def _draw_tanks(self, game_state):
        tile_size = self._get_tile_size(game_state.is_boss_level())
        
        tanks_to_draw = []
        if game_state.player and game_state.player.alive:
            tanks_to_draw.append(game_state.player)
        for tank in game_state.enemies:
            if tank.alive:
                tanks_to_draw.append(tank)
                
        for tank in tanks_to_draw:
            if tank.flash_timer > 0 and (tank.flash_timer // 2) % 2 == 0:
                color = WHITE
            else:
                color = tank.color
                
            rect = pygame.Rect(tank.x * tile_size + 2, tank.y * tile_size + 2, tile_size - 4, tile_size - 4)
            pygame.draw.rect(self.screen, color, rect)
            
            # Draw gun barrel
            center = rect.center
            barrel_length = tile_size // 2
            dx, dy = tank.direction
            end_pos = (center[0] + dx * barrel_length, center[1] + dy * barrel_length)
            pygame.draw.line(self.screen, BLACK, center, end_pos, 4)
            
            # Spawn protection shield
            if tank.spawn_protection > 0:
                pygame.draw.circle(self.screen, WHITE, center, tile_size // 2, 1)
                
            # Draw HP bar for Boss
            if tank.tank_type == 'boss':
                hp_ratio = tank.hp / tank.max_hp
                bar_rect = pygame.Rect(tank.x * tile_size, tank.y * tile_size - 6, tile_size, 4)
                pygame.draw.rect(self.screen, RED, bar_rect)
                pygame.draw.rect(self.screen, GREEN, (bar_rect.x, bar_rect.y, int(tile_size * hp_ratio), 4))

    def _draw_bullets(self, bullets, is_boss_level):
        tile_size = self._get_tile_size(is_boss_level)
        for bullet in bullets:
            # Bullet is smaller, centered in tile
            center_x = int((bullet.x + 0.5) * tile_size)
            center_y = int((bullet.y + 0.5) * tile_size)
            pygame.draw.circle(self.screen, COLOR_BULLET, (center_x, center_y), max(2, tile_size // 8))

    def _draw_sidebar(self, game_state):
        sidebar_rect = pygame.Rect(WINDOW_WIDTH - SIDEBAR_WIDTH, 0, SIDEBAR_WIDTH, WINDOW_HEIGHT)
        pygame.draw.rect(self.screen, DARK_GRAY, sidebar_rect)
        pygame.draw.line(self.screen, GRAY, (sidebar_rect.left, 0), (sidebar_rect.left, WINDOW_HEIGHT), 2)
        
        x = sidebar_rect.left + 15
        y = 20
        
        # Level Info
        title = f"LEVEL {game_state.current_level}"
        if game_state.is_boss_level():
            title = "BOSS BATTLE"
        
        text = self.font.render(title, True, YELLOW)
        self.screen.blit(text, (x, y))
        y += 40
        
        # Player Stats
        text = self.font.render("PLAYER", True, WHITE)
        self.screen.blit(text, (x, y))
        y += 25
        text = self.font.render(f"Lives: {game_state.player.lives if game_state.player else 0}", True, GREEN)
        self.screen.blit(text, (x, y))
        y += 25
        text = self.font.render(f"Score: {game_state.player.score if game_state.player else 0}", True, WHITE)
        self.screen.blit(text, (x, y))
        y += 50
        
        # Level Progress
        if not game_state.is_boss_level():
            text = self.font.render("ENEMIES", True, WHITE)
            self.screen.blit(text, (x, y))
            y += 25
            remaining = len(game_state.enemy_pool) + len([t for t in game_state.enemies if t.alive])
            text = self.font.render(f"Remaining: {remaining}", True, RED)
            self.screen.blit(text, (x, y))
            y += 40
            
            # Show current tank types on field
            text = self.font.render("Active Types:", True, GRAY)
            self.screen.blit(text, (x, y))
            y += 20
            types = set(t.tank_type for t in game_state.enemies if t.alive)
            for t_type in types:
                text = self.font.render(f"- {t_type.capitalize()}", True, WHITE)
                self.screen.blit(text, (x + 10, y))
                y += 20
        else:
            # Boss stats
            text = self.font.render("BOSS", True, RED)
            self.screen.blit(text, (x, y))
            y += 25
            boss = next((t for t in game_state.enemies if t.tank_type == 'boss' and t.alive), None)
            if boss:
                text = self.font.render(f"HP: {boss.hp}/{boss.max_hp}", True, WHITE)
                self.screen.blit(text, (x, y))
                y += 25
                text = self.font.render(f"Phase: {boss.phase}", True, YELLOW)
                self.screen.blit(text, (x, y))
                y += 25
                
                # Show minimax stats
                if boss.minimax_log:
                    latest = boss.minimax_log[-1]
                    y += 20
                    text = self.font.render("AI Analysis:", True, GRAY)
                    self.screen.blit(text, (x, y))
                    y += 20
                    text = self.font.render(f"Depth: {latest['depth']}", True, WHITE)
                    self.screen.blit(text, (x, y))
                    y += 20
                    text = self.font.render(f"Nodes: {latest['nodes_with_pruning']}", True, GREEN)
                    self.screen.blit(text, (x, y))
                    y += 20
                    text = self.font.render(f"Speedup: {latest['speedup']}x", True, CYAN)
                    self.screen.blit(text, (x, y))

    def _draw_messages(self, game_state):
        if game_state.state == 'game_over':
            self._draw_centered_text("GAME OVER", RED, -20)
            self._draw_centered_text("Press ENTER to Restart", WHITE, 20)
        elif game_state.state == 'victory':
            self._draw_centered_text("VICTORY!", GREEN, -20)
            self._draw_centered_text("Press ENTER to Next Level", WHITE, 20)
        elif game_state.state == 'game_won':
            self._draw_centered_text("YOU BEAT THE GAME!", YELLOW, -20)
            self._draw_centered_text("Press ENTER to Exit", WHITE, 20)

    def _draw_centered_text(self, text, color, y_offset=0):
        # Center in the grid area, ignoring sidebar
        surface = self.font.render(text, True, color)
        rect = surface.get_rect(center=((WINDOW_WIDTH - SIDEBAR_WIDTH) // 2, WINDOW_HEIGHT // 2 + y_offset))
        
        # Draw background rect
        bg_rect = rect.inflate(20, 10)
        pygame.draw.rect(self.screen, BLACK, bg_rect)
        pygame.draw.rect(self.screen, WHITE, bg_rect, 2)
        
        self.screen.blit(surface, rect)

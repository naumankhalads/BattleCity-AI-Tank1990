"""
Battle City (Tank 1990) AI Project
AL2002 Artificial Intelligence Lab | Spring 2026

Entry point for the game. Run this file to start.
"""

import pygame
import sys
from constants import WINDOW_WIDTH, WINDOW_HEIGHT, FPS, BLACK
from game import GameState
from renderer import Renderer

def main():
    pygame.init()
    pygame.display.set_caption("Battle City AI - Tank 1990")
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()
    
    # Initialize fonts
    try:
        font = pygame.font.SysFont("Courier New", 16, bold=True)
    except:
        font = pygame.font.Font(None, 20)

    # Initialize game and renderer
    game = GameState()
    renderer = Renderer(screen, font)
    
    # Start level 1
    game.start_level(1)
    
    running = True
    while running:
        # 1. Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    # Handle state transitions
                    if game.state == 'victory':
                        game.start_level(game.current_level + 1)
                    elif game.state == 'game_over':
                        # Restart from level 1
                        game.player = None  # Reset player stats
                        game.start_level(1)
                    elif game.state == 'game_won':
                        running = False
                elif event.key == pygame.K_ESCAPE:
                    running = False
        
        # 2. Handle continuous input
        keys = pygame.key.get_pressed()
        game.handle_player_input(keys)
        
        # 3. Update game state
        game.update()
        
        # 4. Render
        renderer.draw(game)
        
        # 5. Cap framerate
        clock.tick(FPS)
        
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()

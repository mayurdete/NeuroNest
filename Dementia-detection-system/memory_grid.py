import pygame
import random
import time
import csv
import os
from datetime import datetime
from pygame import gfxdraw

# Initialize Pygame
pygame.init()
pygame.font.init()

# Constants
SCREEN_WIDTH = 900
SCREEN_HEIGHT = 700
GRID_SIZE = 3
CELL_SIZE = 120
CELL_MARGIN = 20
GRID_OFFSET_X = (SCREEN_WIDTH - (GRID_SIZE * (CELL_SIZE + CELL_MARGIN))) // 2
GRID_OFFSET_Y = 250
COLORS = [
    (255, 89, 94),   # Red
    (255, 202, 58),  # Yellow
    (138, 201, 38),  # Green
    (25, 130, 196),  # Blue
    (106, 76, 147),  # Purple
]
NEUTRAL_COLOR = (50, 50, 65)
HIGHLIGHT_COLOR = (255, 255, 255, 180)
GLOW_COLOR = (255, 255, 200, 100)

# Create screen
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Memory Grid - Cognitive Assessment")
clock = pygame.time.Clock()

# Fonts
title_font = pygame.font.Font(None, 64)
instruction_font = pygame.font.Font(None, 36)
score_font = pygame.font.Font(None, 48)
cell_font = pygame.font.Font(None, 72)
feedback_font = pygame.font.Font(None, 42)

class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.size = random.randint(3, 8)
        self.speed_x = random.uniform(-2, 2)
        self.speed_y = random.uniform(-2, 2)
        self.life = 100
    
    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.life -= 3
        self.size = max(0, self.size - 0.1)
        return self.life > 0
    
    def draw(self, surface):
        alpha = int(self.life * 2.55)
        color_with_alpha = (*self.color[:3], alpha)
        pygame.gfxdraw.filled_circle(surface, int(self.x), int(self.y), int(self.size), color_with_alpha)
        pygame.gfxdraw.aacircle(surface, int(self.x), int(self.y), int(self.size), color_with_alpha)

class AnimatedCell:
    def __init__(self, row, col, color):
        self.row = row
        self.col = col
        self.color = color
        self.x = GRID_OFFSET_X + col * (CELL_SIZE + CELL_MARGIN) + CELL_SIZE // 2
        self.y = GRID_OFFSET_Y + row * (CELL_SIZE + CELL_MARGIN) + CELL_SIZE // 2
        self.animation_progress = 0
        self.animation_speed = 0.1
        self.particles = []
        self.pulse_value = 0
        self.pulse_speed = 0.15
    
    def update(self):
        self.animation_progress = min(1.0, self.animation_progress + self.animation_speed)
        self.pulse_value = (self.pulse_value + self.pulse_speed) % (2 * 3.14159)
        
        # Update particles
        self.particles = [p for p in self.particles if p.update()]
    
    def trigger(self):
        self.animation_progress = 0
        # Create particles
        for _ in range(15):
            angle = random.uniform(0, 2 * 3.14159)
            speed = random.uniform(1, 3)
            self.particles.append(Particle(
                self.x, self.y,
                self.color,
            ))
    
    def draw(self, surface, is_active=False):
        # Calculate current size with animation
        current_size = CELL_SIZE * 0.8
        if self.animation_progress < 1.0:
            ease_out = 1 - (1 - self.animation_progress) ** 2
            current_size = CELL_SIZE * (0.8 + 0.4 * ease_out)
        
        # Calculate position
        rect = pygame.Rect(
            self.x - current_size // 2,
            self.y - current_size // 2,
            current_size,
            current_size
        )
        
        # Draw glow effect if active
        if is_active:
            pulse = (1 + 0.2 * abs(pygame.math.Vector2(1, 0).rotate(self.pulse_value * 57.3).x))
            glow_size = int(current_size * 1.2 * pulse)
            glow_rect = pygame.Rect(
                self.x - glow_size // 2,
                self.y - glow_size // 2,
                glow_size,
                glow_size
            )
            
            # Draw multiple layers for glow effect
            for i in range(3):
                alpha = 60 - i * 20
                glow_color = (*self.color[:3], alpha)
                temp_surface = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
                pygame.draw.rect(temp_surface, glow_color, 
                               (0, 0, glow_size, glow_size),
                               border_radius=15)
                surface.blit(temp_surface, glow_rect)
        
        # Draw main cell with rounded corners
        pygame.draw.rect(surface, self.color, rect, border_radius=12)
        
        # Draw highlight
        highlight = pygame.Rect(rect.x + 5, rect.y + 5, rect.width - 10, 20)
        highlight_color = (*HIGHLIGHT_COLOR[:3], 100)
        temp_surface = pygame.Surface((highlight.width, highlight.height), pygame.SRCALPHA)
        pygame.draw.rect(temp_surface, highlight_color, (0, 0, highlight.width, highlight.height), 
                        border_radius=6)
        surface.blit(temp_surface, highlight)
        
        # Draw particles
        for particle in self.particles:
            particle.draw(surface)
        
        return rect

class MemoryGridGame:
    def __init__(self):
        self.sequence = []
        self.player_sequence = []
        self.level = 1
        self.score = 0
        self.state = "SHOWING"  # SHOWING, WAITING, GAME_OVER, FEEDBACK
        self.cells = []
        self.show_index = 0
        self.show_timer = 0
        self.last_click_time = 0
        self.reaction_times = []
        self.error_count = 0
        self.start_time = None
        self.completion_time = 0
        self.user_id = self.get_user_id()
        self.attempt_no = 1
        self.initialize_grid()
        
    def get_user_id(self):
        if os.path.exists("score.csv"):
            with open("score.csv", "r") as f:
                reader = csv.reader(f)
                rows = list(reader)
                if len(rows) > 1:
                    return str(max([int(row[0]) for row in rows[1:] if row[0].isdigit()]) + 1)
        return "1"
    
    def initialize_grid(self):
        self.cells = []
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                color = NEUTRAL_COLOR
                self.cells.append(AnimatedCell(row, col, color))
    
    def generate_sequence(self):
        self.sequence = []
        for _ in range(self.level + 1):
            self.sequence.append(random.randint(0, GRID_SIZE * GRID_SIZE - 1))
    
    def get_cell_position(self, index):
        row = index // GRID_SIZE
        col = index % GRID_SIZE
        return row, col
    
    def draw_grid(self):
        for idx, cell in enumerate(self.cells):
            is_active = False
            if self.state == "SHOWING" and idx == self.sequence[self.show_index]:
                is_active = True
                cell.color = COLORS[idx % len(COLORS)]
            elif self.state == "WAITING" and idx in self.player_sequence:
                is_active = True
                cell.color = COLORS[idx % len(COLORS)]
            else:
                cell.color = NEUTRAL_COLOR
            
            cell.update()
            cell.draw(screen, is_active)
    
    def draw_ui(self):
        # Draw title with gradient
        title = title_font.render("MEMORY GRID", True, (255, 255, 255))
        shadow = title_font.render("MEMORY GRID", True, (100, 100, 150))
        screen.blit(shadow, (SCREEN_WIDTH//2 - title.get_width()//2 + 3, 53))
        screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 50))
        
        # Draw level and score
        level_text = instruction_font.render(f"Level: {self.level}", True, (200, 200, 255))
        screen.blit(level_text, (50, 50))
        
        score_text = instruction_font.render(f"Score: {self.score}", True, (200, 255, 200))
        screen.blit(score_text, (SCREEN_WIDTH - 200, 50))
        
        # Draw sequence length
        seq_text = instruction_font.render(f"Sequence Length: {len(self.sequence)}", True, (255, 255, 200))
        screen.blit(seq_text, (SCREEN_WIDTH//2 - seq_text.get_width()//2, 120))
        
        # Draw instructions based on state
        if self.state == "SHOWING":
            instruction = "Watch the sequence carefully..."
            color = (255, 200, 100)
        elif self.state == "WAITING":
            instruction = f"Repeat the sequence! ({len(self.player_sequence)}/{len(self.sequence)})"
            color = (200, 255, 200)
        elif self.state == "FEEDBACK":
            if len(self.player_sequence) == len(self.sequence):
                instruction = "Perfect! Next level..."
                color = (100, 255, 100)
            else:
                instruction = f"Game Over! Final Score: {self.score}"
                color = (255, 100, 100)
        
        if self.state != "GAME_OVER":
            instr_text = instruction_font.render(instruction, True, color)
            screen.blit(instr_text, (SCREEN_WIDTH//2 - instr_text.get_width()//2, 170))
        
        # Draw progress bar
        if self.state == "WAITING":
            progress = len(self.player_sequence) / len(self.sequence)
            bar_width = 400
            bar_height = 20
            bar_x = SCREEN_WIDTH//2 - bar_width//2
            bar_y = 200
            
            # Background
            pygame.draw.rect(screen, (50, 50, 70), 
                           (bar_x, bar_y, bar_width, bar_height), 
                           border_radius=10)
            
            # Progress fill with gradient
            fill_width = int(bar_width * progress)
            for i in range(fill_width):
                ratio = i / fill_width if fill_width > 0 else 0
                color_gradient = (
                    int(100 + ratio * 155),
                    int(150 + ratio * 105),
                    int(255)
                )
                pygame.draw.rect(screen, color_gradient,
                               (bar_x + i, bar_y + 2, 1, bar_height - 4))
            
            # Border
            pygame.draw.rect(screen, (100, 100, 150), 
                           (bar_x, bar_y, bar_width, bar_height), 
                           2, border_radius=10)
    
    def draw_game_over(self):
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))
        
        # Game over text
        game_over = title_font.render("GAME OVER", True, (255, 100, 100))
        screen.blit(game_over, (SCREEN_WIDTH//2 - game_over.get_width()//2, 200))
        
        # Final score
        final_score = score_font.render(f"Final Score: {self.score}", True, (255, 255, 200))
        screen.blit(final_score, (SCREEN_WIDTH//2 - final_score.get_width()//2, 280))
        
        # Statistics
        avg_reaction = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
        stats = [
            f"Levels Completed: {self.level - 1}",
            f"Errors Made: {self.error_count}",
            f"Avg Reaction Time: {avg_reaction:.0f}ms",
            f"Completion Time: {self.completion_time:.1f}s"
        ]
        
        for i, stat in enumerate(stats):
            stat_text = instruction_font.render(stat, True, (200, 200, 255))
            screen.blit(stat_text, (SCREEN_WIDTH//2 - stat_text.get_width()//2, 350 + i * 50))
        
        # Restart instruction
        restart_text = instruction_font.render("Press SPACE to play again or ESC to quit", True, (255, 255, 150))
        screen.blit(restart_text, (SCREEN_WIDTH//2 - restart_text.get_width()//2, 550))
    
    def save_results(self):
        # Calculate metrics
        accuracy = len(self.player_sequence) / len(self.sequence) if self.sequence else 0
        avg_reaction_time = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
        
        # Prepare data row
        data = {
            'user_id': self.user_id,
            'game_id': 'Memory_Grid',
            'cognitive_domain': 'Working Memory',
            'attempt_no': self.attempt_no,
            'accuracy': round(accuracy * 100, 2),
            'reaction_time_ms': round(avg_reaction_time, 2),
            'completion_time_sec': round(self.completion_time, 2),
            'error_count': self.error_count,
            'score': self.score,
            'session_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # Check if file exists and write header if needed
        file_exists = os.path.exists('score.csv')
        
        with open('score.csv', 'a', newline='') as csvfile:
            fieldnames = ['user_id', 'game_id', 'cognitive_domain', 'attempt_no', 
                         'accuracy', 'reaction_time_ms', 'completion_time_sec', 
                         'error_count', 'score', 'session_date']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            if not file_exists:
                writer.writeheader()
            
            writer.writerow(data)
        
        print(f"Results saved to score.csv for user {self.user_id}")
    
    def reset_game(self):
        self.sequence = []
        self.player_sequence = []
        self.level = 1
        self.score = 0
        self.state = "SHOWING"
        self.show_index = 0
        self.show_timer = 0
        self.reaction_times = []
        self.error_count = 0
        self.completion_time = 0
        self.attempt_no += 1
        self.start_time = time.time()
        self.generate_sequence()
    
    def run(self):
        self.start_time = time.time()
        self.generate_sequence()
        running = True
        
        while running:
            current_time = time.time()
            screen.fill((20, 20, 35))  # Dark blue background
            
            # Draw starry background
            for _ in range(5):
                x = random.randint(0, SCREEN_WIDTH)
                y = random.randint(0, SCREEN_HEIGHT)
                size = random.randint(1, 3)
                brightness = random.randint(150, 255)
                pygame.draw.circle(screen, (brightness, brightness, brightness), (x, y), size)
            
            # Game logic
            if self.state == "SHOWING":
                if self.show_timer == 0:
                    cell_idx = self.sequence[self.show_index]
                    self.cells[cell_idx].trigger()
                
                self.show_timer += 1
                if self.show_timer > 60:  # Show each cell for 1 second
                    self.show_timer = 0
                    self.show_index += 1
                    
                    if self.show_index >= len(self.sequence):
                        self.state = "WAITING"
                        self.show_index = 0
                        self.player_sequence = []
            
            elif self.state == "FEEDBACK":
                self.show_timer += 1
                if self.show_timer > 90:  # Show feedback for 1.5 seconds
                    self.show_timer = 0
                    if len(self.player_sequence) == len(self.sequence):
                        self.level += 1
                        self.score += self.level * 100
                        self.state = "SHOWING"
                        self.generate_sequence()
                    else:
                        self.completion_time = time.time() - self.start_time
                        self.save_results()
                        self.state = "GAME_OVER"
            
            # Draw game elements
            self.draw_grid()
            self.draw_ui()
            
            if self.state == "GAME_OVER":
                self.draw_game_over()
            
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE and self.state == "GAME_OVER":
                        self.reset_game()
                
                elif event.type == pygame.MOUSEBUTTONDOWN and self.state == "WAITING":
                    mouse_pos = pygame.mouse.get_pos()
                    click_time = time.time()
                    
                    # Check which cell was clicked
                    for idx, cell in enumerate(self.cells):
                        row, col = self.get_cell_position(idx)
                        cell_x = GRID_OFFSET_X + col * (CELL_SIZE + CELL_MARGIN)
                        cell_y = GRID_OFFSET_Y + row * (CELL_SIZE + CELL_MARGIN)
                        cell_rect = pygame.Rect(cell_x, cell_y, CELL_SIZE, CELL_SIZE)
                        
                        if cell_rect.collidepoint(mouse_pos):
                            if self.last_click_time > 0:
                                reaction_time = (click_time - self.last_click_time) * 1000
                                self.reaction_times.append(reaction_time)
                            
                            self.last_click_time = click_time
                            
                            # Animate the clicked cell
                            cell.trigger()
                            
                            # Check if this is the correct cell in sequence
                            expected_cell = self.sequence[len(self.player_sequence)]
                            if idx == expected_cell:
                                self.player_sequence.append(idx)
                                
                                if len(self.player_sequence) == len(self.sequence):
                                    self.state = "FEEDBACK"
                                    self.show_timer = 0
                            else:
                                self.error_count += 1
                                self.player_sequence.append(idx)  # Add error
                                self.state = "FEEDBACK"
                                self.show_timer = 0
            
            pygame.display.flip()
            clock.tick(60)
        
        pygame.quit()

# Run the game
if __name__ == "__main__":
    game = MemoryGridGame()
    game.run()
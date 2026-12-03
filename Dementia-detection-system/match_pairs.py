import pygame
import random
import time
import csv
import os
import math
from datetime import datetime
from pygame import gfxdraw

# Initialize PyGame
pygame.init()
pygame.font.init()

# Constants
SCREEN_WIDTH = 1500
SCREEN_HEIGHT = 850
GRID_SIZE = 4  # 4x4 grid = 16 cards = 8 pairs
CARD_WIDTH = 120
CARD_HEIGHT = 120
CARD_RADIUS = 15
CARD_SPACING = 30
GRID_OFFSET_X = (SCREEN_WIDTH - (GRID_SIZE * (CARD_WIDTH + CARD_SPACING))) // 2
GRID_OFFSET_Y = 180

# Colors
BACKGROUND = (25, 30, 45)
TITLE_COLOR = (255, 180, 100)
TEXT_COLOR = (230, 230, 255)
CARD_BACK_COLOR = (60, 70, 100)
CARD_FRONT_COLOR = (40, 45, 70)
CORRECT_COLOR = (100, 255, 150)
WRONG_COLOR = (255, 100, 120)
HIGHLIGHT_COLOR = (255, 255, 200)

# Symbol colors for cards
SYMBOL_COLORS = [
    (255, 89, 94),    # Red
    (138, 201, 38),   # Green
    (25, 130, 196),   # Blue
    (255, 202, 58),   # Yellow
    (106, 76, 147),   # Purple
    (255, 140, 50),   # Orange
    (0, 200, 200),    # Cyan
    (200, 100, 255),  # Magenta
]

# Symbol shapes
SYMBOL_SHAPES = [
    "circle", "square", "triangle", "diamond",
    "star", "hexagon", "heart", "cross"
]

class Particle:
    def __init__(self, x, y, color, shape=None):
        self.x = x
        self.y = y
        self.color = color
        self.shape = shape
        self.size = random.randint(3, 8)
        self.speed_x = random.uniform(-2, 2)
        self.speed_y = random.uniform(-2, 2)
        self.life = 100
        self.rotation = random.uniform(0, 360)
        self.rotation_speed = random.uniform(-5, 5)
        self.glow_alpha = 255
    
    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.life -= 2
        self.size = max(0, self.size - 0.05)
        self.rotation += self.rotation_speed
        self.glow_alpha = max(0, self.glow_alpha - 5)
        return self.life > 0
    
    def draw(self, surface):
        alpha = int(self.life * 2.55)
        
        if self.shape:
            # Draw shape particle
            shape_size = int(self.size * 2)
            shape_surface = pygame.Surface((shape_size * 2, shape_size * 2), pygame.SRCALPHA)
            
            if self.shape == "circle":
                pygame.draw.circle(shape_surface, (*self.color[:3], alpha),
                                 (shape_size, shape_size), shape_size)
            elif self.shape == "square":
                pygame.draw.rect(shape_surface, (*self.color[:3], alpha),
                               (shape_size//2, shape_size//2, shape_size, shape_size))
            elif self.shape == "triangle":
                points = [
                    (shape_size, shape_size//2),
                    (shape_size//2, shape_size * 1.5),
                    (shape_size * 1.5, shape_size * 1.5)
                ]
                pygame.draw.polygon(shape_surface, (*self.color[:3], alpha), points)
            
            if self.rotation != 0:
                shape_surface = pygame.transform.rotate(shape_surface, self.rotation)
            
            surface.blit(shape_surface, (int(self.x - shape_surface.get_width()//2),
                                       int(self.y - shape_surface.get_height()//2)))
        else:
            # Draw glow particle
            for i in range(3, 0, -1):
                glow_size = int(self.size * (1 + i * 0.3))
                glow_alpha = alpha // (i * 2)
                color_with_alpha = (*self.color[:3], glow_alpha)
                pygame.gfxdraw.filled_circle(surface, int(self.x), int(self.y), 
                                           glow_size, color_with_alpha)
            
            # Main particle
            color_with_alpha = (*self.color[:3], alpha)
            pygame.gfxdraw.filled_circle(surface, int(self.x), int(self.y), 
                                       int(self.size), color_with_alpha)
            pygame.gfxdraw.aacircle(surface, int(self.x), int(self.y), 
                                  int(self.size), color_with_alpha)

class MemoryCard:
    def __init__(self, row, col, symbol, color, shape):
        self.row = row
        self.col = col
        self.symbol = symbol
        self.color = color
        self.shape = shape
        self.x = GRID_OFFSET_X + col * (CARD_WIDTH + CARD_SPACING) + CARD_WIDTH // 2
        self.y = GRID_OFFSET_Y + row * (CARD_HEIGHT + CARD_SPACING) + CARD_HEIGHT // 2
        self.is_flipped = False
        self.is_matched = False
        self.rotation = 0
        self.flip_progress = 0
        self.flip_speed = 0.15
        self.flip_direction = 1
        self.highlight_alpha = 0
        self.particles = []
        self.pulse = 0
        self.pulse_speed = 0.1
        self.reveal_timer = 0
        self.max_reveal_time = 60  # 1 second to view before auto-flip back
    
    def update(self):
        self.pulse += self.pulse_speed
        
        # Update flip animation
        if self.flip_progress < 1.0 and self.flip_direction == 1:
            self.flip_progress = min(1.0, self.flip_progress + self.flip_speed)
        elif self.flip_progress > 0.0 and self.flip_direction == -1:
            self.flip_progress = max(0.0, self.flip_progress - self.flip_speed)
        
        # Update reveal timer for unmatched flipped cards
        if self.is_flipped and not self.is_matched:
            self.reveal_timer += 1
        
        # Update highlight
        if self.highlight_alpha > 0:
            self.highlight_alpha = max(0, self.highlight_alpha - 3)
        
        # Update particles
        self.particles = [p for p in self.particles if p.update()]
    
    def flip(self):
        if not self.is_matched:
            self.is_flipped = not self.is_flipped
            self.flip_direction = 1 if self.is_flipped else -1
            self.reveal_timer = 0
            return True
        return False
    
    def match(self):
        self.is_matched = True
        self.highlight_alpha = 200
        self.create_match_particles()
    
    def create_match_particles(self):
        for _ in range(25):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(1, 3)
            self.particles.append(Particle(
                self.x + random.randint(-CARD_WIDTH//3, CARD_WIDTH//3),
                self.y + random.randint(-CARD_HEIGHT//3, CARD_HEIGHT//3),
                self.color,
                self.shape if random.random() > 0.5 else None
            ))
    
    def create_wrong_particles(self):
        for _ in range(15):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(1, 2)
            self.particles.append(Particle(
                self.x,
                self.y,
                WRONG_COLOR
            ))
    
    def draw(self, surface):
        # Calculate current width based on flip progress
        current_width = CARD_WIDTH * (1 - abs(self.flip_progress - 0.5) * 2)
        current_width = max(5, current_width)  # Never disappear completely
        
        # Draw card shadow
        shadow_rect = pygame.Rect(
            int(self.x - CARD_WIDTH // 2 + 4),
            int(self.y - CARD_HEIGHT // 2 + 6),
            CARD_WIDTH,
            CARD_HEIGHT
        )
        pygame.draw.rect(surface, (0, 0, 0, 80), shadow_rect, border_radius=CARD_RADIUS)
        
        # Draw highlight if matched
        if self.highlight_alpha > 0:
            highlight_size = CARD_WIDTH + 20
            highlight_rect = pygame.Rect(
                int(self.x - highlight_size // 2),
                int(self.y - highlight_size // 2),
                highlight_size,
                highlight_size
            )
            highlight_color = (*CORRECT_COLOR[:3], self.highlight_alpha)
            temp_surface = pygame.Surface((highlight_size, highlight_size), pygame.SRCALPHA)
            pygame.draw.rect(temp_surface, highlight_color, 
                           (0, 0, highlight_size, highlight_size),
                           border_radius=CARD_RADIUS + 5)
            surface.blit(temp_surface, highlight_rect)
        
        # Draw card
        if self.flip_progress < 0.5:
            # Drawing back of card (facing player)
            card_rect = pygame.Rect(
                int(self.x - current_width // 2),
                int(self.y - CARD_HEIGHT // 2),
                int(current_width),
                CARD_HEIGHT
            )
            
            # Card back with pattern
            for i in range(CARD_HEIGHT):
                ratio = i / CARD_HEIGHT
                r = int(CARD_BACK_COLOR[0] + ratio * 20)
                g = int(CARD_BACK_COLOR[1] + ratio * 20)
                b = int(CARD_BACK_COLOR[2] + ratio * 20)
                pygame.draw.line(surface, (r, g, b),
                               (card_rect.left, card_rect.top + i),
                               (card_rect.right, card_rect.top + i))
            
            # Draw pattern on back
            pattern_color = (80, 90, 120)
            center_size = int(current_width * 0.6)
            pattern_rect = pygame.Rect(
                int(self.x - center_size // 2),
                int(self.y - center_size // 2),
                center_size,
                center_size
            )
            pygame.draw.rect(surface, pattern_color, pattern_rect, 
                           border_radius=center_size // 4)
            
            # Draw question mark
            if current_width > 30:
                font_size = int(current_width * 0.5)
                font = pygame.font.Font(None, font_size)
                question = font.render("?", True, (180, 190, 220))
                surface.blit(question, (self.x - question.get_width()//2,
                                      self.y - question.get_height()//2))
            
            # Border
            pygame.draw.rect(surface, (120, 130, 180), card_rect, 
                           2, border_radius=CARD_RADIUS)
        else:
            # Drawing front of card (showing symbol)
            card_rect = pygame.Rect(
                int(self.x - current_width // 2),
                int(self.y - CARD_HEIGHT // 2),
                int(current_width),
                CARD_HEIGHT
            )
            
            # Card front with gradient
            for i in range(CARD_HEIGHT):
                ratio = i / CARD_HEIGHT
                r = int(CARD_FRONT_COLOR[0] + ratio * 30)
                g = int(CARD_FRONT_COLOR[1] + ratio * 30)
                b = int(CARD_FRONT_COLOR[2] + ratio * 30)
                pygame.draw.line(surface, (r, g, b),
                               (card_rect.left, card_rect.top + i),
                               (card_rect.right, card_rect.top + i))
            
            # Draw symbol if fully flipped
            if self.flip_progress >= 1.0 and self.is_flipped:
                symbol_size = int(min(CARD_WIDTH, CARD_HEIGHT) * 0.5)
                
                # Pulsing effect for matched cards
                if self.is_matched:
                    pulse_factor = 1 + 0.1 * abs(math.sin(self.pulse))
                    symbol_size = int(symbol_size * pulse_factor)
                
                # Draw symbol based on shape
                symbol_color = self.color
                
                if self.shape == "circle":
                    pygame.draw.circle(surface, symbol_color,
                                     (int(self.x), int(self.y)), symbol_size // 2)
                    pygame.draw.circle(surface, (255, 255, 255, 150),
                                     (int(self.x), int(self.y)), symbol_size // 2, 2)
                
                elif self.shape == "square":
                    square_rect = pygame.Rect(
                        self.x - symbol_size // 2,
                        self.y - symbol_size // 2,
                        symbol_size,
                        symbol_size
                    )
                    pygame.draw.rect(surface, symbol_color, square_rect)
                    pygame.draw.rect(surface, (255, 255, 255, 150), square_rect, 2)
                
                elif self.shape == "triangle":
                    points = [
                        (self.x, self.y - symbol_size // 2),
                        (self.x - symbol_size // 2, self.y + symbol_size // 2),
                        (self.x + symbol_size // 2, self.y + symbol_size // 2)
                    ]
                    pygame.draw.polygon(surface, symbol_color, points)
                    pygame.draw.polygon(surface, (255, 255, 255, 150), points, 2)
                
                elif self.shape == "diamond":
                    points = [
                        (self.x, self.y - symbol_size // 2),
                        (self.x + symbol_size // 2, self.y),
                        (self.x, self.y + symbol_size // 2),
                        (self.x - symbol_size // 2, self.y)
                    ]
                    pygame.draw.polygon(surface, symbol_color, points)
                    pygame.draw.polygon(surface, (255, 255, 255, 150), points, 2)
                
                elif self.shape == "star":
                    # Draw 5-pointed star
                    outer_radius = symbol_size // 2
                    inner_radius = outer_radius * 0.4
                    points = []
                    for i in range(10):
                        angle = math.pi / 2 + i * math.pi / 5
                        radius = outer_radius if i % 2 == 0 else inner_radius
                        x = self.x + radius * math.cos(angle)
                        y = self.y + radius * math.sin(angle)
                        points.append((x, y))
                    pygame.draw.polygon(surface, symbol_color, points)
                    pygame.draw.polygon(surface, (255, 255, 255, 150), points, 2)
                
                elif self.shape == "hexagon":
                    points = []
                    for i in range(6):
                        angle = math.pi / 6 + i * math.pi / 3
                        x = self.x + symbol_size // 2 * math.cos(angle)
                        y = self.y + symbol_size // 2 * math.sin(angle)
                        points.append((x, y))
                    pygame.draw.polygon(surface, symbol_color, points)
                    pygame.draw.polygon(surface, (255, 255, 255, 150), points, 2)
            
            # Border
            border_color = (180, 190, 220) if self.is_flipped else (100, 110, 140)
            pygame.draw.rect(surface, border_color, card_rect, 
                           2, border_radius=CARD_RADIUS)
        
        # Draw particles
        for particle in self.particles:
            particle.draw(surface)
        
        return pygame.Rect(
            self.x - CARD_WIDTH // 2,
            self.y - CARD_HEIGHT // 2,
            CARD_WIDTH,
            CARD_HEIGHT
        )

class MatchPairsGame:
    def __init__(self):
        self.grid_size = GRID_SIZE
        self.cards = []
        self.selected_cards = []
        self.state = "PLAYING"  # PLAYING, MATCH_CHECK, GAME_OVER
        self.score = 0
        self.moves = 0
        self.matches_found = 0
        self.total_pairs = (GRID_SIZE * GRID_SIZE) // 2
        self.error_count = 0
        self.start_time = time.time()
        self.completion_time = 0
        self.reaction_times = []
        self.last_click_time = None
        self.user_id = self.get_user_id()
        self.attempt_no = 1
        self.match_timer = 0
        self.feedback_text = ""
        self.feedback_color = TEXT_COLOR
        self.feedback_timer = 0
        self.initialize_cards()
    
    def get_user_id(self):
        if os.path.exists("score.csv"):
            with open("score.csv", "r") as f:
                reader = csv.reader(f)
                rows = list(reader)
                if len(rows) > 1:
                    user_ids = [int(row[0]) for row in rows[1:] if row[0].isdigit()]
                    if user_ids:
                        return str(max(user_ids) + 1)
        return "1"
    
    def initialize_cards(self):
        self.cards = []
        
        # Create pairs of symbols
        symbols = []
        for i in range(self.total_pairs):
            color = SYMBOL_COLORS[i % len(SYMBOL_COLORS)]
            shape = SYMBOL_SHAPES[i % len(SYMBOL_SHAPES)]
            symbols.append((color, shape))
            symbols.append((color, shape))  # Add the pair
        
        # Shuffle symbols
        random.shuffle(symbols)
        
        # Create card objects
        symbol_index = 0
        for row in range(self.grid_size):
            for col in range(self.grid_size):
                color, shape = symbols[symbol_index]
                symbol = f"{shape}_{color[0]}_{color[1]}_{color[2]}"
                card = MemoryCard(row, col, symbol, color, shape)
                self.cards.append(card)
                symbol_index += 1
    
    def get_card_at_pos(self, x, y):
        for card in self.cards:
            card_rect = pygame.Rect(
                card.x - CARD_WIDTH // 2,
                card.y - CARD_HEIGHT // 2,
                CARD_WIDTH,
                CARD_HEIGHT
            )
            if card_rect.collidepoint(x, y) and not card.is_matched:
                return card
        return None
    
    def check_match(self):
        if len(self.selected_cards) == 2:
            card1, card2 = self.selected_cards
            if card1.symbol == card2.symbol:
                # Match found
                card1.match()
                card2.match()
                self.matches_found += 1
                self.score += 100 * (self.grid_size * self.grid_size // self.moves if self.moves > 0 else 100)
                self.feedback_text = "MATCH!"
                self.feedback_color = CORRECT_COLOR
                
                # Check if game is complete
                if self.matches_found >= self.total_pairs:
                    self.completion_time = time.time() - self.start_time
                    self.state = "GAME_OVER"
                    self.save_results()
            else:
                # No match
                self.error_count += 1
                self.feedback_text = "NO MATCH"
                self.feedback_color = WRONG_COLOR
                
                # Create wrong particles
                card1.create_wrong_particles()
                card2.create_wrong_particles()
            
            self.feedback_timer = 45  # Show feedback for 0.75 seconds
            self.state = "MATCH_CHECK"
            self.match_timer = 60  # Wait 1 second before flipping back
    
    def update(self):
        # Update all cards
        for card in self.cards:
            card.update()
        
        # Handle match check state
        if self.state == "MATCH_CHECK":
            self.match_timer -= 1
            
            if self.match_timer <= 0:
                # Flip back unmatched cards
                for card in self.selected_cards:
                    if not card.is_matched:
                        card.flip()
                
                self.selected_cards = []
                self.state = "PLAYING"
        
        # Update feedback timer
        if self.feedback_timer > 0:
            self.feedback_timer -= 1
    
    def draw(self, surface):
        # Draw background
        surface.fill(BACKGROUND)
        
        # Draw decorative elements
        for i in range(50):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            size = random.randint(1, 3)
            alpha = random.randint(50, 150)
            color = (100 + random.randint(0, 100), 
                   100 + random.randint(0, 100), 
                   150 + random.randint(0, 100), alpha)
            pygame.draw.circle(surface, color, (x, y), size)
        
        # Draw title
        title_font = pygame.font.Font(None, 64)
        title = title_font.render("MEMORY MATCH", True, TITLE_COLOR)
        shadow = title_font.render("MEMORY MATCH", True, (150, 100, 50, 150))
        surface.blit(shadow, (SCREEN_WIDTH//2 - title.get_width()//2 + 3, 53))
        surface.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 50))
        
        # Draw instructions
        instruction_font = pygame.font.Font(None, 32)
        if self.state == "PLAYING":
            instruction = "Click two cards to find matching pairs"
        elif self.state == "MATCH_CHECK":
            instruction = ""
        else:
            instruction = "Game Complete!"
        
        instr_text = instruction_font.render(instruction, True, TEXT_COLOR)
        surface.blit(instr_text, (SCREEN_WIDTH//2 - instr_text.get_width()//2, 120))
        
        # Draw stats
        stats_font = pygame.font.Font(None, 32)
        score_text = stats_font.render(f"Score: {self.score}", True, (200, 255, 200))
        moves_text = stats_font.render(f"Moves: {self.moves}", True, (200, 200, 255))
        matches_text = stats_font.render(f"Matches: {self.matches_found}/{self.total_pairs}", 
                                        True, (255, 255, 200))
        errors_text = stats_font.render(f"Errors: {self.error_count}", True, (255, 200, 200))
        
        surface.blit(score_text, (20, 20))
        surface.blit(moves_text, (20, 60))
        surface.blit(matches_text, (SCREEN_WIDTH - 250, 20))
        surface.blit(errors_text, (SCREEN_WIDTH - 250, 60))
        
        # Draw timer
        elapsed_time = time.time() - self.start_time
        timer_text = stats_font.render(f"Time: {elapsed_time:.1f}s", True, (255, 200, 100))
        surface.blit(timer_text, (SCREEN_WIDTH//2 - timer_text.get_width()//2, 60))
        
        # Draw grid background
        grid_width = GRID_SIZE * (CARD_WIDTH + CARD_SPACING) - CARD_SPACING
        grid_height = GRID_SIZE * (CARD_HEIGHT + CARD_SPACING) - CARD_SPACING
        grid_rect = pygame.Rect(
            GRID_OFFSET_X - 10,
            GRID_OFFSET_Y - 10,
            grid_width + 20,
            grid_height + 20
        )
        pygame.draw.rect(surface, (40, 45, 65), grid_rect, border_radius=20)
        pygame.draw.rect(surface, (80, 90, 120), grid_rect, 2, border_radius=20)
        
        # Draw cards
        for card in self.cards:
            card.draw(surface)
        
        # Draw feedback
        if self.feedback_text and self.feedback_timer > 0:
            feedback_font = pygame.font.Font(None, 48)
            feedback = feedback_font.render(self.feedback_text, True, self.feedback_color)
            
            # Background
            bg_rect = pygame.Rect(
                SCREEN_WIDTH//2 - feedback.get_width()//2 - 20,
                GRID_OFFSET_Y + grid_height + 20,
                feedback.get_width() + 40,
                60
            )
            pygame.draw.rect(surface, (0, 0, 0, 180), bg_rect, border_radius=15)
            pygame.draw.rect(surface, (255, 255, 255, 50), bg_rect, 2, border_radius=15)
            
            surface.blit(feedback, (SCREEN_WIDTH//2 - feedback.get_width()//2,
                                  GRID_OFFSET_Y + grid_height + 40))
        
        # Draw progress indicator
        if self.matches_found > 0:
            progress = self.matches_found / self.total_pairs
            bar_width = 600
            bar_height = 20
            bar_x = SCREEN_WIDTH//2 - bar_width//2
            bar_y = SCREEN_HEIGHT - 60
            
            # Background
            pygame.draw.rect(surface, (40, 45, 70), 
                           (bar_x, bar_y, bar_width, bar_height), 
                           border_radius=10)
            
            # Progress
            if progress > 0:
                fill_width = int(bar_width * progress)
                for i in range(fill_width):
                    ratio = i / fill_width
                    r = int(100 + ratio * 155)
                    g = int(200 + ratio * 55)
                    b = 255
                    pygame.draw.line(surface, (r, g, b),
                                   (bar_x + i, bar_y + 2),
                                   (bar_x + i, bar_y + bar_height - 2))
            
            # Border
            pygame.draw.rect(surface, (100, 120, 180), 
                           (bar_x, bar_y, bar_width, bar_height), 
                           2, border_radius=10)
            
            # Progress text
            progress_text = stats_font.render(f"Progress: {int(progress * 100)}%", 
                                            True, TEXT_COLOR)
            surface.blit(progress_text, 
                        (SCREEN_WIDTH//2 - progress_text.get_width()//2,
                         bar_y - 30))
    
    def handle_click(self, x, y):
        if self.state != "PLAYING":
            return
        
        card = self.get_card_at_pos(x, y)
        if card and not card.is_flipped and not card.is_matched:
            # Record reaction time if this is first card of a pair
            current_time = time.time()
            if len(self.selected_cards) == 0 and self.last_click_time:
                reaction_time = (current_time - self.last_click_time) * 1000
                self.reaction_times.append(reaction_time)
            
            # Flip the card
            card.flip()
            self.selected_cards.append(card)
            
            # If two cards are selected, check for match
            if len(self.selected_cards) == 2:
                self.moves += 1
                self.last_click_time = current_time
                self.check_match()
            else:
                self.last_click_time = current_time
    
    def save_results(self):
        accuracy = (self.matches_found / self.moves * 100) if self.moves > 0 else 0
        avg_reaction_time = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
        
        data = {
            'user_id': self.user_id,
            'game_id': 'Match_Pairs',
            'cognitive_domain': 'Visual Memory',
            'attempt_no': self.attempt_no,
            'accuracy': round(accuracy, 2),
            'reaction_time_ms': round(avg_reaction_time, 2),
            'completion_time_sec': round(self.completion_time, 2),
            'error_count': self.error_count,
            'score': self.score,
            'session_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        file_exists = os.path.exists('score.csv')
        
        with open('score.csv', 'a', newline='') as csvfile:
            fieldnames = [
                'user_id', 'game_id', 'cognitive_domain', 'attempt_no',
                'accuracy', 'reaction_time_ms', 'completion_time_sec',
                'error_count', 'score', 'session_date'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            if not file_exists:
                writer.writeheader()
            
            writer.writerow(data)
        
        print(f"Results saved to score.csv for user {self.user_id}")
    
    def run(self):
        running = True
        clock = pygame.time.Clock()
        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Memory Match - Visual Memory Assessment")
        
        while running:
            # Update game state
            self.update()
            
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE and self.state == "GAME_OVER":
                        # Restart game
                        self.__init__()
                        self.attempt_no += 1
                        self.start_time = time.time()
                    elif event.key == pygame.K_r:  # Cheat key for testing
                        if pygame.key.get_mods() & pygame.KMOD_CTRL:
                            # Show all cards (for testing)
                            for card in self.cards:
                                if not card.is_matched:
                                    card.flip()
                
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        mouse_pos = pygame.mouse.get_pos()
                        self.handle_click(mouse_pos[0], mouse_pos[1])
            
            # Draw everything
            self.draw(screen)
            
            # Draw game over screen
            if self.state == "GAME_OVER":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 200))
                screen.blit(overlay, (0, 0))
                
                game_over_font = pygame.font.Font(None, 72)
                game_over = game_over_font.render("GAME COMPLETE!", True, TITLE_COLOR)
                screen.blit(game_over, (SCREEN_WIDTH//2 - game_over.get_width()//2, 150))
                
                stats_font = pygame.font.Font(None, 36)
                
                accuracy = (self.matches_found / self.moves * 100) if self.moves > 0 else 0
                avg_rt = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
                
                stats = [
                    f"Final Score: {self.score}",
                    f"Accuracy: {accuracy:.1f}%",
                    f"Matches Found: {self.matches_found}/{self.total_pairs}",
                    f"Moves: {self.moves}",
                    f"Errors: {self.error_count}",
                    f"Avg Reaction Time: {avg_rt:.0f}ms" if self.reaction_times else "Avg Reaction Time: N/A",
                    f"Completion Time: {self.completion_time:.1f}s"
                ]
                
                for i, stat in enumerate(stats):
                    stat_text = stats_font.render(stat, True, TEXT_COLOR)
                    screen.blit(stat_text, (SCREEN_WIDTH//2 - stat_text.get_width()//2, 
                                          250 + i * 45))
                
                restart_text = stats_font.render("Press SPACE to play again or ESC to quit", 
                                               True, (255, 255, 150))
                screen.blit(restart_text, (SCREEN_WIDTH//2 - restart_text.get_width()//2, 
                                         600))
            
            pygame.display.flip()
            clock.tick(60)
        
        pygame.quit()

# Run the game
if __name__ == "__main__":
    game = MatchPairsGame()
    game.run()
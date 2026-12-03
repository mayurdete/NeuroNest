import pygame
import random
import time
import csv
import os
import math
from datetime import datetime
from pygame import gfxdraw

# Initialize Pygame
pygame.init()
pygame.font.init()

# Constants
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
CARD_WIDTH = 120
CARD_HEIGHT = 160
CARD_RADIUS = 15
BIN_WIDTH = 180
BIN_HEIGHT = 200
BIN_RADIUS = 20
ANIMATION_SPEED = 0.1

# Colors
BACKGROUND = (25, 30, 45)
TITLE_COLOR = (255, 215, 100)
TEXT_COLOR = (230, 230, 255)
RULE_COLOR = (180, 255, 180)
FEEDBACK_COLOR_CORRECT = (100, 255, 150)
FEEDBACK_COLOR_WRONG = (255, 100, 120)

# Card colors and shapes
CARD_COLORS = [
    (255, 89, 94),    # Red
    (138, 201, 38),   # Green
    (25, 130, 196),   # Blue
    (255, 202, 58),   # Yellow
]

SHAPES = ["circle", "square", "triangle", "diamond"]

class Particle:
    def __init__(self, x, y, color, shape="circle"):
        self.x = x
        self.y = y
        self.color = color
        self.shape = shape
        self.size = random.randint(4, 10)
        self.speed_x = random.uniform(-3, 3)
        self.speed_y = random.uniform(-3, 3)
        self.life = 100
        self.rotation = random.uniform(0, 360)
        self.rotation_speed = random.uniform(-5, 5)
    
    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.life -= 2
        self.size = max(0, self.size - 0.08)
        self.rotation += self.rotation_speed
        return self.life > 0
    
    def draw(self, surface):
        alpha = int(self.life * 2.55)
        color_with_alpha = (*self.color[:3], alpha)
        
        if self.shape == "circle":
            pygame.gfxdraw.filled_circle(surface, int(self.x), int(self.y), 
                                       int(self.size), color_with_alpha)
            pygame.gfxdraw.aacircle(surface, int(self.x), int(self.y), 
                                  int(self.size), color_with_alpha)
        elif self.shape == "square":
            rect = pygame.Rect(self.x - self.size, self.y - self.size,
                             self.size * 2, self.size * 2)
            temp_surface = pygame.Surface((self.size * 2, self.size * 2), 
                                        pygame.SRCALPHA)
            pygame.draw.rect(temp_surface, color_with_alpha, 
                           (0, 0, self.size * 2, self.size * 2))
            rotated = pygame.transform.rotate(temp_surface, self.rotation)
            surface.blit(rotated, (self.x - rotated.get_width() // 2,
                                 self.y - rotated.get_height() // 2))
        elif self.shape == "triangle":
            points = [
                (self.x, self.y - self.size),
                (self.x - self.size, self.y + self.size),
                (self.x + self.size, self.y + self.size)
            ]
            rotated_points = []
            for px, py in points:
                dx = px - self.x
                dy = py - self.y
                rad = math.radians(self.rotation)
                new_x = self.x + dx * math.cos(rad) - dy * math.sin(rad)
                new_y = self.y + dx * math.sin(rad) + dy * math.cos(rad)
                rotated_points.append((new_x, new_y))
            
            temp_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), 
                                        pygame.SRCALPHA)
            pygame.draw.polygon(temp_surface, color_with_alpha, rotated_points)
            surface.blit(temp_surface, (0, 0))

class FloatingCard:
    def __init__(self, x, y, color, shape):
        self.original_x = x
        self.original_y = y
        self.x = x
        self.y = y
        self.color = color
        self.shape = shape
        self.target_x = x
        self.target_y = y
        self.anim_progress = 1.0
        self.is_dragging = False
        self.float_offset = 0
        self.float_speed = random.uniform(0.02, 0.05)
        self.particles = []
        self.glow_alpha = 0
    
    def update(self):
        # Floating animation
        self.float_offset = math.sin(pygame.time.get_ticks() * self.float_speed) * 3
        
        # Smooth movement to target
        if self.anim_progress < 1.0:
            self.anim_progress += ANIMATION_SPEED
            ease = 1 - (1 - self.anim_progress) ** 2
            self.x = self.original_x + (self.target_x - self.original_x) * ease
            self.y = self.original_y + (self.target_y - self.original_y) * ease
        else:
            self.original_x = self.x
            self.original_y = self.y
        
        # Update particles
        self.particles = [p for p in self.particles if p.update()]
        
        # Update glow
        if self.glow_alpha > 0:
            self.glow_alpha = max(0, self.glow_alpha - 5)
    
    def move_to(self, x, y, animate=True):
        self.target_x = x
        self.target_y = y
        if animate:
            self.anim_progress = 0.0
        else:
            self.x = x
            self.y = y
            self.original_x = x
            self.original_y = y
    
    def create_particles(self, count=10):
        for _ in range(count):
            self.particles.append(Particle(
                self.x + random.randint(-CARD_WIDTH//3, CARD_WIDTH//3),
                self.y + random.randint(-CARD_HEIGHT//3, CARD_HEIGHT//3),
                self.color,
                self.shape
            ))
    
    def draw(self, surface):
        current_y = self.y + self.float_offset
        
        # Draw glow if active
        if self.glow_alpha > 0:
            glow_size = CARD_WIDTH + 30
            glow_rect = pygame.Rect(
                self.x - glow_size // 2,
                current_y - glow_size // 2,
                glow_size,
                glow_size
            )
            for i in range(3, 0, -1):
                alpha = self.glow_alpha // i
                glow_color = (*self.color[:3], alpha)
                temp_surface = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
                pygame.draw.rect(temp_surface, glow_color, 
                               (0, 0, glow_size, glow_size),
                               border_radius=CARD_RADIUS + 5)
                surface.blit(temp_surface, glow_rect)
        
        # Draw card shadow
        shadow_rect = pygame.Rect(
            self.x - CARD_WIDTH // 2 + 4,
            current_y - CARD_HEIGHT // 2 + 6,
            CARD_WIDTH,
            CARD_HEIGHT
        )
        pygame.draw.rect(surface, (0, 0, 0, 100), shadow_rect, 
                        border_radius=CARD_RADIUS)
        
        # Draw card background
        card_rect = pygame.Rect(
            self.x - CARD_WIDTH // 2,
            current_y - CARD_HEIGHT // 2,
            CARD_WIDTH,
            CARD_HEIGHT
        )
        
        # Gradient background
        for i in range(CARD_HEIGHT):
            ratio = i / CARD_HEIGHT
            shade = int(40 + ratio * 40)
            color = (shade, shade + 10, shade + 20)
            pygame.draw.line(surface, color, 
                           (card_rect.left, card_rect.top + i),
                           (card_rect.right, card_rect.top + i))
        
        # Card border
        pygame.draw.rect(surface, (200, 200, 220), card_rect, 
                        2, border_radius=CARD_RADIUS)
        
        # Draw shape
        shape_size = 50
        shape_color = self.color
        
        if self.shape == "circle":
            pygame.draw.circle(surface, shape_color, 
                             (int(self.x), int(current_y)), 
                             shape_size // 2)
            pygame.draw.circle(surface, (255, 255, 255, 150), 
                             (int(self.x), int(current_y)), 
                             shape_size // 2, 2)
        
        elif self.shape == "square":
            square_rect = pygame.Rect(
                self.x - shape_size // 2,
                current_y - shape_size // 2,
                shape_size,
                shape_size
            )
            pygame.draw.rect(surface, shape_color, square_rect)
            pygame.draw.rect(surface, (255, 255, 255, 150), square_rect, 2)
        
        elif self.shape == "triangle":
            points = [
                (self.x, current_y - shape_size // 2),
                (self.x - shape_size // 2, current_y + shape_size // 2),
                (self.x + shape_size // 2, current_y + shape_size // 2)
            ]
            pygame.draw.polygon(surface, shape_color, points)
            pygame.draw.polygon(surface, (255, 255, 255, 150), points, 2)
        
        elif self.shape == "diamond":
            points = [
                (self.x, current_y - shape_size // 2),
                (self.x + shape_size // 2, current_y),
                (self.x, current_y + shape_size // 2),
                (self.x - shape_size // 2, current_y)
            ]
            pygame.draw.polygon(surface, shape_color, points)
            pygame.draw.polygon(surface, (255, 255, 255, 150), points, 2)
        
        # Draw particles
        for particle in self.particles:
            particle.draw(surface)
        
        return card_rect

class SortingBin:
    def __init__(self, x, y, label):
        self.x = x
        self.y = y
        self.label = label
        self.cards = []
        self.highlight = False
        self.highlight_alpha = 0
        self.pulse = 0
    
    def update(self):
        self.pulse = (self.pulse + 0.05) % (2 * math.pi)
        
        if self.highlight:
            self.highlight_alpha = min(255, self.highlight_alpha + 10)
        else:
            self.highlight_alpha = max(0, self.highlight_alpha - 10)
    
    def draw(self, surface):
        # Draw bin shadow
        shadow_rect = pygame.Rect(
            self.x - BIN_WIDTH // 2 + 5,
            self.y - BIN_HEIGHT // 2 + 8,
            BIN_WIDTH,
            BIN_HEIGHT
        )
        pygame.draw.rect(surface, (0, 0, 0, 80), shadow_rect, 
                        border_radius=BIN_RADIUS)
        
        # Draw bin background
        bin_rect = pygame.Rect(
            self.x - BIN_WIDTH // 2,
            self.y - BIN_HEIGHT // 2,
            BIN_WIDTH,
            BIN_HEIGHT
        )
        
        # Bin color with slight gradient
        for i in range(BIN_HEIGHT):
            ratio = i / BIN_HEIGHT
            base_color = (60, 65, 85)
            r = int(base_color[0] + ratio * 20)
            g = int(base_color[1] + ratio * 20)
            b = int(base_color[2] + ratio * 20)
            pygame.draw.line(surface, (r, g, b),
                           (bin_rect.left, bin_rect.top + i),
                           (bin_rect.right, bin_rect.top + i))
        
        # Highlight effect
        if self.highlight_alpha > 0:
            pulse_factor = 1 + 0.1 * abs(math.sin(self.pulse))
            highlight_size = int(BIN_WIDTH * 1.1 * pulse_factor)
            highlight_rect = pygame.Rect(
                self.x - highlight_size // 2,
                self.y - highlight_size // 2,
                highlight_size,
                highlight_size
            )
            highlight_color = (100, 200, 255, self.highlight_alpha)
            temp_surface = pygame.Surface((highlight_size, highlight_size), 
                                        pygame.SRCALPHA)
            pygame.draw.rect(temp_surface, highlight_color,
                           (0, 0, highlight_size, highlight_size),
                           border_radius=BIN_RADIUS + 5)
            surface.blit(temp_surface, highlight_rect)
        
        # Bin border
        border_color = (150, 160, 200) if self.highlight else (100, 110, 140)
        pygame.draw.rect(surface, border_color, bin_rect, 
                        3, border_radius=BIN_RADIUS)
        
        # Bin label
        font = pygame.font.Font(None, 32)
        label_text = font.render(self.label, True, TEXT_COLOR)
        surface.blit(label_text, 
                    (self.x - label_text.get_width() // 2,
                     self.y + BIN_HEIGHT // 2 + 15))
        
        return bin_rect

class CardSorterGame:
    def __init__(self):
        self.rules = ["COLOR", "SHAPE"]
        self.current_rule = 0  # 0 = color, 1 = shape
        self.score = 0
        self.level = 1
        self.correct_count = 0
        self.error_count = 0
        self.reaction_times = []
        self.cards = []
        self.bins = []
        self.dragging_card = None
        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.state = "PLAYING"  # PLAYING, FEEDBACK, LEVEL_COMPLETE, GAME_OVER
        self.feedback_timer = 0
        self.feedback_text = ""
        self.feedback_color = (255, 255, 255)
        self.start_time = time.time()
        self.completion_time = 0
        self.user_id = self.get_user_id()
        self.attempt_no = 1
        self.cards_sorted = 0
        self.total_cards = 8
        self.initialize_game()
    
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
    
    def initialize_game(self):
        # Create bins
        bin_spacing = SCREEN_WIDTH // 4
        self.bins = [
            SortingBin(bin_spacing, SCREEN_HEIGHT - 150, "Red / Circle"),
            SortingBin(bin_spacing * 2, SCREEN_HEIGHT - 150, "Green / Square"),
            SortingBin(bin_spacing * 3, SCREEN_HEIGHT - 150, "Blue / Triangle"),
        ]
        
        # Create cards
        self.cards = []
        card_start_x = SCREEN_WIDTH // 2 - (self.total_cards * (CARD_WIDTH + 20)) // 2 + CARD_WIDTH // 2
        
        for i in range(self.total_cards):
            color = random.choice(CARD_COLORS)
            shape = random.choice(SHAPES)
            card = FloatingCard(
                card_start_x + i * (CARD_WIDTH + 20),
                150,
                color,
                shape
            )
            self.cards.append(card)
        
        # Set initial rule
        self.update_rule_display()
    
    def update_rule_display(self):
        if self.current_rule == 0:
            rule_text = "Current Rule: Sort by COLOR"
            for i, bin in enumerate(self.bins):
                if i == 0:
                    bin.label = "RED Cards"
                elif i == 1:
                    bin.label = "GREEN Cards"
                elif i == 2:
                    bin.label = "BLUE Cards"
        else:
            rule_text = "Current Rule: Sort by SHAPE"
            for i, bin in enumerate(self.bins):
                if i == 0:
                    bin.label = "CIRCLE Cards"
                elif i == 1:
                    bin.label = "SQUARE Cards"
                elif i == 2:
                    bin.label = "TRIANGLE Cards"
        return rule_text
    
    def check_card_bin_match(self, card, bin_index):
        if self.current_rule == 0:  # Sort by color
            if bin_index == 0:  # Red bin
                return card.color == CARD_COLORS[0]
            elif bin_index == 1:  # Green bin
                return card.color == CARD_COLORS[1]
            elif bin_index == 2:  # Blue bin
                return card.color == CARD_COLORS[2]
        else:  # Sort by shape
            if bin_index == 0:  # Circle bin
                return card.shape == SHAPES[0]
            elif bin_index == 1:  # Square bin
                return card.shape == SHAPES[1]
            elif bin_index == 2:  # Triangle bin
                return card.shape == SHAPES[2]
        return False
    
    def draw(self, surface):
        # Draw background
        surface.fill(BACKGROUND)
        
        # Draw decorative elements
        for i in range(20):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            size = random.randint(1, 2)
            alpha = random.randint(50, 150)
            color = (100 + random.randint(0, 100), 
                   100 + random.randint(0, 100), 
                   150 + random.randint(0, 100), alpha)
            pygame.draw.circle(surface, color, (x, y), size)
        
        # Draw title
        title_font = pygame.font.Font(None, 60)
        title = title_font.render("CARD SORTER", True, TITLE_COLOR)
        shadow = title_font.render("CARD SORTER", True, (100, 80, 30, 150))
        surface.blit(shadow, (SCREEN_WIDTH//2 - title.get_width()//2 + 3, 23))
        surface.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 20))
        
        # Draw rule
        rule_font = pygame.font.Font(None, 36)
        rule_text = self.update_rule_display()
        rule_display = rule_font.render(rule_text, True, RULE_COLOR)
        surface.blit(rule_display, (SCREEN_WIDTH//2 - rule_display.get_width()//2, 90))
        
        # Draw score and level
        info_font = pygame.font.Font(None, 32)
        score_text = info_font.render(f"Score: {self.score}", True, (200, 255, 200))
        level_text = info_font.render(f"Level: {self.level}", True, (200, 200, 255))
        sorted_text = info_font.render(f"Sorted: {self.cards_sorted}/{self.total_cards}", 
                                      True, (255, 255, 200))
        
        surface.blit(score_text, (20, 20))
        surface.blit(level_text, (20, 60))
        surface.blit(sorted_text, (SCREEN_WIDTH - 200, 20))
        
        # Draw bins
        for bin in self.bins:
            bin.update()
            bin.draw(surface)
        
        # Draw cards
        for card in self.cards:
            card.update()
            card.draw(surface)
        
        # Draw feedback
        if self.feedback_text:
            feedback_font = pygame.font.Font(None, 48)
            feedback = feedback_font.render(self.feedback_text, True, self.feedback_color)
            
            # Background for feedback
            bg_rect = pygame.Rect(
                SCREEN_WIDTH//2 - feedback.get_width()//2 - 20,
                SCREEN_HEIGHT//2 - 40,
                feedback.get_width() + 40,
                80
            )
            pygame.draw.rect(surface, (0, 0, 0, 180), bg_rect, border_radius=20)
            pygame.draw.rect(surface, (255, 255, 255, 50), bg_rect, 2, border_radius=20)
            
            surface.blit(feedback, (SCREEN_WIDTH//2 - feedback.get_width()//2, 
                                  SCREEN_HEIGHT//2 - 20))
        
        # Draw progress bar
        if self.state == "PLAYING":
            progress = self.cards_sorted / self.total_cards
            bar_width = 600
            bar_height = 20
            bar_x = SCREEN_WIDTH//2 - bar_width//2
            bar_y = SCREEN_HEIGHT - 40
            
            # Background
            pygame.draw.rect(surface, (50, 50, 70), 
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
            pygame.draw.rect(surface, (100, 100, 150), 
                           (bar_x, bar_y, bar_width, bar_height), 
                           2, border_radius=10)
            
            # Progress text
            progress_text = info_font.render(f"{int(progress * 100)}% Complete", 
                                           True, TEXT_COLOR)
            surface.blit(progress_text, 
                        (SCREEN_WIDTH//2 - progress_text.get_width()//2,
                         bar_y - 30))
    
    def show_feedback(self, text, color, duration=60):
        self.feedback_text = text
        self.feedback_color = color
        self.feedback_timer = duration
        self.state = "FEEDBACK"
    
    def save_results(self):
        accuracy = self.correct_count / (self.correct_count + self.error_count) * 100 if (self.correct_count + self.error_count) > 0 else 0
        avg_reaction_time = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
        
        data = {
            'user_id': self.user_id,
            'game_id': 'Card_Sorter',
            'cognitive_domain': 'Executive Function',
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
    
    def next_level(self):
        self.level += 1
        self.cards_sorted = 0
        self.total_cards = min(12, 8 + self.level * 2)  # Increase cards each level
        
        # Randomly change rule
        self.current_rule = random.randint(0, 1)
        
        # Clear and recreate cards
        self.cards = []
        card_start_x = SCREEN_WIDTH // 2 - (self.total_cards * (CARD_WIDTH + 20)) // 2 + CARD_WIDTH // 2
        
        for i in range(self.total_cards):
            color = random.choice(CARD_COLORS)
            shape = random.choice(SHAPES)
            card = FloatingCard(
                card_start_x + i * (CARD_WIDTH + 20),
                150,
                color,
                shape
            )
            self.cards.append(card)
        
        self.state = "PLAYING"
    
    def run(self):
        running = True
        clock = pygame.time.Clock()
        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Card Sorter - Cognitive Assessment")
        
        last_click_time = time.time()
        
        while running:
            current_time = pygame.time.get_ticks()
            mouse_pos = pygame.mouse.get_pos()
            
            # Update game state
            if self.state == "FEEDBACK":
                self.feedback_timer -= 1
                if self.feedback_timer <= 0:
                    self.feedback_text = ""
                    if self.cards_sorted >= self.total_cards:
                        if self.level >= 3:  # Game ends after 3 levels
                            self.completion_time = time.time() - self.start_time
                            self.save_results()
                            self.state = "GAME_OVER"
                        else:
                            self.next_level()
                    else:
                        self.state = "PLAYING"
            
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r and self.state == "GAME_OVER":
                        self.__init__()  # Restart game
                        self.attempt_no += 1
                        self.start_time = time.time()
                
                elif event.type == pygame.MOUSEBUTTONDOWN and self.state == "PLAYING":
                    # Check if clicked on a card
                    for card in self.cards:
                        card_rect = pygame.Rect(
                            card.x - CARD_WIDTH // 2,
                            card.y + card.float_offset - CARD_HEIGHT // 2,
                            CARD_WIDTH,
                            CARD_HEIGHT
                        )
                        
                        if card_rect.collidepoint(mouse_pos):
                            self.dragging_card = card
                            self.drag_offset_x = card.x - mouse_pos[0]
                            self.drag_offset_y = card.y - mouse_pos[1]
                            card.glow_alpha = 150
                            last_click_time = time.time()
                            break
                
                elif event.type == pygame.MOUSEBUTTONUP and self.dragging_card:
                    card_dropped = False
                    
                    # Check if dropped on a bin
                    for i, bin in enumerate(self.bins):
                        bin_rect = pygame.Rect(
                            bin.x - BIN_WIDTH // 2,
                            bin.y - BIN_HEIGHT // 2,
                            BIN_WIDTH,
                            BIN_HEIGHT
                        )
                        
                        if bin_rect.collidepoint(mouse_pos):
                            # Calculate reaction time
                            reaction_time = (time.time() - last_click_time) * 1000
                            self.reaction_times.append(reaction_time)
                            
                            # Check if correct
                            is_correct = self.check_card_bin_match(self.dragging_card, i)
                            
                            if is_correct:
                                self.correct_count += 1
                                self.cards_sorted += 1
                                self.score += 100 * self.level
                                self.show_feedback("CORRECT!", FEEDBACK_COLOR_CORRECT, 30)
                                
                                # Animate card into bin
                                self.dragging_card.move_to(bin.x, bin.y)
                                self.dragging_card.create_particles(15)
                                
                                # Remove card from play
                                self.cards.remove(self.dragging_card)
                            else:
                                self.error_count += 1
                                self.show_feedback("WRONG! Try again", FEEDBACK_COLOR_WRONG, 30)
                                
                                # Return card to position with shake effect
                                self.dragging_card.move_to(self.dragging_card.original_x, 
                                                          self.dragging_card.original_y)
                            
                            card_dropped = True
                            break
                    
                    if not card_dropped:
                        # Return card to original position
                        self.dragging_card.move_to(self.dragging_card.original_x, 
                                                  self.dragging_card.original_y)
                    
                    self.dragging_card = None
            
            # Update dragging
            if self.dragging_card:
                self.dragging_card.x = mouse_pos[0] + self.drag_offset_x
                self.dragging_card.y = mouse_pos[1] + self.drag_offset_y
                self.dragging_card.float_offset = 0
                
                # Highlight bins
                for i, bin in enumerate(self.bins):
                    bin_rect = pygame.Rect(
                        bin.x - BIN_WIDTH // 2,
                        bin.y - BIN_HEIGHT // 2,
                        BIN_WIDTH,
                        BIN_HEIGHT
                    )
                    bin.highlight = bin_rect.collidepoint(mouse_pos)
            
            # Draw everything
            self.draw(screen)
            
            # Draw game over screen
            if self.state == "GAME_OVER":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 200))
                screen.blit(overlay, (0, 0))
                
                game_over_font = pygame.font.Font(None, 72)
                game_over = game_over_font.render("GAME COMPLETE", True, TITLE_COLOR)
                screen.blit(game_over, (SCREEN_WIDTH//2 - game_over.get_width()//2, 150))
                
                stats_font = pygame.font.Font(None, 36)
                stats = [
                    f"Final Score: {self.score}",
                    f"Levels Completed: {self.level}",
                    f"Accuracy: {self.correct_count/(self.correct_count+self.error_count)*100:.1f}%",
                    f"Errors: {self.error_count}",
                    f"Avg Reaction Time: {sum(self.reaction_times)/len(self.reaction_times):.0f}ms" if self.reaction_times else "Avg Reaction Time: N/A",
                    f"Total Time: {self.completion_time:.1f}s"
                ]
                
                for i, stat in enumerate(stats):
                    stat_text = stats_font.render(stat, True, TEXT_COLOR)
                    screen.blit(stat_text, (SCREEN_WIDTH//2 - stat_text.get_width()//2, 
                                          250 + i * 45))
                
                restart_text = stats_font.render("Press R to restart or ESC to quit", 
                                               True, (255, 255, 150))
                screen.blit(restart_text, (SCREEN_WIDTH//2 - restart_text.get_width()//2, 
                                         550))
            
            pygame.display.flip()
            clock.tick(60)
        
        pygame.quit()

# Run the game
if __name__ == "__main__":
    game = CardSorterGame()
    game.run()
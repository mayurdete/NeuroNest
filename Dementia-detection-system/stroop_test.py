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
SCREEN_HEIGHT = 830
CENTER_X = SCREEN_WIDTH // 2
CENTER_Y = SCREEN_HEIGHT // 2

# Colors
BACKGROUND = (25, 30, 45)
TITLE_COLOR = (180, 220, 255)
TEXT_COLOR = (230, 230, 255)
BUTTON_COLOR = (70, 120, 200)
BUTTON_HOVER_COLOR = (90, 150, 230)
CORRECT_COLOR = (100, 255, 150)
WRONG_COLOR = (255, 100, 120)
HIGHLIGHT_COLOR = (255, 255, 200)

# Stroop colors - words and their possible ink colors
STROOP_WORDS = ["RED", "GREEN", "BLUE", "YELLOW"]
STROOP_COLORS = {
    "RED": (255, 89, 94),
    "GREEN": (138, 201, 38),
    "BLUE": (25, 130, 196),
    "YELLOW": (255, 202, 58)
}

# Neutral colors for buttons
NEUTRAL_COLORS = {
    "RED": (150, 60, 70),
    "GREEN": (60, 150, 80),
    "BLUE": (60, 90, 150),
    "YELLOW": (180, 150, 60)
}

class Particle:
    def __init__(self, x, y, color, text=None):
        self.x = x
        self.y = y
        self.color = color
        self.text = text
        self.size = random.randint(4, 10)
        self.speed_x = random.uniform(-2, 2)
        self.speed_y = random.uniform(-2, 2)
        self.life = 100
        self.rotation = random.uniform(0, 360)
        self.rotation_speed = random.uniform(-3, 3)
        self.glow_alpha = 255
    
    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.life -= 2
        self.size = max(0, self.size - 0.06)
        self.rotation += self.rotation_speed
        self.glow_alpha = max(0, self.glow_alpha - 5)
        return self.life > 0
    
    def draw(self, surface):
        alpha = int(self.life * 2.55)
        
        if self.text:
            # Text particle
            font = pygame.font.Font(None, int(self.size * 3))
            text_surf = font.render(self.text, True, (*self.color[:3], alpha))
            text_rect = text_surf.get_rect(center=(int(self.x), int(self.y)))
            
            temp_surface = pygame.Surface((text_rect.width, text_rect.height), pygame.SRCALPHA)
            temp_surface.blit(text_surf, (0, 0))
            
            if self.rotation != 0:
                temp_surface = pygame.transform.rotate(temp_surface, self.rotation)
            
            surface.blit(temp_surface, (int(self.x - temp_surface.get_width()//2),
                                      int(self.y - temp_surface.get_height()//2)))
        else:
            # Glow particle
            for i in range(3, 0, -1):
                glow_size = int(self.size * (1 + i * 0.3))
                glow_alpha = alpha // (i * 2)
                color_with_alpha = (*self.color[:3], glow_alpha)
                pygame.gfxdraw.filled_circle(surface, int(self.x), int(self.y), 
                                           glow_size, color_with_alpha)
            
            color_with_alpha = (*self.color[:3], alpha)
            pygame.gfxdraw.filled_circle(surface, int(self.x), int(self.y), 
                                       int(self.size), color_with_alpha)
            pygame.gfxdraw.aacircle(surface, int(self.x), int(self.y), 
                                  int(self.size), color_with_alpha)

class StroopWord:
    def __init__(self, word, ink_color, x, y, size=120, is_congruent=False):
        self.word = word
        self.ink_color = ink_color
        self.x = x
        self.y = y
        self.size = size
        self.current_size = size * 0.3
        self.target_size = size
        self.reveal_progress = 0
        self.reveal_speed = 0.1
        self.particles = []
        self.pulse = 0
        self.pulse_speed = 0.08
        self.glow_alpha = 0
        self.is_congruent = is_congruent
        self.is_incongruent = not self.is_congruent
        self.has_been_shown = False
    
    def update(self):
        self.pulse += self.pulse_speed
        
        # Entrance animation
        if self.reveal_progress < 1.0:
            self.reveal_progress = min(1.0, self.reveal_progress + self.reveal_speed)
            ease = 1 - (1 - self.reveal_progress) ** 3
            self.current_size = self.size * 0.3 + (self.size * 0.7) * ease
        
        # Update glow
        if self.glow_alpha > 0:
            self.glow_alpha = max(0, self.glow_alpha - 4)
        
        # Update particles
        self.particles = [p for p in self.particles if p.update()]
    
    def show(self):
        self.has_been_shown = True
        self.reveal_progress = 0
        self.glow_alpha = 150
        self.create_entrance_particles()
    
    def create_entrance_particles(self):
        for _ in range(20):
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(30, 80)
            self.particles.append(Particle(
                self.x + distance * math.cos(angle),
                self.y + distance * math.sin(angle),
                self.ink_color,
                self.word if random.random() > 0.7 else None
            ))
    
    def create_feedback_particles(self, is_correct):
        color = CORRECT_COLOR if is_correct else WRONG_COLOR
        for _ in range(25):
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(20, 60)
            self.particles.append(Particle(
                self.x + distance * math.cos(angle),
                self.y + distance * math.sin(angle),
                color
            ))
    
    def draw(self, surface):
        # Draw glow effect
        if self.glow_alpha > 0:
            pulse_factor = 1 + 0.15 * abs(math.sin(self.pulse * 2))
            glow_size = int(self.current_size * 2.5 * pulse_factor)
            
            for i in range(3, 0, -1):
                alpha = self.glow_alpha // i
                glow_color = (*self.ink_color[:3], alpha)
                temp_surface = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
                pygame.draw.circle(temp_surface, glow_color, 
                                 (glow_size, glow_size), glow_size)
                surface.blit(temp_surface, (self.x - glow_size, self.y - glow_size))
        
        # Draw word background
        word_rect = pygame.Rect(
            int(self.x - self.current_size // 2),
            int(self.y - self.current_size // 2),
            int(self.current_size),
            int(self.current_size)
        )
        
        # Background gradient
        bg_color = (40, 45, 70)
        for i in range(int(self.current_size)):
            ratio = i / self.current_size
            r = int(bg_color[0] * 0.3 + ratio * bg_color[0] * 0.7)
            g = int(bg_color[1] * 0.3 + ratio * bg_color[1] * 0.7)
            b = int(bg_color[2] * 0.3 + ratio * bg_color[2] * 0.7)
            pygame.draw.line(surface, (r, g, b),
                           (word_rect.left, word_rect.top + i),
                           (word_rect.right, word_rect.top + i))
        
        # Draw border with pulse effect
        border_color = (255, 255, 255, 180) if self.has_been_shown else (150, 160, 200)
        border_width = 4 if self.has_been_shown else 2
        
        if self.has_been_shown:
            pulse_factor = 1 + 0.1 * abs(math.sin(self.pulse * 3))
            border_width = int(border_width * pulse_factor)
        
        pygame.draw.rect(surface, border_color, word_rect, 
                        border_width, border_radius=int(self.current_size // 4))
        
        # Draw word with ink color
        font_size = int(self.current_size * 0.5)
        font = pygame.font.Font(None, font_size)
        
        # Text shadow for depth
        shadow = font.render(self.word, True, (0, 0, 0, 120))
        shadow_rect = shadow.get_rect(center=(self.x + 2, self.y + 2))
        surface.blit(shadow, shadow_rect)
        
        # Main text
        word_text = font.render(self.word, True, self.ink_color)
        text_rect = word_text.get_rect(center=(self.x, self.y))
        surface.blit(word_text, text_rect)
        
        # Draw particles
        for particle in self.particles:
            particle.draw(surface)
        
        return word_rect

class ColorButton:
    def __init__(self, color_name, color_value, x, y, size=100):
        self.color_name = color_name
        self.color_value = color_value
        self.neutral_color = NEUTRAL_COLORS[color_name]
        self.x = x
        self.y = y
        self.size = size
        self.is_hovered = False
        self.is_selected = False
        self.pulse = 0
        self.pulse_speed = 0.05
        self.particles = []
    
    def update(self, mouse_pos):
        # Calculate distance from center
        dx = mouse_pos[0] - self.x
        dy = mouse_pos[1] - self.y
        distance = math.sqrt(dx*dx + dy*dy)
        
        self.is_hovered = distance < self.size
        self.pulse += self.pulse_speed
        
        # Update particles
        self.particles = [p for p in self.particles if p.update()]
    
    def select(self):
        self.is_selected = True
        self.create_selection_particles()
    
    def deselect(self):
        self.is_selected = False
    
    def create_selection_particles(self):
        for _ in range(15):
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(self.size * 0.3, self.size * 0.8)
            self.particles.append(Particle(
                self.x + distance * math.cos(angle),
                self.y + distance * math.sin(angle),
                self.color_value
            ))
    
    def draw(self, surface):
        # Draw glow effect if hovered or selected
        if self.is_hovered or self.is_selected:
            glow_alpha = 150 if self.is_hovered else 200
            pulse_factor = 1 + 0.1 * abs(math.sin(self.pulse * 2))
            glow_size = int(self.size * 1.5 * pulse_factor)
            
            for i in range(3, 0, -1):
                alpha = glow_alpha // i
                glow_color = (*self.color_value[:3], alpha)
                temp_surface = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
                pygame.draw.circle(temp_surface, glow_color, 
                                 (glow_size, glow_size), glow_size)
                surface.blit(temp_surface, (self.x - glow_size, self.y - glow_size))
        
        # Draw button shadow
        shadow_offset = 6 if self.is_selected else 4
        shadow_rect = pygame.Rect(
            self.x - self.size//2 + shadow_offset,
            self.y - self.size//2 + shadow_offset,
            self.size,
            self.size
        )
        pygame.draw.rect(surface, (0, 0, 0, 80), shadow_rect, 
                        border_radius=self.size//2)
        
        # Draw button with gradient
        button_color = self.color_value if self.is_selected else self.neutral_color
        
        # Outer ring
        pygame.draw.circle(surface, button_color, 
                         (self.x, self.y), self.size//2)
        
        # Inner circle with gradient
        inner_size = int(self.size * 0.8)
        for i in range(inner_size):
            ratio = i / inner_size
            r = int(button_color[0] * (0.3 + ratio * 0.7))
            g = int(button_color[1] * (0.3 + ratio * 0.7))
            b = int(button_color[2] * (0.3 + ratio * 0.7))
            radius = inner_size//2 - i
            if radius > 0:
                pygame.draw.circle(surface, (r, g, b), 
                                 (self.x, self.y), radius)
        
        # Draw border
        border_color = (255, 255, 200) if self.is_hovered else (200, 200, 220)
        border_width = 4 if self.is_selected else 3 if self.is_hovered else 2
        pygame.draw.circle(surface, border_color, 
                         (self.x, self.y), self.size//2, border_width)
        
        # Draw color name
        font_size = int(self.size * 0.3)
        font = pygame.font.Font(None, font_size)
        name_text = font.render(self.color_name, True, (255, 255, 255))
        
        # Text shadow
        shadow = font.render(self.color_name, True, (0, 0, 0, 100))
        surface.blit(shadow, (self.x - shadow.get_width()//2 + 1, 
                            self.y - shadow.get_height()//2 + 1))
        
        surface.blit(name_text, (self.x - name_text.get_width()//2,
                               self.y - name_text.get_height()//2))
        
        # Draw particles
        for particle in self.particles:
            particle.draw(surface)
        
        return pygame.Rect(self.x - self.size//2, self.y - self.size//2,
                         self.size, self.size)

class Button:
    def __init__(self, x, y, width, height, text, color=BUTTON_COLOR, hover_color=BUTTON_HOVER_COLOR):
        self.rect = pygame.Rect(x - width//2, y - height//2, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.current_color = color
        self.hovered = False
        self.clicked = False
        self.pulse = 0
    
    def update(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)
        self.current_color = self.hover_color if self.hovered else self.color
        self.pulse += 0.05
    
    def draw(self, surface):
        # Draw button shadow
        shadow_rect = pygame.Rect(self.rect.x + 3, self.rect.y + 5, 
                                self.rect.width, self.rect.height)
        pygame.draw.rect(surface, (0, 0, 0, 80), shadow_rect, border_radius=12)
        
        # Draw button with gradient
        for i in range(self.rect.height):
            ratio = i / self.rect.height
            r = int(self.current_color[0] * (0.7 + ratio * 0.3))
            g = int(self.current_color[1] * (0.7 + ratio * 0.3))
            b = int(self.current_color[2] * (0.7 + ratio * 0.3))
            pygame.draw.line(surface, (r, g, b),
                           (self.rect.left, self.rect.top + i),
                           (self.rect.right, self.rect.top + i))
        
        # Draw border with pulse if hovered
        border_color = (255, 255, 200) if self.hovered else (180, 200, 255)
        if self.hovered:
            pulse_factor = 1 + 0.1 * abs(math.sin(self.pulse))
            border_width = int(3 * pulse_factor)
        else:
            border_width = 2
        
        pygame.draw.rect(surface, border_color, self.rect, 
                        border_width, border_radius=12)
        
        # Draw text
        font = pygame.font.Font(None, 32)
        text_surf = font.render(self.text, True, (255, 255, 255))
        text_rect = text_surf.get_rect(center=self.rect.center)
        
        # Text shadow
        shadow = font.render(self.text, True, (0, 0, 0, 150))
        surface.blit(shadow, (text_rect.x + 2, text_rect.y + 2))
        surface.blit(text_surf, text_rect)
    
    def check_click(self, mouse_pos, mouse_clicked):
        if self.rect.collidepoint(mouse_pos) and mouse_clicked:
            self.clicked = True
            return True
        return False

class StroopTestGame:
    def __init__(self):
        self.state = "MENU"  # MENU, INSTRUCTIONS, PRACTICE, TEST, FEEDBACK, RESULTS
        self.phase = "CONGRUENT"  # CONGRUENT, INCONGRUENT, MIXED
        self.current_word = None
        self.current_trial = 0
        self.total_trials = 20
        self.correct_count = 0
        self.error_count = 0
        self.congruent_correct = 0
        self.incongruent_correct = 0
        self.congruent_errors = 0
        self.incongruent_errors = 0
        self.reaction_times = []
        self.congruent_rt = []
        self.incongruent_rt = []
        self.start_time = 0
        self.completion_time = 0
        self.score = 0
        self.user_id = self.get_user_id()
        self.attempt_no = 1
        self.feedback_timer = 0
        self.word_timer = 0
        self.max_word_time = 180  # 1.5 seconds to respond
        self.current_response = None
        self.trial_start_time = 0
        
        # Create color buttons
        self.color_buttons = []
        button_positions = [
    (CENTER_X - 200, CENTER_Y + 50),   # RED - moved from +200 to +50
    (CENTER_X + 200, CENTER_Y + 50),   # GREEN - moved from +200 to +50
    (CENTER_X - 200, CENTER_Y + 200),  # BLUE - moved from +350 to +200
    (CENTER_X + 200, CENTER_Y + 200),  # YELLOW - moved from +350 to +200
        ]
        
        for (x, y), color_name in zip(button_positions, STROOP_WORDS):
            button = ColorButton(color_name, STROOP_COLORS[color_name], x, y)
            self.color_buttons.append(button)
        
        # Create UI buttons
        self.start_button = Button(CENTER_X, CENTER_Y + 100, 200, 60, "START TEST")
        self.practice_button = Button(CENTER_X - 150, CENTER_Y + 150, 200, 50, "PRACTICE")
        self.test_button = Button(CENTER_X + 150, CENTER_Y + 150, 200, 50, "MAIN TEST")
        self.next_button = Button(CENTER_X, SCREEN_HEIGHT - 100, 150, 50, "NEXT")
        self.restart_button = Button(CENTER_X, SCREEN_HEIGHT - 100, 200, 60, "TAKE TEST AGAIN")
        self.menu_button = Button(CENTER_X, SCREEN_HEIGHT - 50, 180, 50, "MAIN MENU")
        
        # Generate trial sequence
        self.generate_trials()
    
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
    
    def generate_trials(self):
        self.trials = []
        
        # Generate 10 congruent and 10 incongruent trials
        for _ in range(self.total_trials // 2):
            # Congruent trial - word matches ink color
            word = random.choice(STROOP_WORDS)
            self.trials.append({
                'word': word,
                'ink_color': STROOP_COLORS[word],
                'correct_color': word,
                'is_congruent': True
            })
        
        for _ in range(self.total_trials // 2):
            # Incongruent trial - word doesn't match ink color
            word = random.choice(STROOP_WORDS)
            possible_colors = [c for c in STROOP_COLORS.keys() if c != word]
            ink_color_name = random.choice(possible_colors)
            self.trials.append({
                'word': word,
                'ink_color': STROOP_COLORS[ink_color_name],
                'correct_color': ink_color_name,  # Name the ink color, not read the word
                'is_congruent': False
            })
        
        # Shuffle the trials
        random.shuffle(self.trials)
    
    def start_next_trial(self):
        if self.current_trial < len(self.trials):
            trial = self.trials[self.current_trial]
            self.current_word = StroopWord(
                trial['word'],
                trial['ink_color'],
                CENTER_X,
                CENTER_Y - 100,
                140,
                trial['is_congruent']  # Pass the is_congruent value
            )
            self.current_word.show()
            self.current_response = None
            
            # Reset timers
            self.word_timer = 0
            self.trial_start_time = time.time()
            
            # Deselect all buttons
            for button in self.color_buttons:
                button.deselect()
            
            return True
        return False
    
    def check_response(self, color_name):
        if self.current_word and not self.current_response:
            trial = self.trials[self.current_trial]
            is_correct = (color_name == trial['correct_color'])
            
            # Record reaction time
            reaction_time = (time.time() - self.trial_start_time) * 1000
            self.reaction_times.append(reaction_time)
            
            if trial['is_congruent']:
                if is_correct:
                    self.congruent_correct += 1
                    self.congruent_rt.append(reaction_time)
                else:
                    self.congruent_errors += 1
            else:
                if is_correct:
                    self.incongruent_correct += 1
                    self.incongruent_rt.append(reaction_time)
                else:
                    self.incongruent_errors += 1
            
            if is_correct:
                self.correct_count += 1
                self.score += 100
                self.current_word.create_feedback_particles(True)
            else:
                self.error_count += 1
                self.score = max(0, self.score - 50)
                self.current_word.create_feedback_particles(False)
            
            self.current_response = color_name
            return is_correct
        
        return False
    
    def draw(self, surface):
        surface.fill(BACKGROUND)
        
        # Draw decorative background
        for i in range(100):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            size = random.randint(1, 3)
            alpha = random.randint(20, 60)
            color = (40 + random.randint(0, 40), 
                   50 + random.randint(0, 40), 
                   80 + random.randint(0, 40), alpha)
            pygame.draw.circle(surface, color, (x, y), size)
        
        # Draw title
        title_font = pygame.font.Font(None, 64)
        title = title_font.render("STROOP TEST", True, TITLE_COLOR)
        shadow = title_font.render("STROOP TEST", True, (0, 100, 150, 150))
        surface.blit(shadow, (CENTER_X - title.get_width()//2 + 3, 53))
        surface.blit(title, (CENTER_X - title.get_width()//2, 50))
        
        if self.state == "MENU":
            self.draw_menu(surface)
        elif self.state == "INSTRUCTIONS":
            self.draw_instructions(surface)
        elif self.state == "PRACTICE":
            self.draw_test(surface, is_practice=True)
        elif self.state == "TEST":
            self.draw_test(surface, is_practice=False)
        elif self.state == "FEEDBACK":
            self.draw_feedback(surface)
        elif self.state == "RESULTS":
            self.draw_results(surface)
    
    def draw_menu(self, surface):
        instruction_font = pygame.font.Font(None, 36)
        instructions = [
            "ATTENTION & INHIBITION TEST",
            "",
            "The Stroop Test measures:",
            "• Attention",
            "• Response Inhibition",
            "• Cognitive Flexibility",
            "",
            "Select mode to begin:",
            "",
            "Cognitive Domain: Executive Function"
        ]
        
        for i, line in enumerate(instructions):
            text = instruction_font.render(line, True, TEXT_COLOR)
            surface.blit(text, (CENTER_X - text.get_width()//2, 150 + i * 40))
        
        # Update and draw buttons
        mouse_pos = pygame.mouse.get_pos()
        self.practice_button.update(mouse_pos)
        self.test_button.update(mouse_pos)
        
        self.practice_button.draw(surface)
        self.test_button.draw(surface)
    
    def draw_instructions(self, surface):
        instruction_font = pygame.font.Font(None, 36)
        
        if self.phase == "PRACTICE":
            title = "PRACTICE ROUND"
            instructions = [
                "Practice Instructions:",
                "",
                "1. A colored word will appear",
                "2. Click the button that matches the INK COLOR",
                "3. Do NOT read the word, just name the ink color",
                "4. You have 1.5 seconds to respond",
                "5. This is practice - no score will be recorded",
                "",
                "Example: If you see the word 'RED' in BLUE ink,",
                "click the BLUE button (not RED)",
                "",
                "Click NEXT to begin practice"
            ]
        else:
            title = "MAIN TEST"
            instructions = [
                "Test Instructions:",
                "",
                "1. A colored word will appear",
                "2. Click the button that matches the INK COLOR",
                "3. Do NOT read the word, just name the ink color",
                "4. You have 1.5 seconds to respond",
                "5. Complete 20 trials (mixed congruent/incongruent)",
                "",
                "Scoring:",
                "• +100 points for correct answers",
                "• -50 points for errors",
                "• Faster responses earn bonus points",
                "",
                "Click NEXT to begin test"
            ]
        
        # Draw title
        title_font = pygame.font.Font(None, 48)
        title_text = title_font.render(title, True, (255, 200, 100))
        surface.blit(title_text, (CENTER_X - title_text.get_width()//2, 150))
        
        # Draw instructions
        for i, line in enumerate(instructions):
            text = instruction_font.render(line, True, TEXT_COLOR)
            surface.blit(text, (CENTER_X - text.get_width()//2, 220 + i * 40))
        
        # Draw next button
        mouse_pos = pygame.mouse.get_pos()
        self.next_button.update(mouse_pos)
        self.next_button.draw(surface)
    
    def draw_test(self, surface, is_practice=False):
        # Draw stats
        stats_font = pygame.font.Font(None, 32)
        
        if is_practice:
            title_text = stats_font.render("PRACTICE ROUND", True, (255, 200, 100))
            score_text = stats_font.render(f"Practice Trial: {self.current_trial + 1}/5", True, (255, 255, 200))
        else:
            title_text = stats_font.render("STROOP TEST", True, (255, 200, 100))
            score_text = stats_font.render(f"Score: {self.score}", True, (200, 255, 200))
        
        trial_text = stats_font.render(f"Trial: {self.current_trial + 1}/{self.total_trials if not is_practice else 5}", 
                                      True, (200, 200, 255))
        accuracy_text = stats_font.render(f"Accuracy: {self.calculate_accuracy():.1f}%", 
                                         True, (255, 200, 100))
        
        surface.blit(title_text, (CENTER_X - title_text.get_width()//2, 120))
        surface.blit(score_text, (20, 20))
        surface.blit(trial_text, (SCREEN_WIDTH - 200, 20))
        surface.blit(accuracy_text, (SCREEN_WIDTH - 200, 60))
        
        # Draw instructions
        instruction_font = pygame.font.Font(None, 28)
        if self.current_response:
            instruction = "Click NEXT to continue"
        else:
            instruction = "Click the button that matches the INK COLOR (not the word)"
        
        instr_text = instruction_font.render(instruction, True, TEXT_COLOR)
        surface.blit(instr_text, (CENTER_X - instr_text.get_width()//2, 170))
        
        # Draw current word
        if self.current_word:
            self.current_word.update()
            self.current_word.draw(surface)
            
            # Draw timer if no response yet
            if not self.current_response:
                remaining_time = max(0, (self.max_word_time - self.word_timer) / 60)
                timer_text = instruction_font.render(f"Time: {remaining_time:.1f}s", 
                                                   True, (255, 200, 100))
                surface.blit(timer_text, (CENTER_X - timer_text.get_width()//2, 
                                        CENTER_Y - 200))
        
        # Draw color buttons
        mouse_pos = pygame.mouse.get_pos()
        for button in self.color_buttons:
            button.update(mouse_pos)
            button.draw(surface)
        
        # Draw response feedback if given
        if self.current_response:
            trial = self.trials[self.current_trial]
            feedback_font = pygame.font.Font(None, 36)
            
            if self.current_response == trial['correct_color']:
                feedback = "CORRECT!"
                feedback_color = CORRECT_COLOR
            else:
                feedback = f"WRONG! Correct was {trial['correct_color']}"
                feedback_color = WRONG_COLOR
            
            feedback_text = feedback_font.render(feedback, True, feedback_color)
            surface.blit(feedback_text, (CENTER_X - feedback_text.get_width()//2,
                                       CENTER_Y + 100))
            
            # Draw next button
            self.next_button.update(mouse_pos)
            self.next_button.draw(surface)
        
        # Draw progress bar
        progress = (self.current_trial + 1) / (self.total_trials if not is_practice else 5)
        bar_width = 600
        bar_height = 20
        bar_x = CENTER_X - bar_width // 2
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
                g = int(150 + ratio * 105)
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
                    (CENTER_X - progress_text.get_width()//2,
                     bar_y - 30))
    
    def draw_feedback(self, surface):
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))
        surface.blit(overlay, (0, 0))
        
        feedback_font = pygame.font.Font(None, 72)
        
        accuracy = self.calculate_accuracy()
        if accuracy >= 90:
            feedback_text = "EXCELLENT!"
            feedback_color = CORRECT_COLOR
        elif accuracy >= 75:
            feedback_text = "WELL DONE!"
            feedback_color = (255, 200, 100)
        elif accuracy >= 60:
            feedback_text = "GOOD EFFORT!"
            feedback_color = (255, 150, 50)
        else:
            feedback_text = "KEEP PRACTICING!"
            feedback_color = WRONG_COLOR
        
        feedback = feedback_font.render(feedback_text, True, feedback_color)
        
        # Draw feedback box
        box_width = feedback.get_width() + 100
        box_height = 200
        box_rect = pygame.Rect(CENTER_X - box_width//2, CENTER_Y - box_height//2,
                             box_width, box_height)
        
        # Gradient background
        for i in range(box_height):
            ratio = i / box_height
            r = int(40 * (1 - ratio) + feedback_color[0] * ratio * 0.3)
            g = int(45 * (1 - ratio) + feedback_color[1] * ratio * 0.3)
            b = int(70 * (1 - ratio) + feedback_color[2] * ratio * 0.3)
            pygame.draw.line(surface, (r, g, b),
                           (box_rect.left, box_rect.top + i),
                           (box_rect.right, box_rect.top + i))
        
        pygame.draw.rect(surface, (255, 255, 255, 50), box_rect, 3, border_radius=25)
        
        surface.blit(feedback, (CENTER_X - feedback.get_width()//2, 
                              CENTER_Y - 80))
        
        # Draw score
        score_font = pygame.font.Font(None, 48)
        score_text = score_font.render(f"Score: {self.score}  Accuracy: {accuracy:.1f}%", 
                                      True, TEXT_COLOR)
        surface.blit(score_text, (CENTER_X - score_text.get_width()//2,
                                CENTER_Y + 20))
        
        # Draw continue button
        mouse_pos = pygame.mouse.get_pos()
        self.next_button.update(mouse_pos)
        self.next_button.draw(surface)
        
        # Draw button label
        button_font = pygame.font.Font(None, 28)
        continue_text = button_font.render("Click to see detailed results", True, (255, 255, 200))
        surface.blit(continue_text, (CENTER_X - continue_text.get_width()//2,
                                   SCREEN_HEIGHT - 130))
    
    def draw_results(self, surface):
        # Draw results dashboard
        dashboard_font = pygame.font.Font(None, 72)
        dashboard = dashboard_font.render("STROOP TEST RESULTS", True, TITLE_COLOR)
        surface.blit(dashboard, (CENTER_X - dashboard.get_width()//2, 80))
        
        stats_font = pygame.font.Font(None, 36)
        
        # Calculate metrics
        accuracy = self.calculate_accuracy()
        avg_rt = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
        congruent_accuracy = self.congruent_correct / (self.congruent_correct + self.congruent_errors) * 100 if (self.congruent_correct + self.congruent_errors) > 0 else 0
        incongruent_accuracy = self.incongruent_correct / (self.incongruent_correct + self.incongruent_errors) * 100 if (self.incongruent_correct + self.incongruent_errors) > 0 else 0
        congruent_avg_rt = sum(self.congruent_rt) / len(self.congruent_rt) if self.congruent_rt else 0
        incongruent_avg_rt = sum(self.incongruent_rt) / len(self.incongruent_rt) if self.incongruent_rt else 0
        stroop_effect = incongruent_avg_rt - congruent_avg_rt  # Stroop interference effect
        
        # Draw metrics
        left_stats = [
            f"Final Score: {self.score}",
            f"Overall Accuracy: {accuracy:.1f}%",
            f"Correct: {self.correct_count}/{self.total_trials}",
            f"Errors: {self.error_count}",
            f"Congruent Accuracy: {congruent_accuracy:.1f}%",
        ]
        
        right_stats = [
            f"Incongruent Accuracy: {incongruent_accuracy:.1f}%",
            f"Avg Reaction Time: {avg_rt:.0f}ms",
            f"Congruent RT: {congruent_avg_rt:.0f}ms",
            f"Incongruent RT: {incongruent_avg_rt:.0f}ms",
            f"Stroop Effect: {stroop_effect:.0f}ms",
            f"Total Time: {self.completion_time:.1f}s",
            f"User ID: {self.user_id}",
            f"Attempt: {self.attempt_no}",
        ]
        
        # Draw left column
        for i, stat in enumerate(left_stats):
            stat_text = stats_font.render(stat, True, TEXT_COLOR)
            surface.blit(stat_text, (CENTER_X - 350, 200 + i * 45))
        
        # Draw right column
        for i, stat in enumerate(right_stats):
            stat_text = stats_font.render(stat, True, TEXT_COLOR)
            surface.blit(stat_text, (CENTER_X + 50, 200 + i * 45))
        
        # Draw performance rating
        rating_font = pygame.font.Font(None, 48)
        
        # Rate based on Stroop effect (smaller is better) and accuracy
        if stroop_effect < 100 and accuracy >= 85:
            rating = "EXCELLENT INHIBITION"
            rating_color = CORRECT_COLOR
        elif stroop_effect < 200 and accuracy >= 75:
            rating = "GOOD CONTROL"
            rating_color = (255, 200, 100)
        elif stroop_effect < 300 and accuracy >= 65:
            rating = "AVERAGE PERFORMANCE"
            rating_color = (255, 150, 50)
        else:
            rating = "NEEDS PRACTICE"
            rating_color = WRONG_COLOR
        
        rating_text = rating_font.render(f"Assessment: {rating}", True, rating_color)
        surface.blit(rating_text, (CENTER_X - rating_text.get_width()//2, 580))
        
        # Draw cognitive domain info
        domain_font = pygame.font.Font(None, 28)
        domain_text = domain_font.render("Cognitive Domain: Attention & Response Inhibition (Executive Function)", 
                                       True, (200, 200, 255))
        surface.blit(domain_text, (CENTER_X - domain_text.get_width()//2, 640))
        
        # Draw buttons
        mouse_pos = pygame.mouse.get_pos()
        self.restart_button.update(mouse_pos)
        self.menu_button.update(mouse_pos)
        
        self.restart_button.draw(surface)
        self.menu_button.draw(surface)
    
    def calculate_accuracy(self):
        total_responses = self.correct_count + self.error_count
        if total_responses > 0:
            return (self.correct_count / total_responses) * 100
        return 0
    
    def save_results(self):
        accuracy = self.calculate_accuracy()
        avg_reaction_time = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
        
        data = {
            'user_id': self.user_id,
            'game_id': 'Stroop_Test',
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
    
    def run(self):
        running = True
        clock = pygame.time.Clock()
        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Stroop Test - Attention & Inhibition Assessment")
        
        print("Stroop Test Game Started")
        print(f"Initial state: {self.state}")
        
        while running:
            mouse_pos = pygame.mouse.get_pos()
            mouse_clicked = False
            
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    print("QUIT event received")
                    running = False
                
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        print("ESC key pressed")
                        running = False
                    
                    elif event.key == pygame.K_SPACE:
                        if self.state == "MENU":
                            pass
                        elif self.state == "INSTRUCTIONS":
                            if self.phase == "PRACTICE":
                                self.state = "PRACTICE"
                                self.start_next_trial()
                                self.start_time = time.time()
                            else:
                                self.state = "TEST"
                                self.start_next_trial()
                                self.start_time = time.time()
                        elif self.state in ["PRACTICE", "TEST"] and self.current_response:
                            self.current_trial += 1
                            if (self.phase == "PRACTICE" and self.current_trial >= 5) or \
                               (self.phase == "TEST" and self.current_trial >= self.total_trials):
                                if self.phase == "PRACTICE":
                                    # Reset for main test
                                    self.__init__()
                                    self.phase = "TEST"
                                    self.state = "INSTRUCTIONS"
                                else:
                                    self.completion_time = time.time() - self.start_time
                                    self.state = "FEEDBACK"
                                    self.feedback_timer = 90
                            else:
                                self.start_next_trial()
                    
                    # Keyboard shortcuts for color responses
                    elif event.key == pygame.K_r and self.state in ["PRACTICE", "TEST"] and not self.current_response:
                        self.check_response("RED")
                    elif event.key == pygame.K_g and self.state in ["PRACTICE", "TEST"] and not self.current_response:
                        self.check_response("GREEN")
                    elif event.key == pygame.K_b and self.state in ["PRACTICE", "TEST"] and not self.current_response:
                        self.check_response("BLUE")
                    elif event.key == pygame.K_y and self.state in ["PRACTICE", "TEST"] and not self.current_response:
                        self.check_response("YELLOW")
                
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_clicked = True
                    
                    if self.state == "MENU":
                        if self.practice_button.check_click(mouse_pos, mouse_clicked):
                            print("PRACTICE button clicked")
                            self.phase = "PRACTICE"
                            self.state = "INSTRUCTIONS"
                        elif self.test_button.check_click(mouse_pos, mouse_clicked):
                            print("TEST button clicked")
                            self.phase = "TEST"
                            self.state = "INSTRUCTIONS"
                    
                    elif self.state == "INSTRUCTIONS":
                        if self.next_button.check_click(mouse_pos, mouse_clicked):
                            print("NEXT button clicked in INSTRUCTIONS")
                            if self.phase == "PRACTICE":
                                self.state = "PRACTICE"
                                self.start_next_trial()
                                self.start_time = time.time()
                            else:
                                self.state = "TEST"
                                self.start_next_trial()
                                self.start_time = time.time()
                    
                    elif self.state in ["PRACTICE", "TEST"]:
                        # Check color button clicks
                        for button in self.color_buttons:
                            button_rect = pygame.Rect(
                                button.x - button.size//2,
                                button.y - button.size//2,
                                button.size,
                                button.size
                            )
                            if button_rect.collidepoint(mouse_pos) and not self.current_response:
                                is_correct = self.check_response(button.color_name)
                                if is_correct:
                                    button.select()
                        
                        # Check next button if response given
                        if self.current_response:
                            if self.next_button.check_click(mouse_pos, mouse_clicked):
                                self.current_trial += 1
                                if (self.phase == "PRACTICE" and self.current_trial >= 5) or \
                                   (self.phase == "TEST" and self.current_trial >= self.total_trials):
                                    if self.phase == "PRACTICE":
                                        # Reset for main test
                                        self.__init__()
                                        self.phase = "TEST"
                                        self.state = "INSTRUCTIONS"
                                    else:
                                        self.completion_time = time.time() - self.start_time
                                        self.state = "FEEDBACK"
                                        self.feedback_timer = 90
                                else:
                                    self.start_next_trial()
                    
                    elif self.state == "FEEDBACK":
                        if self.next_button.check_click(mouse_pos, mouse_clicked):
                            print("NEXT button clicked in FEEDBACK")
                            self.state = "RESULTS"
                            self.save_results()
                    
                    elif self.state == "RESULTS":
                        if self.restart_button.check_click(mouse_pos, mouse_clicked):
                            print("RESTART button clicked")
                            self.__init__()
                            self.attempt_no += 1
                        elif self.menu_button.check_click(mouse_pos, mouse_clicked):
                            print("MENU button clicked")
                            self.__init__()
            
            # Update timers
            if self.state in ["PRACTICE", "TEST"] and self.current_word and not self.current_response:
                self.word_timer += 1
                
                # Auto-advance if time runs out
                if self.word_timer >= self.max_word_time:
                    # Count as error
                    self.error_count += 1
                    self.score = max(0, self.score - 50)
                    self.current_response = "TIME_OUT"
                    print("Time out - counted as error")
            
            elif self.state == "FEEDBACK":
                self.feedback_timer -= 1
                if self.feedback_timer <= 0:
                    self.state = "RESULTS"
                    self.save_results()
            
            # Draw everything
            self.draw(screen)
            
            # Display current state in corner for debugging
            debug_font = pygame.font.Font(None, 24)
            debug_text = debug_font.render(f"State: {self.state}", True, (255, 255, 255))
            screen.blit(debug_text, (10, SCREEN_HEIGHT - 30))
            
            if self.state in ["PRACTICE", "TEST"]:
                phase_text = debug_font.render(f"Phase: {self.phase}", True, (255, 255, 255))
                screen.blit(phase_text, (10, SCREEN_HEIGHT - 60))
            
            pygame.display.flip()
            clock.tick(60)
        
        pygame.quit()
        print("Game closed")

# Run the game
if __name__ == "__main__":
    game = StroopTestGame()
    game.run()
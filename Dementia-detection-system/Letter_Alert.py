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
SCREEN_WIDTH = 900
SCREEN_HEIGHT = 700
CENTER_X = SCREEN_WIDTH // 2
CENTER_Y = SCREEN_HEIGHT // 2
LETTER_SIZE = 120
TARGET_SEQUENCE = "AX"  # Must click when X appears after A
TRIALS_PER_LEVEL = 20

# Colors
BACKGROUND = (15, 20, 35)
TITLE_COLOR = (100, 200, 255)
TEXT_COLOR = (230, 230, 255)
CORRECT_COLOR = (100, 255, 150)
WRONG_COLOR = (255, 100, 120)
NEUTRAL_COLOR = (150, 150, 180)
TARGET_A_COLOR = (255, 200, 100)  # Yellow for A
TARGET_X_COLOR = (100, 255, 200)  # Cyan for X
ALERT_COLOR = (255, 50, 50)
WAITING_COLOR = (255, 150, 100)

# Animation speeds
GLOW_SPEED = 0.1
PULSE_SPEED = 0.15

class Particle:
    def __init__(self, x, y, color, letter=None):
        self.x = x
        self.y = y
        self.color = color
        self.letter = letter
        self.size = random.randint(3, 8)
        self.speed_x = random.uniform(-2, 2)
        self.speed_y = random.uniform(-3, 0)
        self.life = 100
        self.gravity = 0.1
        self.rotation = random.uniform(0, 360)
        self.rotation_speed = random.uniform(-3, 3)
    
    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.speed_y += self.gravity
        self.life -= 2
        self.size = max(0, self.size - 0.05)
        self.rotation += self.rotation_speed
        return self.life > 0
    
    def draw(self, surface):
        alpha = int(self.life * 2.55)
        
        if self.letter:
            font = pygame.font.Font(None, int(self.size * 3))
            text = font.render(self.letter, True, (*self.color[:3], alpha))
            text_rect = text.get_rect(center=(int(self.x), int(self.y)))
            
            temp_surface = pygame.Surface((text_rect.width, text_rect.height), pygame.SRCALPHA)
            temp_surface.blit(text, (0, 0))
            
            if self.rotation != 0:
                temp_surface = pygame.transform.rotate(temp_surface, self.rotation)
            
            surface.blit(temp_surface, (int(self.x - temp_surface.get_width() // 2),
                                      int(self.y - temp_surface.get_height() // 2)))
        else:
            color_with_alpha = (*self.color[:3], alpha)
            pygame.gfxdraw.filled_circle(surface, int(self.x), int(self.y), 
                                       int(self.size), color_with_alpha)
            pygame.gfxdraw.aacircle(surface, int(self.x), int(self.y), 
                                  int(self.size), color_with_alpha)

class AnimatedLetter:
    def __init__(self, letter, x, y):
        self.letter = letter
        self.original_x = x
        self.original_y = y
        self.x = x
        self.y = y
        self.size = LETTER_SIZE
        self.target_size = LETTER_SIZE
        self.color = NEUTRAL_COLOR
        self.glow_alpha = 0
        self.pulse = 0
        self.particles = []
        self.is_target = False
        self.is_target_x = False  # Specifically if this is X after A
        self.alert_mode = False
        self.alert_timer = 0
        self.entrance_progress = 0
        self.exit_progress = 1
        self.entrance_speed = 0.15
        self.exit_speed = 0.2
        self.show_timer = 0
        self.max_show_time = 60  # Show letter for 1 second
        
        # Set color based on letter
        if letter == 'A':
            self.color = TARGET_A_COLOR
            self.is_target = True
        elif letter == 'X':
            self.color = TARGET_X_COLOR
            self.is_target = True
        
        self.update_color()
    
    def update_color(self):
        if self.alert_mode:
            pulse_value = math.sin(self.pulse) * 0.3 + 0.7
            self.current_color = (
                int(ALERT_COLOR[0] * pulse_value),
                int(ALERT_COLOR[1] * pulse_value),
                int(ALERT_COLOR[2] * pulse_value)
            )
        elif self.is_target_x:
            # Pulse for target X
            pulse_value = math.sin(self.pulse * 2) * 0.2 + 0.8
            self.current_color = (
                int(TARGET_X_COLOR[0] * pulse_value),
                int(TARGET_X_COLOR[1] * pulse_value),
                int(TARGET_X_COLOR[2] * pulse_value)
            )
        else:
            self.current_color = self.color
    
    def update(self):
        self.pulse += PULSE_SPEED
        self.show_timer += 1
        
        # Entrance animation
        if self.entrance_progress < 1.0:
            self.entrance_progress += self.entrance_speed
            ease = 1 - (1 - self.entrance_progress) ** 2
            self.size = LETTER_SIZE * 0.3 + (LETTER_SIZE * 0.7) * ease
            self.y = self.original_y - 100 + 100 * ease
        
        # Exit animation
        elif self.exit_progress < 1.0:
            self.exit_progress += self.exit_speed
            ease = self.exit_progress ** 2
            self.size = LETTER_SIZE * (1 - ease * 0.7)
            self.y = self.original_y + 150 * ease
            self.glow_alpha = max(0, 255 - ease * 255)
        
        # Alert mode pulsing
        if self.alert_mode:
            self.alert_timer -= 1
            if self.alert_timer <= 0:
                self.alert_mode = False
        
        # Update glow
        if self.glow_alpha > 0:
            self.glow_alpha = max(0, self.glow_alpha - 5)
        
        # Update particles
        self.particles = [p for p in self.particles if p.update()]
        
        self.update_color()
        return self.show_timer >= self.max_show_time
    
    def trigger(self, is_correct=False):
        self.entrance_progress = 1.0
        self.exit_progress = 0.0
        
        if is_correct:
            self.glow_alpha = 200
            for _ in range(20):
                self.particles.append(Particle(
                    self.x + random.randint(-30, 30),
                    self.y + random.randint(-30, 30),
                    CORRECT_COLOR,
                    self.letter if random.random() > 0.7 else None
                ))
        else:
            self.alert_mode = True
            self.alert_timer = 30
            for _ in range(15):
                self.particles.append(Particle(
                    self.x,
                    self.y,
                    WRONG_COLOR
                ))
    
    def draw(self, surface):
        if self.glow_alpha > 0:
            glow_size = int(self.size * 1.5)
            glow_rect = pygame.Rect(
                int(self.x - glow_size // 2),
                int(self.y - glow_size // 2),
                int(glow_size),
                int(glow_size)
            )
            
            for i in range(3, 0, -1):
                alpha = int(self.glow_alpha // i)
                glow_color = (*self.current_color[:3], alpha)
                temp_surface = pygame.Surface((int(glow_size), int(glow_size)), pygame.SRCALPHA)
                pygame.draw.rect(temp_surface, glow_color,
                               (0, 0, int(glow_size), int(glow_size)),
                               border_radius=int(glow_size // 4))
                surface.blit(temp_surface, glow_rect)
        
        bg_rect = pygame.Rect(
            int(self.x - self.size // 2),
            int(self.y - self.size // 2),
            int(self.size),
            int(self.size)
        )
        
        # Draw background with gradient
        for i in range(int(self.size)):
            ratio = i / self.size
            r = int(self.current_color[0] * 0.3 + ratio * self.current_color[0] * 0.7)
            g = int(self.current_color[1] * 0.3 + ratio * self.current_color[1] * 0.7)
            b = int(self.current_color[2] * 0.3 + ratio * self.current_color[2] * 0.7)
            pygame.draw.line(surface, (r, g, b),
                           (bg_rect.left, bg_rect.top + i),
                           (bg_rect.right, bg_rect.top + i))
        
        border_color = (255, 255, 255, 150) if self.is_target else (200, 200, 220, 100)
        border_width = 4 if self.is_target else 2
        pygame.draw.rect(surface, border_color, bg_rect, border_width, border_radius=int(self.size // 4))
        
        font_size = int(self.size * 0.7)
        font = pygame.font.Font(None, font_size)
        
        shadow = font.render(self.letter, True, (0, 0, 0, 150))
        shadow_rect = shadow.get_rect(center=(int(self.x + 3), int(self.y + 3)))
        surface.blit(shadow, shadow_rect)
        
        text = font.render(self.letter, True, (255, 255, 255))
        text_rect = text.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(text, text_rect)
        
        for particle in self.particles:
            particle.draw(surface)
        
        return bg_rect

class AttentionTrail:
    def __init__(self):
        self.points = []
        self.max_points = 10
        self.colors = []
    
    def add_point(self, x, y, color):
        self.points.append((int(x), int(y)))
        self.colors.append(color)
        
        if len(self.points) > self.max_points:
            self.points.pop(0)
            self.colors.pop(0)
    
    def draw(self, surface):
        if len(self.points) < 2:
            return
        
        for i in range(len(self.points) - 1):
            alpha = int((i / len(self.points)) * 200)
            color = (*self.colors[i][:3], alpha)
            pygame.draw.line(surface, color, self.points[i], self.points[i + 1], 3)

class LetterAlertGame:
    def __init__(self):
        self.level = 1
        self.score = 0
        self.correct_count = 0
        self.error_count = 0
        self.reaction_times = []
        self.current_letter = None
        self.last_letter = None
        self.state = "READY"  # READY, SHOWING, RESPONSE, FEEDBACK, GAME_OVER
        self.timer = 0
        self.isi_duration = 30  # Inter-stimulus interval (0.5 seconds)
        self.feedback_duration = 45  # Feedback display time
        self.trials_completed = 0
        self.total_trials = TRIALS_PER_LEVEL
        self.sequence = []
        self.targets_shown = 0
        self.start_time = time.time()
        self.completion_time = 0
        self.user_id = self.get_user_id()
        self.attempt_no = 1
        self.attention_trail = AttentionTrail()
        self.current_letter_obj = None
        self.response_made = False
        self.response_time = 0
        self.generate_sequence()
    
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
    
    def generate_sequence(self):
        self.sequence = []
        letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        
        # Generate exactly total_trials letters
        for _ in range(self.total_trials):
            # 25% chance of target sequence (A followed by X)
            if random.random() < 0.25 and len(self.sequence) < self.total_trials - 1:
                self.sequence.append('A')
                self.sequence.append('X')
                self.targets_shown += 1
                if len(self.sequence) >= self.total_trials:
                    break
            else:
                available = [l for l in letters if l not in ['A', 'X']]
                self.sequence.append(random.choice(available))
        
        # Trim if needed
        self.sequence = self.sequence[:self.total_trials]
    
    def show_next_letter(self):
        if not self.sequence:
            return False
        
        letter = self.sequence.pop(0)
        self.last_letter = self.current_letter
        self.current_letter = letter
        
        self.current_letter_obj = AnimatedLetter(letter, CENTER_X, CENTER_Y)
        
        # Check if this is a target X (X that follows A)
        is_target_x = (self.last_letter == 'A' and letter == 'X')
        if is_target_x:
            self.current_letter_obj.is_target_x = True
        
        self.state = "SHOWING"
        self.response_made = False
        self.response_time = 0
        self.timer = 0
        return True
    
    def process_response(self, response_time_ms):
        is_target_x = (self.last_letter == 'A' and self.current_letter == 'X')
        
        if is_target_x:
            # Correct hit
            self.correct_count += 1
            self.reaction_times.append(response_time_ms)
            self.score += 200 + max(0, 100 - response_time_ms / 10)
            self.current_letter_obj.trigger(is_correct=True)
            return True, "CORRECT!", CORRECT_COLOR
        else:
            # False alarm
            self.error_count += 1
            self.score = max(0, self.score - 100)
            self.current_letter_obj.trigger(is_correct=False)
            return False, "FALSE ALARM!", WRONG_COLOR
    
    def process_no_response(self):
        is_target_x = (self.last_letter == 'A' and self.current_letter == 'X')
        
        if is_target_x:
            # Miss
            self.error_count += 1
            self.score = max(0, self.score - 50)
            self.current_letter_obj.trigger(is_correct=False)
            return False, "MISSED!", WRONG_COLOR
        else:
            # Correct rejection
            return True, "", NEUTRAL_COLOR
    
    def draw(self, surface):
        surface.fill(BACKGROUND)
        
        # Draw decorative grid
        grid_size = 50
        for x in range(0, SCREEN_WIDTH, grid_size):
            pygame.draw.line(surface, (30, 35, 50, 100), (x, 0), (x, SCREEN_HEIGHT), 1)
        for y in range(0, SCREEN_HEIGHT, grid_size):
            pygame.draw.line(surface, (30, 35, 50, 100), (0, y), (SCREEN_WIDTH, y), 1)
        
        # Draw title
        title_font = pygame.font.Font(None, 64)
        title = title_font.render("LETTER ALERT", True, TITLE_COLOR)
        shadow = title_font.render("LETTER ALERT", True, (0, 100, 150, 150))
        surface.blit(shadow, (CENTER_X - title.get_width()//2 + 3, 53))
        surface.blit(title, (CENTER_X - title.get_width()//2, 50))
        
        # Draw instructions based on state
        instruction_font = pygame.font.Font(None, 32)
        if self.state == "READY":
            instruction = "Press SPACE to start the test"
        elif self.state == "SHOWING":
            instruction = "Watch the letter..."
        elif self.state == "RESPONSE":
            instruction = "CLICK if this is X after A!"
        else:
            instruction = "Click ONLY when X comes after A"
        
        instr_text = instruction_font.render(instruction, True, TEXT_COLOR)
        surface.blit(instr_text, (CENTER_X - instr_text.get_width()//2, 120))
        
        # Draw target sequence reminder
        target_font = pygame.font.Font(None, 40)
        target_text = target_font.render("TARGET: A → X", True, (255, 255, 150))
        surface.blit(target_text, (CENTER_X - target_text.get_width()//2, 170))
        
        # Draw stats
        stats_font = pygame.font.Font(None, 32)
        score_text = stats_font.render(f"Score: {self.score}", True, (200, 255, 200))
        level_text = stats_font.render(f"Trials: {self.trials_completed}/{self.total_trials}", 
                                      True, (200, 200, 255))
        
        if self.correct_count + self.error_count > 0:
            accuracy = (self.correct_count / (self.correct_count + self.error_count)) * 100
            accuracy_text = stats_font.render(f"Accuracy: {accuracy:.1f}%", 
                                            True, (255, 200, 100))
        else:
            accuracy_text = stats_font.render(f"Accuracy: 0%", True, (255, 200, 100))
        
        surface.blit(score_text, (20, 20))
        surface.blit(level_text, (SCREEN_WIDTH - 200, 20))
        surface.blit(accuracy_text, (SCREEN_WIDTH - 200, 60))
        
        # Draw attention trail
        self.attention_trail.draw(surface)
        
        # Draw current letter
        if self.current_letter_obj:
            letter_expired = self.current_letter_obj.update()
            
            if letter_expired and self.state == "SHOWING" and not self.response_made:
                self.state = "RESPONSE"
                self.timer = 0
            
            self.current_letter_obj.draw(surface)
            
            if self.state == "SHOWING":
                trail_color = TARGET_X_COLOR if self.current_letter_obj.is_target_x else self.current_letter_obj.color
                self.attention_trail.add_point(self.current_letter_obj.x, 
                                             self.current_letter_obj.y, 
                                             trail_color)
        
        # Draw progress bar
        progress = self.trials_completed / self.total_trials
        bar_width = 600
        bar_height = 20
        bar_x = CENTER_X - bar_width // 2
        bar_y = SCREEN_HEIGHT - 60
        
        pygame.draw.rect(surface, (40, 45, 70), 
                        (bar_x, bar_y, bar_width, bar_height), 
                        border_radius=10)
        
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
        
        pygame.draw.rect(surface, (100, 120, 180), 
                        (bar_x, bar_y, bar_width, bar_height), 
                        2, border_radius=10)
        
        progress_text = stats_font.render(f"Progress: {int(progress * 100)}%", 
                                        True, TEXT_COLOR)
        surface.blit(progress_text, 
                    (CENTER_X - progress_text.get_width()//2,
                     bar_y - 30))
        
        # Draw response window indicator for RESPONSE state
        if self.state == "RESPONSE":
            response_font = pygame.font.Font(None, 36)
            remaining_time = max(0, 30 - self.timer)
            response_text = response_font.render(f"Respond now! ({remaining_time/60:.1f}s)", 
                                               True, WAITING_COLOR)
            
            pulse = math.sin(pygame.time.get_ticks() * 0.01) * 0.3 + 0.7
            pulse_color = (
                int(WAITING_COLOR[0] * pulse),
                int(WAITING_COLOR[1] * pulse),
                int(WAITING_COLOR[2] * pulse)
            )
            
            response_text = response_font.render(f"Respond now! ({remaining_time/60:.1f}s)", 
                                               True, pulse_color)
            surface.blit(response_text, 
                        (CENTER_X - response_text.get_width()//2,
                         CENTER_Y + LETTER_SIZE + 30))
    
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
            'game_id': 'Letter_Alert',
            'cognitive_domain': 'Attention',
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
        pygame.display.set_caption("Letter Alert - Attention Assessment")
        
        while running:
            current_time = pygame.time.get_ticks()
            
            # Game state logic
            if self.state == "READY":
                # Waiting for user to start
                pass
            
            elif self.state == "SHOWING":
                # Letter is being shown, no responses accepted yet
                self.timer += 1
            
            elif self.state == "RESPONSE":
                # Response window is active
                self.timer += 1
                
                # Auto-advance if no response in time (0.5 seconds)
                if self.timer >= 30 and not self.response_made:
                    is_correct, feedback, color = self.process_no_response()
                    self.trials_completed += 1
                    self.state = "FEEDBACK"
                    self.feedback_text = feedback
                    self.feedback_color = color
                    self.feedback_timer = self.feedback_duration
            
            elif self.state == "FEEDBACK":
                # Showing feedback
                self.feedback_timer -= 1
                
                if self.feedback_timer <= 0:
                    if self.trials_completed >= self.total_trials:
                        self.completion_time = time.time() - self.start_time
                        self.save_results()
                        self.state = "GAME_OVER"
                    else:
                        # Wait for ISI before next letter
                        self.state = "ISI"
                        self.timer = 0
            
            elif self.state == "ISI":
                # Inter-stimulus interval
                self.timer += 1
                if self.timer >= self.isi_duration:
                    if not self.show_next_letter():
                        self.completion_time = time.time() - self.start_time
                        self.save_results()
                        self.state = "GAME_OVER"
            
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    
                    elif event.key == pygame.K_SPACE:
                        if self.state == "READY":
                            self.start_time = time.time()
                            self.show_next_letter()
                        elif self.state == "GAME_OVER":
                            self.__init__()
                            self.attempt_no += 1
                    
                    elif event.key == pygame.K_r and self.state == "RESPONSE":
                        # Keyboard response
                        if not self.response_made:
                            self.response_made = True
                            response_time_ms = self.timer * (1000 / 60)  # Convert frames to ms
                            is_correct, feedback, color = self.process_response(response_time_ms)
                            self.trials_completed += 1
                            self.state = "FEEDBACK"
                            self.feedback_text = feedback
                            self.feedback_color = color
                            self.feedback_timer = self.feedback_duration
                
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if self.state == "RESPONSE":
                        if not self.response_made:
                            self.response_made = True
                            response_time_ms = self.timer * (1000 / 60)  # Convert frames to ms
                            is_correct, feedback, color = self.process_response(response_time_ms)
                            self.trials_completed += 1
                            self.state = "FEEDBACK"
                            self.feedback_text = feedback
                            self.feedback_color = color
                            self.feedback_timer = self.feedback_duration
            
            # Draw everything
            self.draw(screen)
            
            # Draw feedback
            if self.state == "FEEDBACK" and self.feedback_text:
                feedback_font = pygame.font.Font(None, 48)
                feedback = feedback_font.render(self.feedback_text, True, self.feedback_color)
                
                bg_rect = pygame.Rect(
                    CENTER_X - feedback.get_width()//2 - 20,
                    CENTER_Y + 150,
                    feedback.get_width() + 40,
                    60
                )
                pygame.draw.rect(screen, (0, 0, 0, 180), bg_rect, border_radius=15)
                pygame.draw.rect(screen, (255, 255, 255, 50), bg_rect, 2, border_radius=15)
                
                screen.blit(feedback, (CENTER_X - feedback.get_width()//2, 
                                     CENTER_Y + 170))
            
            # Draw ready screen
            if self.state == "READY":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 100))
                screen.blit(overlay, (0, 0))
                
                ready_font = pygame.font.Font(None, 72)
                ready_text = ready_font.render("LETTER ALERT TEST", True, TITLE_COLOR)
                screen.blit(ready_text, (CENTER_X - ready_text.get_width()//2, 150))
                
                instruction_font = pygame.font.Font(None, 36)
                instructions = [
                    "Instructions:",
                    "1. Letters will appear one at a time",
                    "2. CLICK or press R ONLY when you see",
                    "   the letter X that comes AFTER A",
                    "3. Do NOT click for any other letter",
                    "4. You have 0.5 seconds to respond after each letter",
                    "",
                    "Target Sequence: A → X",
                    "",
                    "Press SPACE to begin"
                ]
                
                for i, line in enumerate(instructions):
                    text = instruction_font.render(line, True, TEXT_COLOR)
                    screen.blit(text, (CENTER_X - text.get_width()//2, 250 + i * 40))
            
            # Draw game over screen
            if self.state == "GAME_OVER":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 200))
                screen.blit(overlay, (0, 0))
                
                game_over_font = pygame.font.Font(None, 72)
                game_over = game_over_font.render("TEST COMPLETE", True, TITLE_COLOR)
                screen.blit(game_over, (CENTER_X - game_over.get_width()//2, 150))
                
                stats_font = pygame.font.Font(None, 36)
                
                avg_rt = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
                total_targets = self.targets_shown
                hits = self.correct_count
                false_alarms = max(0, self.error_count - (total_targets - hits))
                
                stats = [
                    f"Final Score: {self.score}",
                    f"Accuracy: {self.calculate_accuracy():.1f}%",
                    f"Hits: {hits}/{total_targets} target sequences",
                    f"False Alarms: {false_alarms}",
                    f"Avg Reaction Time: {avg_rt:.0f}ms" if self.reaction_times else "Avg Reaction Time: N/A",
                    f"Total Time: {self.completion_time:.1f}s"
                ]
                
                for i, stat in enumerate(stats):
                    stat_text = stats_font.render(stat, True, TEXT_COLOR)
                    screen.blit(stat_text, (CENTER_X - stat_text.get_width()//2, 
                                          250 + i * 45))
                
                restart_text = stats_font.render("Press SPACE to restart or ESC to quit", 
                                               True, (255, 255, 150))
                screen.blit(restart_text, (CENTER_X - restart_text.get_width()//2, 
                                         550))
            
            pygame.display.flip()
            clock.tick(60)
        
        pygame.quit()

# Run the game
if __name__ == "__main__":
    game = LetterAlertGame()
    game.run()
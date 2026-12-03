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
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 800
CENTER_X = SCREEN_WIDTH // 2
CENTER_Y = SCREEN_HEIGHT // 2

# Colors
BACKGROUND = (20, 25, 40)
TITLE_COLOR = (100, 200, 255)
TEXT_COLOR = (230, 230, 255)
BUTTON_COLOR = (60, 100, 180)
BUTTON_HOVER_COLOR = (80, 140, 220)
CORRECT_COLOR = (100, 255, 150)
WRONG_COLOR = (255, 100, 120)
HIGHLIGHT_COLOR = (255, 255, 200)
GRID_COLOR = (40, 45, 70)
SHAPE_COLORS = [
    (255, 89, 94),    # Red
    (138, 201, 38),   # Green
    (25, 130, 196),   # Blue
    (255, 202, 58),   # Yellow
    (106, 76, 147),   # Purple
    (255, 140, 50),   # Orange
]

# Shape types and their points
SHAPES = {
    "square": [(0, 0), (1, 0), (1, 1), (0, 1)],
    "triangle": [(0.5, 0), (0, 1), (1, 1)],
    "pentagon": [(0.5, 0), (1, 0.4), (0.8, 1), (0.2, 1), (0, 0.4)],
    "hexagon": [(0.25, 0), (0.75, 0), (1, 0.5), (0.75, 1), (0.25, 1), (0, 0.5)],
    "arrow": [(0.5, 0), (1, 0.5), (0.75, 0.5), (0.75, 1), (0.25, 1), (0.25, 0.5), (0, 0.5)],
    "cross": [(0.4, 0), (0.6, 0), (0.6, 0.4), (1, 0.4), (1, 0.6), (0.6, 0.6), (0.6, 1), (0.4, 1), (0.4, 0.6), (0, 0.6), (0, 0.4), (0.4, 0.4)],
}

class Particle:
    def __init__(self, x, y, color, shape_type=None):
        self.x = x
        self.y = y
        self.color = color
        self.shape_type = shape_type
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
        self.size = max(0, self.size - 0.08)
        self.rotation += self.rotation_speed
        self.glow_alpha = max(0, self.glow_alpha - 5)
        return self.life > 0
    
    def draw(self, surface):
        alpha = int(self.life * 2.55)
        
        if self.shape_type:
            # Draw mini shape particle
            shape_points = SHAPES.get(self.shape_type, SHAPES["square"])
            scaled_points = []
            
            for px, py in shape_points:
                dx = (px - 0.5) * self.size * 2
                dy = (py - 0.5) * self.size * 2
                rad = math.radians(self.rotation)
                new_x = self.x + dx * math.cos(rad) - dy * math.sin(rad)
                new_y = self.y + dx * math.sin(rad) + dy * math.cos(rad)
                scaled_points.append((new_x, new_y))
            
            temp_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.polygon(temp_surface, (*self.color[:3], alpha), scaled_points)
            surface.blit(temp_surface, (0, 0))
        else:
            # Draw glow particle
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

class RotatableShape:
    def __init__(self, shape_type, color, size=150):
        self.shape_type = shape_type
        self.color = color
        self.size = size
        self.rotation = 0
        self.target_rotation = 0
        self.rotation_speed = 2
        self.x = CENTER_X
        self.y = CENTER_Y - 50
        self.particles = []
        self.glow_alpha = 0
        self.pulse = 0
        self.pulse_speed = 0.05
        self.is_dragging = False
        self.drag_start_angle = 0
        self.mouse_start_angle = 0
    
    def update(self):
        # Smooth rotation towards target
        angle_diff = (self.target_rotation - self.rotation) % 360
        if angle_diff > 180:
            angle_diff -= 360
        
        if abs(angle_diff) > 0.5:
            self.rotation += angle_diff * 0.1
        else:
            self.rotation = self.target_rotation
        
        # Update pulse
        self.pulse += self.pulse_speed
        
        # Update glow
        if self.glow_alpha > 0:
            self.glow_alpha = max(0, self.glow_alpha - 3)
        
        # Update particles
        self.particles = [p for p in self.particles if p.update()]
    
    def rotate_by(self, degrees):
        self.target_rotation = (self.target_rotation + degrees) % 360
    
    def set_rotation(self, degrees):
        self.target_rotation = degrees % 360
    
    def start_drag(self, mouse_pos):
        if not self.is_dragging:
            self.is_dragging = True
            dx = mouse_pos[0] - self.x
            dy = mouse_pos[1] - self.y
            self.mouse_start_angle = math.degrees(math.atan2(dy, dx))
            self.drag_start_angle = self.rotation
    
    def update_drag(self, mouse_pos):
        if self.is_dragging:
            dx = mouse_pos[0] - self.x
            dy = mouse_pos[1] - self.y
            current_angle = math.degrees(math.atan2(dy, dx))
            angle_diff = current_angle - self.mouse_start_angle
            self.set_rotation(self.drag_start_angle + angle_diff)
    
    def stop_drag(self):
        self.is_dragging = False
    
    def create_match_particles(self):
        for _ in range(30):
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(20, 80)
            particle_x = self.x + distance * math.cos(angle)
            particle_y = self.y + distance * math.sin(angle)
            
            self.particles.append(Particle(
                particle_x, particle_y,
                self.color,
                self.shape_type if random.random() > 0.6 else None
            ))
    
    def draw(self, surface):
        # Draw glow effect
        if self.glow_alpha > 0:
            pulse_factor = 1 + 0.1 * abs(math.sin(self.pulse * 2))
            glow_size = int(self.size * 1.5 * pulse_factor)
            
            for i in range(3, 0, -1):
                alpha = self.glow_alpha // i
                glow_color = (*self.color[:3], alpha)
                temp_surface = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
                pygame.draw.circle(temp_surface, glow_color, 
                                 (glow_size, glow_size), glow_size)
                surface.blit(temp_surface, (self.x - glow_size, self.y - glow_size))
        
        # Get shape points
        shape_points = SHAPES[self.shape_type]
        
        # Transform points with rotation
        transformed_points = []
        for px, py in shape_points:
            # Scale to size
            sx = (px - 0.5) * self.size
            sy = (py - 0.5) * self.size
            
            # Apply rotation
            rad = math.radians(self.rotation)
            rx = sx * math.cos(rad) - sy * math.sin(rad)
            ry = sx * math.sin(rad) + sy * math.cos(rad)
            
            # Translate to position
            transformed_points.append((self.x + rx, self.y + ry))
        
        # Draw shadow
        shadow_points = [(x + 4, y + 6) for x, y in transformed_points]
        pygame.draw.polygon(surface, (0, 0, 0, 100), shadow_points)
        
        # Draw main shape with gradient
        for i in range(len(transformed_points)):
            p1 = transformed_points[i]
            p2 = transformed_points[(i + 1) % len(transformed_points)]
            
            # Create gradient along edge
            steps = 20
            for j in range(steps):
                t = j / steps
                x = p1[0] + (p2[0] - p1[0]) * t
                y = p1[1] + (p2[1] - p1[1]) * t
                
                # Calculate gradient color
                intensity = 0.7 + 0.3 * math.sin(t * math.pi)
                r = int(self.color[0] * intensity)
                g = int(self.color[1] * intensity)
                b = int(self.color[2] * intensity)
                
                pygame.draw.circle(surface, (r, g, b), (int(x), int(y)), 3)
        
        # Fill shape
        pygame.draw.polygon(surface, self.color, transformed_points)
        
        # Draw outline
        outline_width = 3
        pygame.draw.polygon(surface, (255, 255, 255, 150), transformed_points, outline_width)
        
        # Draw rotation handle
        handle_radius = 20
        handle_angle = math.radians(self.rotation + 90)
        handle_x = self.x + (self.size // 2 + 30) * math.cos(handle_angle)
        handle_y = self.y + (self.size // 2 + 30) * math.sin(handle_angle)
        
        # Handle glow
        for i in range(2, 0, -1):
            handle_glow_size = handle_radius * (1 + i * 0.3)
            pygame.gfxdraw.filled_circle(surface, int(handle_x), int(handle_y), 
                                       int(handle_glow_size), (255, 255, 200, 50))
        
        # Handle circle
        pygame.draw.circle(surface, (255, 255, 200), (int(handle_x), int(handle_y)), handle_radius)
        pygame.draw.circle(surface, (200, 200, 150), (int(handle_x), int(handle_y)), handle_radius, 2)
        
        # Draw particles
        for particle in self.particles:
            particle.draw(surface)
        
        return pygame.Rect(self.x - self.size//2, self.y - self.size//2, 
                         self.size, self.size)

class TargetShape:
    def __init__(self, shape_type, color, x, y, size=120):
        self.shape_type = shape_type
        self.color = color
        self.size = size
        self.x = x
        self.y = y
        self.target_rotation = 0
        self.pulse = 0
    
    def draw(self, surface):
        # Get shape points
        shape_points = SHAPES[self.shape_type]
        
        # Transform points
        transformed_points = []
        for px, py in shape_points:
            sx = (px - 0.5) * self.size
            sy = (py - 0.5) * self.size
            transformed_points.append((self.x + sx, self.y + sy))
        
        # Draw shadow
        shadow_points = [(x + 2, y + 3) for x, y in transformed_points]
        pygame.draw.polygon(surface, (0, 0, 0, 80), shadow_points)
        
        # Draw target outline with pulse
        self.pulse += 0.05
        pulse_factor = 1 + 0.05 * abs(math.sin(self.pulse))
        outline_size = int(self.size * pulse_factor)
        
        outline_points = []
        for px, py in shape_points:
            sx = (px - 0.5) * outline_size
            sy = (py - 0.5) * outline_size
            outline_points.append((self.x + sx, self.y + sy))
        
        pygame.draw.polygon(surface, (255, 255, 255, 100), outline_points, 3)
        
        # Draw main shape
        pygame.draw.polygon(surface, self.color, transformed_points)
        
        # Draw "TARGET" text
        font = pygame.font.Font(None, 24)
        text = font.render("TARGET", True, (255, 255, 200))
        surface.blit(text, (self.x - text.get_width()//2, self.y + self.size//2 + 15))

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
        pygame.draw.rect(surface, (0, 0, 0, 100), shadow_rect, 
                        border_radius=15)
        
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
                        border_width, border_radius=15)
        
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

class ShapeRotatorGame:
    def __init__(self):
        self.state = "MENU"  # MENU, PLAYING, FEEDBACK, GAME_OVER
        self.level = 1
        self.score = 0
        self.correct_count = 0
        self.error_count = 0
        self.reaction_times = []
        self.total_trials = 10
        self.trials_completed = 0
        self.start_time = 0
        self.completion_time = 0
        self.user_id = self.get_user_id()
        self.attempt_no = 1
        self.current_shape = None
        self.target_shape = None
        self.feedback_timer = 0
        self.feedback_text = ""
        self.feedback_color = TEXT_COLOR
        self.snap_threshold = 15  # degrees
        self.current_target_rotation = 0
        
        # Create buttons
        self.start_button = Button(CENTER_X, CENTER_Y + 100, 200, 60, "START GAME")
        self.next_button = Button(CENTER_X, SCREEN_HEIGHT - 100, 180, 50, "NEXT SHAPE")
        self.restart_button = Button(CENTER_X, SCREEN_HEIGHT - 100, 200, 60, "PLAY AGAIN")
        self.menu_button = Button(CENTER_X, SCREEN_HEIGHT - 50, 180, 50, "MAIN MENU")
        
        self.initialize_level()
    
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
    
    def initialize_level(self):
        # Generate random shape and color
        shape_type = random.choice(list(SHAPES.keys()))
        color = random.choice(SHAPE_COLORS)
        
        # Create rotatable shape
        self.current_shape = RotatableShape(shape_type, color)
        
        # Generate random target rotation (multiple of 45 degrees for clarity)
        self.current_target_rotation = random.randint(0, 7) * 45
        
        # Create target shape at target rotation
        self.target_shape = TargetShape(shape_type, color, CENTER_X, CENTER_Y + 250)
        
        # Start with random rotation
        self.current_shape.set_rotation(random.randint(0, 359))
    
    def check_match(self):
        current_rot = self.current_shape.rotation % 360
        target_rot = self.current_target_rotation % 360
        
        diff = abs(current_rot - target_rot) % 360
        diff = min(diff, 360 - diff)
        
        return diff <= self.snap_threshold
    
    def draw(self, surface):
        surface.fill(BACKGROUND)
        
        # Draw decorative background
        for i in range(100):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            size = random.randint(1, 2)
            alpha = random.randint(30, 80)
            color = (50 + random.randint(0, 50), 
                   50 + random.randint(0, 50), 
                   80 + random.randint(0, 50), alpha)
            pygame.draw.circle(surface, color, (x, y), size)
        
        # Draw title
        title_font = pygame.font.Font(None, 64)
        title = title_font.render("SHAPE ROTATOR", True, TITLE_COLOR)
        shadow = title_font.render("SHAPE ROTATOR", True, (0, 100, 150, 150))
        surface.blit(shadow, (CENTER_X - title.get_width()//2 + 3, 53))
        surface.blit(title, (CENTER_X - title.get_width()//2, 50))
        
        if self.state == "MENU":
            self.draw_menu(surface)
        elif self.state == "PLAYING":
            self.draw_game(surface)
        elif self.state == "FEEDBACK":
            self.draw_game(surface)
            self.draw_feedback(surface)
        elif self.state == "GAME_OVER":
            self.draw_results(surface)
    
    def draw_menu(self, surface):
        instruction_font = pygame.font.Font(None, 36)
        instructions = [
            "VISUOSPATIAL ROTATION TEST",
            "",
            "Instructions:",
            "1. Rotate the shape to match the target orientation",
            "2. Drag the shape or use LEFT/RIGHT arrow keys",
            "3. Press SPACE or CHECK button when aligned",
            "4. Complete 10 shapes to finish the test",
            "",
            "Cognitive Domain: Visuospatial Ability",
            "Tests mental rotation and spatial reasoning"
        ]
        
        for i, line in enumerate(instructions):
            text = instruction_font.render(line, True, TEXT_COLOR)
            surface.blit(text, (CENTER_X - text.get_width()//2, 150 + i * 40))
        
        # Update and draw start button
        mouse_pos = pygame.mouse.get_pos()
        self.start_button.update(mouse_pos)
        self.start_button.draw(surface)
    
    def draw_game(self, surface):
        # Draw stats
        stats_font = pygame.font.Font(None, 32)
        score_text = stats_font.render(f"Score: {self.score}", True, (200, 255, 200))
        level_text = stats_font.render(f"Level: {self.level}", True, (200, 200, 255))
        trials_text = stats_font.render(f"Shapes: {self.trials_completed}/{self.total_trials}", 
                                       True, (255, 255, 200))
        accuracy_text = stats_font.render(f"Accuracy: {self.calculate_accuracy():.1f}%", 
                                         True, (255, 200, 100))
        
        surface.blit(score_text, (20, 20))
        surface.blit(level_text, (20, 60))
        surface.blit(trials_text, (SCREEN_WIDTH - 200, 20))
        surface.blit(accuracy_text, (SCREEN_WIDTH - 200, 60))
        
        # Draw instructions
        instruction_font = pygame.font.Font(None, 28)
        if self.state == "PLAYING":
            instruction = "Rotate the shape to match the target orientation below"
        else:
            instruction = ""
        
        instr_text = instruction_font.render(instruction, True, TEXT_COLOR)
        surface.blit(instr_text, (CENTER_X - instr_text.get_width()//2, 120))
        
        # Draw current rotation indicator
        rot_font = pygame.font.Font(None, 36)
        current_rot = self.current_shape.rotation % 360
        rot_text = rot_font.render(f"Current: {current_rot:.0f}°", True, (200, 200, 255))
        surface.blit(rot_text, (CENTER_X - 150, CENTER_Y - 200))
        
        # Draw target rotation indicator
        target_text = rot_font.render(f"Target: {self.current_target_rotation}°", True, (255, 200, 100))
        surface.blit(target_text, (CENTER_X + 50, CENTER_Y - 200))
        
        # Draw rotation difference
        diff = abs(current_rot - self.current_target_rotation) % 360
        diff = min(diff, 360 - diff)
        diff_text = rot_font.render(f"Difference: {diff:.0f}°", True, 
                                  CORRECT_COLOR if diff <= self.snap_threshold else WRONG_COLOR)
        surface.blit(diff_text, (CENTER_X - diff_text.get_width()//2, CENTER_Y - 150))
        
        # Draw alignment guide
        guide_size = 200
        guide_rect = pygame.Rect(CENTER_X - guide_size//2, CENTER_Y - guide_size//2 - 50,
                               guide_size, guide_size)
        pygame.draw.rect(surface, GRID_COLOR, guide_rect, border_radius=20)
        pygame.draw.rect(surface, (80, 90, 120), guide_rect, 2, border_radius=20)
        
        # Draw grid lines
        grid_lines = 8
        for i in range(1, grid_lines):
            # Vertical line
            x = guide_rect.left + (guide_rect.width * i // grid_lines)
            pygame.draw.line(surface, (60, 70, 100), (x, guide_rect.top), 
                           (x, guide_rect.bottom), 1)
            # Horizontal line
            y = guide_rect.top + (guide_rect.height * i // grid_lines)
            pygame.draw.line(surface, (60, 70, 100), (guide_rect.left, y), 
                           (guide_rect.right, y), 1)
        
        # Draw center cross
        pygame.draw.line(surface, (100, 110, 150), 
                        (CENTER_X - 15, CENTER_Y - 50), 
                        (CENTER_X + 15, CENTER_Y - 50), 2)
        pygame.draw.line(surface, (100, 110, 150), 
                        (CENTER_X, CENTER_Y - 65), 
                        (CENTER_X, CENTER_Y - 35), 2)
        
        # Draw angle markers
        for angle in [0, 45, 90, 135, 180, 225, 270, 315]:
            rad = math.radians(angle)
            x1 = CENTER_X + 80 * math.cos(rad)
            y1 = CENTER_Y - 50 + 80 * math.sin(rad)
            x2 = CENTER_X + 90 * math.cos(rad)
            y2 = CENTER_Y - 50 + 90 * math.sin(rad)
            pygame.draw.line(surface, (120, 130, 180), (x1, y1), (x2, y2), 2)
            
            # Draw angle labels
            if angle % 90 == 0:
                label_font = pygame.font.Font(None, 20)
                label = label_font.render(f"{angle}°", True, (150, 160, 200))
                label_x = CENTER_X + 105 * math.cos(rad) - label.get_width()//2
                label_y = CENTER_Y - 50 + 105 * math.sin(rad) - label.get_height()//2
                surface.blit(label, (label_x, label_y))
        
        # Update and draw shapes
        if self.current_shape:
            self.current_shape.update()
            self.current_shape.draw(surface)
        
        if self.target_shape:
            self.target_shape.draw(surface)
        
        # Draw check button
        if self.state == "PLAYING":
            mouse_pos = pygame.mouse.get_pos()
            self.next_button.update(mouse_pos)
            self.next_button.draw(surface)
            
            # Draw button label
            button_font = pygame.font.Font(None, 28)
            check_text = button_font.render("CHECK ALIGNMENT", True, (255, 255, 200))
            surface.blit(check_text, (CENTER_X - check_text.get_width()//2, 
                                    SCREEN_HEIGHT - 125))
    
    def draw_feedback(self, surface):
        if self.feedback_text:
            # Semi-transparent overlay
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 100))
            surface.blit(overlay, (0, 0))
            
            # Feedback box
            feedback_font = pygame.font.Font(None, 72)
            feedback = feedback_font.render(self.feedback_text, True, self.feedback_color)
            
            box_width = feedback.get_width() + 100
            box_height = 150
            box_rect = pygame.Rect(CENTER_X - box_width//2, CENTER_Y - box_height//2,
                                 box_width, box_height)
            
            # Draw box with gradient
            for i in range(box_height):
                ratio = i / box_height
                r = int(40 * (1 - ratio) + self.feedback_color[0] * ratio * 0.3)
                g = int(45 * (1 - ratio) + self.feedback_color[1] * ratio * 0.3)
                b = int(70 * (1 - ratio) + self.feedback_color[2] * ratio * 0.3)
                pygame.draw.line(surface, (r, g, b),
                               (box_rect.left, box_rect.top + i),
                               (box_rect.right, box_rect.top + i))
            
            pygame.draw.rect(surface, (255, 255, 255, 50), box_rect, 3, border_radius=20)
            
            surface.blit(feedback, (CENTER_X - feedback.get_width()//2, 
                                  CENTER_Y - feedback.get_height()//2))
            
            # Draw next instruction
            instruction_font = pygame.font.Font(None, 32)
            instruction = instruction_font.render("Click NEXT to continue", True, TEXT_COLOR)
            surface.blit(instruction, (CENTER_X - instruction.get_width()//2,
                                     CENTER_Y + 60))
    
    def draw_results(self, surface):
        # Draw results dashboard
        dashboard_font = pygame.font.Font(None, 72)
        dashboard = dashboard_font.render("RESULTS DASHBOARD", True, TITLE_COLOR)
        surface.blit(dashboard, (CENTER_X - dashboard.get_width()//2, 80))
        
        stats_font = pygame.font.Font(None, 36)
        
        # Calculate metrics
        accuracy = self.calculate_accuracy()
        avg_reaction_time = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
        
        # Draw metrics in two columns
        left_stats = [
            f"Final Score: {self.score}",
            f"Accuracy: {accuracy:.1f}%",
            f"Correct: {self.correct_count}/{self.total_trials}",
            f"Errors: {self.error_count}",
        ]
        
        right_stats = [
            f"Avg Reaction Time: {avg_reaction_time:.0f}ms" if self.reaction_times else "Avg Reaction Time: N/A",
            f"Total Time: {self.completion_time:.1f}s",
            f"User ID: {self.user_id}",
            f"Attempt: {self.attempt_no}",
        ]
        
        # Draw left column
        for i, stat in enumerate(left_stats):
            stat_text = stats_font.render(stat, True, TEXT_COLOR)
            surface.blit(stat_text, (CENTER_X - 300, 200 + i * 60))
        
        # Draw right column
        for i, stat in enumerate(right_stats):
            stat_text = stats_font.render(stat, True, TEXT_COLOR)
            surface.blit(stat_text, (CENTER_X + 100, 200 + i * 60))
        
        # Draw performance rating
        rating_font = pygame.font.Font(None, 48)
        if accuracy >= 90:
            rating = "EXCELLENT"
            rating_color = CORRECT_COLOR
        elif accuracy >= 75:
            rating = "GOOD"
            rating_color = (255, 200, 100)
        elif accuracy >= 60:
            rating = "FAIR"
            rating_color = (255, 150, 50)
        else:
            rating = "NEEDS PRACTICE"
            rating_color = WRONG_COLOR
        
        rating_text = rating_font.render(f"Performance: {rating}", True, rating_color)
        surface.blit(rating_text, (CENTER_X - rating_text.get_width()//2, 500))
        
        # Draw buttons
        mouse_pos = pygame.mouse.get_pos()
        self.restart_button.update(mouse_pos)
        self.menu_button.update(mouse_pos)
        
        self.restart_button.draw(surface)
        self.menu_button.draw(surface)
    
    def calculate_accuracy(self):
        total_attempts = self.correct_count + self.error_count
        if total_attempts > 0:
            return (self.correct_count / total_attempts) * 100
        return 0
    
    def save_results(self):
        accuracy = self.calculate_accuracy()
        avg_reaction_time = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
        
        data = {
            'user_id': self.user_id,
            'game_id': 'Shape_Rotator',
            'cognitive_domain': 'Visuospatial Ability',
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
    
    def next_trial(self):
        if self.trials_completed >= self.total_trials:
            self.completion_time = time.time() - self.start_time
            self.save_results()
            self.state = "GAME_OVER"
        else:
            self.initialize_level()
            self.state = "PLAYING"
    
    def run(self):
        running = True
        clock = pygame.time.Clock()
        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Shape Rotator - Visuospatial Assessment")
        
        mouse_pressed = False
        
        while running:
            mouse_pos = pygame.mouse.get_pos()
            mouse_clicked = False
            
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    
                    elif event.key == pygame.K_SPACE:
                        if self.state == "MENU":
                            self.state = "PLAYING"
                            self.start_time = time.time()
                        elif self.state == "PLAYING":
                            # Check alignment
                            reaction_time = (time.time() - self.start_time) * 1000 / self.total_trials
                            self.reaction_times.append(reaction_time)
                            
                            if self.check_match():
                                self.correct_count += 1
                                self.score += 100
                                self.current_shape.glow_alpha = 200
                                self.current_shape.create_match_particles()
                                self.feedback_text = "CORRECT!"
                                self.feedback_color = CORRECT_COLOR
                            else:
                                self.error_count += 1
                                self.score = max(0, self.score - 50)
                                self.feedback_text = "TRY AGAIN"
                                self.feedback_color = WRONG_COLOR
                            
                            self.trials_completed += 1
                            self.state = "FEEDBACK"
                            self.feedback_timer = 60
                    
                    elif event.key == pygame.K_LEFT and self.state == "PLAYING":
                        self.current_shape.rotate_by(-15)
                    elif event.key == pygame.K_RIGHT and self.state == "PLAYING":
                        self.current_shape.rotate_by(15)
                    elif event.key == pygame.K_UP and self.state == "PLAYING":
                        self.current_shape.rotate_by(45)
                    elif event.key == pygame.K_DOWN and self.state == "PLAYING":
                        self.current_shape.rotate_by(-45)
                
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_clicked = True
                    mouse_pressed = True
                    
                    if self.state == "MENU":
                        if self.start_button.check_click(mouse_pos, mouse_clicked):
                            self.state = "PLAYING"
                            self.start_time = time.time()
                    
                    elif self.state == "PLAYING":
                        # Check if clicking on rotation handle
                        if self.current_shape:
                            handle_angle = math.radians(self.current_shape.rotation + 90)
                            handle_x = self.current_shape.x + (self.current_shape.size // 2 + 30) * math.cos(handle_angle)
                            handle_y = self.current_shape.y + (self.current_shape.size // 2 + 30) * math.sin(handle_angle)
                            handle_distance = math.sqrt((mouse_pos[0] - handle_x)**2 + (mouse_pos[1] - handle_y)**2)
                            
                            if handle_distance <= 25:  # Within handle radius
                                self.current_shape.start_drag(mouse_pos)
                            elif self.next_button.check_click(mouse_pos, mouse_clicked):
                                # Check alignment
                                reaction_time = (time.time() - self.start_time) * 1000 / self.total_trials
                                self.reaction_times.append(reaction_time)
                                
                                if self.check_match():
                                    self.correct_count += 1
                                    self.score += 100
                                    self.current_shape.glow_alpha = 200
                                    self.current_shape.create_match_particles()
                                    self.feedback_text = "CORRECT!"
                                    self.feedback_color = CORRECT_COLOR
                                else:
                                    self.error_count += 1
                                    self.score = max(0, self.score - 50)
                                    self.feedback_text = "TRY AGAIN"
                                    self.feedback_color = WRONG_COLOR
                                
                                self.trials_completed += 1
                                self.state = "FEEDBACK"
                                self.feedback_timer = 60
                    
                    elif self.state == "FEEDBACK":
                        if self.next_button.check_click(mouse_pos, mouse_clicked):
                            self.next_trial()
                    
                    elif self.state == "GAME_OVER":
                        if self.restart_button.check_click(mouse_pos, mouse_clicked):
                            self.__init__()
                            self.attempt_no += 1
                            self.state = "PLAYING"
                            self.start_time = time.time()
                        elif self.menu_button.check_click(mouse_pos, mouse_clicked):
                            self.__init__()  # Reset to menu
                
                elif event.type == pygame.MOUSEBUTTONUP:
                    mouse_pressed = False
                    if self.current_shape:
                        self.current_shape.stop_drag()
                
                elif event.type == pygame.MOUSEMOTION:
                    if mouse_pressed and self.current_shape and self.current_shape.is_dragging:
                        self.current_shape.update_drag(mouse_pos)
            
            # Update feedback timer
            if self.state == "FEEDBACK":
                self.feedback_timer -= 1
                if self.feedback_timer <= 0:
                    self.next_trial()
            
            # Draw everything
            self.draw(screen)
            
            # Update buttons
            if self.state == "FEEDBACK":
                self.next_button.update(mouse_pos)
                self.next_button.draw(screen)
            
            pygame.display.flip()
            clock.tick(60)
        
        pygame.quit()

# Run the game
if __name__ == "__main__":
    game = ShapeRotatorGame()
    game.run()
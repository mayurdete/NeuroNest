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
BACKGROUND = (25, 30, 50)
TITLE_COLOR = (180, 220, 255)
TEXT_COLOR = (230, 230, 255)
BUTTON_COLOR = (70, 120, 200)
BUTTON_HOVER_COLOR = (90, 150, 230)
CORRECT_COLOR = (100, 255, 150)
WRONG_COLOR = (255, 100, 120)
HIGHLIGHT_COLOR = (255, 255, 200)
STORY_BG_COLOR = (35, 40, 70)
OPTION_BG_COLOR = (40, 45, 75)
SELECTED_COLOR = (60, 100, 180)

# Story database
STORIES = [
    {
        "title": "The Market Trip",
        "content": "Sarah went to the market to buy fruits. She bought 3 apples, 2 oranges, and 1 watermelon. On her way home, she met her friend Tom who was walking his dog. They talked for 5 minutes before Sarah continued home.",
        "questions": [
            {"question": "Where did Sarah go?", "options": ["Market", "Park", "School", "Office"], "correct": 0},
            {"question": "How many apples did she buy?", "options": ["2", "3", "4", "5"], "correct": 1},
            {"question": "Who did she meet on the way?", "options": ["Her brother", "Her friend Tom", "Her teacher", "No one"], "correct": 1},
            {"question": "What was Tom doing?", "options": ["Riding a bike", "Walking his dog", "Shopping", "Running"], "correct": 1},
            {"question": "How long did they talk?", "options": ["2 minutes", "5 minutes", "10 minutes", "15 minutes"], "correct": 1}
        ]
    },
    {
        "title": "The Library Visit",
        "content": "John visited the library on Monday afternoon. He borrowed 2 mystery novels and 1 science book. The librarian, Mrs. Smith, reminded him that books are due in 2 weeks. John saw his classmate Lisa studying at table number 5.",
        "questions": [
            {"question": "When did John visit the library?", "options": ["Monday morning", "Monday afternoon", "Tuesday", "Friday"], "correct": 1},
            {"question": "How many books did he borrow?", "options": ["2", "3", "4", "5"], "correct": 1},
            {"question": "What was the librarian's name?", "options": ["Mrs. Smith", "Mr. Brown", "Ms. Johnson", "Dr. Wilson"], "correct": 0},
            {"question": "When are books due?", "options": ["1 week", "2 weeks", "3 weeks", "4 weeks"], "correct": 1},
            {"question": "Where was Lisa sitting?", "options": ["Near window", "Table 3", "Table 5", "At reception"], "correct": 2}
        ]
    },
    {
        "title": "The Beach Day",
        "content": "The Miller family went to Sunset Beach on a sunny Saturday. They arrived at 10 AM and stayed until 4 PM. Dad built a sandcastle while mom read a magazine. Their children, Emma and Ben, collected 12 seashells and played with a red ball.",
        "questions": [
            {"question": "Which beach did they visit?", "options": ["Sunset Beach", "Ocean View", "Sandy Shore", "Blue Bay"], "correct": 0},
            {"question": "What time did they arrive?", "options": ["9 AM", "10 AM", "11 AM", "12 PM"], "correct": 1},
            {"question": "What did dad build?", "options": ["Sandcastle", "Bonfire", "Beach umbrella", "Nothing"], "correct": 0},
            {"question": "How many seashells did children collect?", "options": ["10", "12", "15", "8"], "correct": 1},
            {"question": "What color was the ball?", "options": ["Blue", "Red", "Yellow", "Green"], "correct": 1}
        ]
    },
    {
        "title": "The Doctor Appointment",
        "content": "Mr. Wilson had a doctor's appointment at 2:30 PM on Thursday. He waited 15 minutes in the waiting room before seeing Dr. Evans. The doctor prescribed medication to be taken twice daily after meals. His next appointment was scheduled for one month later.",
        "questions": [
            {"question": "What time was the appointment?", "options": ["2:00 PM", "2:30 PM", "3:00 PM", "3:30 PM"], "correct": 1},
            {"question": "How long did he wait?", "options": ["10 minutes", "15 minutes", "20 minutes", "30 minutes"], "correct": 1},
            {"question": "What was the doctor's name?", "options": ["Dr. Evans", "Dr. Brown", "Dr. Miller", "Dr. Wilson"], "correct": 0},
            {"question": "How often should medicine be taken?", "options": ["Once daily", "Twice daily", "Three times", "As needed"], "correct": 1},
            {"question": "When was next appointment?", "options": ["2 weeks", "1 month", "6 weeks", "2 months"], "correct": 1}
        ]
    }
]

class Particle:
    def __init__(self, x, y, color, text=None):
        self.x = x
        self.y = y
        self.color = color
        self.text = text
        self.size = random.randint(3, 8)
        self.speed_x = random.uniform(-1.5, 1.5)
        self.speed_y = random.uniform(-2, 0.5)
        self.life = 100
        self.rotation = random.uniform(0, 360)
        self.rotation_speed = random.uniform(-2, 2)
        self.alpha = 255
    
    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.life -= 1.5
        self.size = max(0, self.size - 0.04)
        self.rotation += self.rotation_speed
        self.alpha = max(0, self.alpha - 2.5)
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
            # Shape particle
            for i in range(2, 0, -1):
                glow_size = int(self.size * (1 + i * 0.4))
                glow_alpha = alpha // (i * 3)
                color_with_alpha = (*self.color[:3], glow_alpha)
                pygame.gfxdraw.filled_circle(surface, int(self.x), int(self.y), 
                                           glow_size, color_with_alpha)
            
            color_with_alpha = (*self.color[:3], alpha)
            pygame.gfxdraw.filled_circle(surface, int(self.x), int(self.y), 
                                       int(self.size), color_with_alpha)
            pygame.gfxdraw.aacircle(surface, int(self.x), int(self.y), 
                                  int(self.size), color_with_alpha)

class StoryCard:
    def __init__(self, x, y, width, height, title, content):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.title = title
        self.content = content
        self.scroll_offset = 0
        self.scroll_speed = 2
        self.particles = []
        self.reveal_progress = 0
        self.reveal_speed = 0.02
        self.typing_index = 0
        self.typing_speed = 1
        self.current_char = 0
    
    def update(self):
        # Update reveal animation
        if self.reveal_progress < 1.0:
            self.reveal_progress = min(1.0, self.reveal_progress + self.reveal_speed)
        
        # Update typing animation
        if self.typing_index < len(self.content):
            self.typing_index += self.typing_speed
            if int(self.typing_index) > self.current_char:
                self.current_char = int(self.typing_index)
                # Create typing particle for some characters
                if random.random() < 0.1 and self.current_char < len(self.content):
                    char = self.content[self.current_char]
                    if char.isalpha():
                        self.create_typing_particle(char)
        
        # Update particles
        self.particles = [p for p in self.particles if p.update()]
    
    def create_typing_particle(self, char):
        x = self.x - self.width//2 + random.randint(50, self.width - 50)
        y = self.y - self.height//2 + random.randint(50, self.height - 50)
        
        color = random.choice([
            (100, 200, 255),  # Light blue
            (255, 200, 100),  # Light yellow
            (200, 255, 150),  # Light green
        ])
        
        self.particles.append(Particle(x, y, color, char))
    
    def draw(self, surface):
        # Calculate reveal height
        reveal_height = int(self.height * self.reveal_progress)
        
        # Draw card background with gradient
        card_rect = pygame.Rect(
            int(self.x - self.width//2),
            int(self.y - self.height//2),
            self.width,
            reveal_height
        )
        
        # Main gradient background
        for i in range(reveal_height):
            ratio = i / reveal_height
            r = int(STORY_BG_COLOR[0] * (0.8 + ratio * 0.2))
            g = int(STORY_BG_COLOR[1] * (0.8 + ratio * 0.2))
            b = int(STORY_BG_COLOR[2] * (0.8 + ratio * 0.2))
            pygame.draw.line(surface, (r, g, b),
                           (card_rect.left, card_rect.top + i),
                           (card_rect.right, card_rect.top + i))
        
        # Draw border
        border_color = (100, 150, 220) if self.reveal_progress >= 1.0 else (80, 100, 150)
        pygame.draw.rect(surface, border_color, card_rect, 3, border_radius=20)
        
        # Draw title
        title_font = pygame.font.Font(None, 42)
        title_text = title_font.render(self.title, True, TITLE_COLOR)
        surface.blit(title_text, (self.x - title_text.get_width()//2, 
                                card_rect.top + 20))
        
        # Draw decorative underline
        underline_width = min(title_text.get_width() + 40, self.width - 40)
        underline_rect = pygame.Rect(self.x - underline_width//2, 
                                   card_rect.top + 65,
                                   underline_width, 3)
        pygame.draw.rect(surface, (100, 150, 220, 150), underline_rect, border_radius=2)
        
        # Draw story content with word wrap
        content_font = pygame.font.Font(None, 28)
        words = self.content.split(' ')
        lines = []
        current_line = ""
        
        # Calculate visible text based on typing animation
        visible_text = self.content[:int(self.typing_index)]
        visible_words = visible_text.split(' ')
        
        for word in visible_words:
            test_line = current_line + word + " "
            if content_font.size(test_line)[0] < self.width - 80:
                current_line = test_line
            else:
                lines.append(current_line)
                current_line = word + " "
        
        if current_line:
            lines.append(current_line)
        
        # Draw lines
        line_height = 35
        start_y = card_rect.top + 90
        
        for i, line in enumerate(lines):
            if start_y + i * line_height < card_rect.bottom - 30:
                # Draw text with shadow
                shadow = content_font.render(line, True, (0, 0, 0, 100))
                surface.blit(shadow, (self.x - shadow.get_width()//2 + 1, 
                                    start_y + i * line_height + 1))
                
                text = content_font.render(line, True, TEXT_COLOR)
                surface.blit(text, (self.x - text.get_width()//2, 
                                  start_y + i * line_height))
        
        # Draw reading progress
        if self.typing_index < len(self.content):
            progress = self.typing_index / len(self.content)
            progress_width = self.width - 100
            progress_rect = pygame.Rect(self.x - progress_width//2,
                                      card_rect.bottom - 40,
                                      int(progress_width * progress), 8)
            
            # Progress bar gradient
            for i in range(progress_rect.width):
                ratio = i / progress_rect.width if progress_rect.width > 0 else 0
                r = int(100 + ratio * 155)
                g = int(150 + ratio * 105)
                b = 255
                pygame.draw.line(surface, (r, g, b),
                               (progress_rect.left + i, progress_rect.top),
                               (progress_rect.left + i, progress_rect.bottom))
            
            # Progress bar background
            bg_rect = pygame.Rect(self.x - progress_width//2,
                                card_rect.bottom - 40,
                                progress_width, 8)
            pygame.draw.rect(surface, (50, 60, 100), bg_rect, border_radius=4)
            pygame.draw.rect(surface, (80, 100, 150), bg_rect, 1, border_radius=4)
            
            # Reading text
            reading_font = pygame.font.Font(None, 22)
            reading_text = reading_font.render("Story unfolding...", True, (180, 200, 255))
            surface.blit(reading_text, (self.x - reading_text.get_width()//2,
                                      card_rect.bottom - 55))
        
        # Draw particles
        for particle in self.particles:
            particle.draw(surface)

class QuestionCard:
    def __init__(self, x, y, width, height, question_data, question_num, total_questions):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.question = question_data["question"]
        self.options = question_data["options"]
        self.correct_index = question_data["correct"]
        self.selected_option = None
        self.question_num = question_num
        self.total_questions = total_questions
        self.reveal_progress = 0
        self.reveal_speed = 0.03
        self.particles = []
        self.pulse = 0
    
    def update(self):
        if self.reveal_progress < 1.0:
            self.reveal_progress = min(1.0, self.reveal_progress + self.reveal_speed)
        
        self.pulse += 0.05
        self.particles = [p for p in self.particles if p.update()]
    
    def select_option(self, index):
        self.selected_option = index
        
        # Create feedback particles
        if index == self.correct_index:
            color = CORRECT_COLOR
            for _ in range(15):
                self.particles.append(Particle(
                    self.x + random.randint(-self.width//4, self.width//4),
                    self.y + random.randint(-self.height//4, self.height//4),
                    color
                ))
        else:
            color = WRONG_COLOR
            for _ in range(10):
                self.particles.append(Particle(
                    self.x,
                    self.y,
                    color
                ))
        
        return index == self.correct_index
    
    def draw(self, surface):
        # Calculate reveal height
        reveal_height = int(self.height * self.reveal_progress)
        
        # Draw question card
        card_rect = pygame.Rect(
            int(self.x - self.width//2),
            int(self.y - self.height//2),
            self.width,
            reveal_height
        )
        
        # Gradient background
        for i in range(reveal_height):
            ratio = i / reveal_height
            r = int(OPTION_BG_COLOR[0] * (0.7 + ratio * 0.3))
            g = int(OPTION_BG_COLOR[1] * (0.7 + ratio * 0.3))
            b = int(OPTION_BG_COLOR[2] * (0.7 + ratio * 0.3))
            pygame.draw.line(surface, (r, g, b),
                           (card_rect.left, card_rect.top + i),
                           (card_rect.right, card_rect.top + i))
        
        # Draw border
        border_color = (120, 170, 230)
        pygame.draw.rect(surface, border_color, card_rect, 2, border_radius=15)
        
        # Draw question number
        num_font = pygame.font.Font(None, 32)
        num_text = num_font.render(f"Question {self.question_num}/{self.total_questions}", 
                                  True, (255, 255, 200))
        surface.blit(num_text, (self.x - num_text.get_width()//2, card_rect.top + 20))
        
        # Draw question
        question_font = pygame.font.Font(None, 36)
        question_text = question_font.render(self.question, True, TEXT_COLOR)
        surface.blit(question_text, (self.x - question_text.get_width()//2, 
                                   card_rect.top + 60))
        
        # Draw options
        option_font = pygame.font.Font(None, 30)
        option_height = 50
        option_spacing = 10
        start_y = card_rect.top + 120
        
        for i, option in enumerate(self.options):
            option_y = start_y + i * (option_height + option_spacing)
            
            # Option background
            option_rect = pygame.Rect(self.x - self.width//2 + 40,
                                    option_y,
                                    self.width - 80,
                                    option_height)
            
            # Determine option color
            if self.selected_option == i:
                option_color = SELECTED_COLOR
                # Pulsing effect for selected option
                pulse_factor = 1 + 0.05 * abs(math.sin(self.pulse))
                border_width = int(3 * pulse_factor)
            else:
                option_color = (50, 60, 100)
                border_width = 2
            
            # Draw option background
            pygame.draw.rect(surface, option_color, option_rect, border_radius=10)
            pygame.draw.rect(surface, (100, 120, 180), option_rect, border_width, border_radius=10)
            
            # Draw option letter
            letter_font = pygame.font.Font(None, 28)
            letter = chr(65 + i)  # A, B, C, D
            letter_text = letter_font.render(f"{letter}.", True, (255, 255, 200))
            surface.blit(letter_text, (option_rect.left + 15, 
                                     option_rect.centery - letter_text.get_height()//2))
            
            # Draw option text
            option_display = option_font.render(option, True, TEXT_COLOR)
            surface.blit(option_display, (option_rect.left + 50,
                                        option_rect.centery - option_display.get_height()//2))
            
            # Draw correct/incorrect indicator if selected
            if self.selected_option is not None:
                if i == self.correct_index:
                    # Green check for correct answer
                    check_font = pygame.font.Font(None, 36)
                    check_text = check_font.render("✓", True, CORRECT_COLOR)
                    surface.blit(check_text, (option_rect.right - 40,
                                            option_rect.centery - check_text.get_height()//2))
                elif i == self.selected_option and i != self.correct_index:
                    # Red X for wrong selection
                    cross_font = pygame.font.Font(None, 36)
                    cross_text = cross_font.render("✗", True, WRONG_COLOR)
                    surface.blit(cross_text, (option_rect.right - 40,
                                            option_rect.centery - cross_text.get_height()//2))
        
        # Draw particles
        for particle in self.particles:
            particle.draw(surface)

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

class StoryRecallGame:
    def __init__(self):
        self.state = "MENU"  # MENU, STORY, QUESTIONS, FEEDBACK, RESULTS
        self.current_story = None
        self.story_card = None
        self.question_cards = []
        self.current_question = 0
        self.score = 0
        self.correct_count = 0
        self.total_questions = 0
        self.start_time = 0
        self.completion_time = 0
        self.reaction_times = []
        self.user_id = self.get_user_id()
        self.attempt_no = 1
        self.story_timer = 0
        self.max_story_time = 45  # seconds to read story
        self.question_start_time = 0
        
        # Create buttons
        self.start_button = Button(CENTER_X, CENTER_Y + 100, 200, 60, "START TEST")
        self.continue_button = Button(CENTER_X, SCREEN_HEIGHT - 100, 200, 50, "CONTINUE")
        self.next_button = Button(CENTER_X, SCREEN_HEIGHT - 100, 150, 50, "NEXT")
        self.submit_button = Button(CENTER_X, SCREEN_HEIGHT - 100, 180, 50, "SUMIT ANSWER")
        self.restart_button = Button(CENTER_X, SCREEN_HEIGHT - 100, 200, 60, "TAKE TEST AGAIN")
        self.menu_button = Button(CENTER_X, SCREEN_HEIGHT - 50, 180, 50, "MAIN MENU")
        
        self.selected_story = None
    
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
    
    def start_test(self):
        self.selected_story = random.choice(STORIES)
        self.current_story = self.selected_story
        
        # Create story card
        self.story_card = StoryCard(CENTER_X, CENTER_Y - 50, 800, 400,
                                  self.current_story["title"],
                                  self.current_story["content"])
        
        # Initialize question cards
        self.question_cards = []
        self.total_questions = len(self.current_story["questions"])
        for i, question_data in enumerate(self.current_story["questions"]):
            question_card = QuestionCard(CENTER_X, CENTER_Y - 30, 800, 500,
                                       question_data, i + 1, self.total_questions)
            self.question_cards.append(question_card)
        
        self.state = "STORY"
        self.start_time = time.time()
        self.story_timer = self.max_story_time
    
    def draw(self, surface):
        surface.fill(BACKGROUND)
        
        # Draw decorative background elements
        for i in range(200):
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
        title = title_font.render("STORY RECALL", True, TITLE_COLOR)
        shadow = title_font.render("STORY RECALL", True, (0, 80, 150, 150))
        surface.blit(shadow, (CENTER_X - title.get_width()//2 + 3, 53))
        surface.blit(title, (CENTER_X - title.get_width()//2, 50))
        
        if self.state == "MENU":
            self.draw_menu(surface)
        elif self.state == "STORY":
            self.draw_story(surface)
        elif self.state == "QUESTIONS":
            self.draw_questions(surface)
        elif self.state == "FEEDBACK":
            self.draw_feedback(surface)
        elif self.state == "RESULTS":
            self.draw_results(surface)
    
    def draw_menu(self, surface):
        instruction_font = pygame.font.Font(None, 36)
        instructions = [
            "VERBAL MEMORY ASSESSMENT",
            "",
            "Instructions:",
            "1. Read the story carefully",
            "2. You have 45 seconds to memorize details",
            "3. Answer 5 questions about the story",
            "4. Select the correct answer for each question",
            "",
            "Cognitive Domain: Verbal Recall & Episodic Memory",
            "Tests ability to remember and recall verbal information"
        ]
        
        for i, line in enumerate(instructions):
            text = instruction_font.render(line, True, TEXT_COLOR)
            surface.blit(text, (CENTER_X - text.get_width()//2, 150 + i * 40))
        
        # Update and draw start button
        mouse_pos = pygame.mouse.get_pos()
        self.start_button.update(mouse_pos)
        self.start_button.draw(surface)
    
    def draw_story(self, surface):
        # Draw timer
        timer_font = pygame.font.Font(None, 36)
        remaining_time = max(0, self.story_timer)
        timer_text = timer_font.render(f"Time remaining: {remaining_time:.0f}s", 
                                      True, (255, 200, 100))
        surface.blit(timer_text, (CENTER_X - timer_text.get_width()//2, 120))
        
        # Draw instructions
        instruction_font = pygame.font.Font(None, 28)
        instruction = "Read and remember this story. You'll be asked questions about it."
        instr_text = instruction_font.render(instruction, True, TEXT_COLOR)
        surface.blit(instr_text, (CENTER_X - instr_text.get_width()//2, 160))
        
        # Update and draw story card
        if self.story_card:
            self.story_card.update()
            self.story_card.draw(surface)
        
        # Draw continue button when story is fully revealed
        if self.story_card and self.story_card.reveal_progress >= 1.0:
            mouse_pos = pygame.mouse.get_pos()
            self.continue_button.update(mouse_pos)
            self.continue_button.draw(surface)
    
    def draw_questions(self, surface):
        # Draw progress
        progress_font = pygame.font.Font(None, 32)
        progress = self.current_question + 1
        progress_text = progress_font.render(f"Question {progress}/{self.total_questions}", 
                                           True, (255, 255, 200))
        surface.blit(progress_text, (CENTER_X - progress_text.get_width()//2, 120))
        
        # Draw score so far
        score_text = progress_font.render(f"Score: {self.score}", True, (200, 255, 200))
        surface.blit(score_text, (20, 20))
        
        # Draw current question
        if self.current_question < len(self.question_cards):
            question_card = self.question_cards[self.current_question]
            question_card.update()
            question_card.draw(surface)
            
            # Draw submit/next button
            mouse_pos = pygame.mouse.get_pos()
            if question_card.selected_option is not None:
                self.next_button.update(mouse_pos)
                self.next_button.draw(surface)
            else:
                self.submit_button.update(mouse_pos)
                self.submit_button.draw(surface)
    
    def draw_feedback(self, surface):
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))
        surface.blit(overlay, (0, 0))
        
        feedback_font = pygame.font.Font(None, 72)
        
        if self.correct_count == self.total_questions:
            feedback_text = "PERFECT SCORE!"
            feedback_color = CORRECT_COLOR
        elif self.correct_count >= self.total_questions * 0.7:
            feedback_text = "WELL DONE!"
            feedback_color = (255, 200, 100)
        elif self.correct_count >= self.total_questions * 0.5:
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
        score_text = score_font.render(f"Score: {self.score}  ({self.correct_count}/{self.total_questions} correct)", 
                                      True, TEXT_COLOR)
        surface.blit(score_text, (CENTER_X - score_text.get_width()//2,
                                CENTER_Y + 20))
        
        # Draw continue button
        mouse_pos = pygame.mouse.get_pos()
        self.continue_button.update(mouse_pos)
        self.continue_button.draw(surface)
        
        # Draw button label
        button_font = pygame.font.Font(None, 28)
        continue_text = button_font.render("Click to see detailed results", True, (255, 255, 200))
        surface.blit(continue_text, (CENTER_X - continue_text.get_width()//2,
                                   SCREEN_HEIGHT - 130))
    
    def draw_results(self, surface):
        # Draw results dashboard
        dashboard_font = pygame.font.Font(None, 72)
        dashboard = dashboard_font.render("MEMORY ASSESSMENT RESULTS", True, TITLE_COLOR)
        surface.blit(dashboard, (CENTER_X - dashboard.get_width()//2, 80))
        
        stats_font = pygame.font.Font(None, 36)
        
        # Calculate metrics
        accuracy = (self.correct_count / self.total_questions) * 100 if self.total_questions > 0 else 0
        avg_reaction_time = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
        
        # Draw metrics
        left_stats = [
            f"Final Score: {self.score}",
            f"Accuracy: {accuracy:.1f}%",
            f"Correct Answers: {self.correct_count}/{self.total_questions}",
            f"Story: {self.selected_story['title']}",
        ]
        
        right_stats = [
            f"Avg Response Time: {avg_reaction_time:.0f}ms" if self.reaction_times else "Avg Response Time: N/A",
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
            rating = "EXCELLENT MEMORY"
            rating_color = CORRECT_COLOR
        elif accuracy >= 75:
            rating = "GOOD RECALL"
            rating_color = (255, 200, 100)
        elif accuracy >= 60:
            rating = "FAIR MEMORY"
            rating_color = (255, 150, 50)
        else:
            rating = "NEEDS IMPROVEMENT"
            rating_color = WRONG_COLOR
        
        rating_text = rating_font.render(f"Assessment: {rating}", True, rating_color)
        surface.blit(rating_text, (CENTER_X - rating_text.get_width()//2, 500))
        
        # Draw cognitive domain info
        domain_font = pygame.font.Font(None, 28)
        domain_text = domain_font.render("Cognitive Domain: Verbal Recall & Episodic Memory", 
                                       True, (200, 200, 255))
        surface.blit(domain_text, (CENTER_X - domain_text.get_width()//2, 560))
        
        # Draw buttons
        mouse_pos = pygame.mouse.get_pos()
        self.restart_button.update(mouse_pos)
        self.menu_button.update(mouse_pos)
        
        self.restart_button.draw(surface)
        self.menu_button.draw(surface)
    
    def save_results(self):
        accuracy = (self.correct_count / self.total_questions) * 100 if self.total_questions > 0 else 0
        avg_reaction_time = sum(self.reaction_times) / len(self.reaction_times) if self.reaction_times else 0
        
        data = {
            'user_id': self.user_id,
            'game_id': 'Story_Recall',
            'cognitive_domain': 'Verbal Memory',
            'attempt_no': self.attempt_no,
            'accuracy': round(accuracy, 2),
            'reaction_time_ms': round(avg_reaction_time, 2),
            'completion_time_sec': round(self.completion_time, 2),
            'error_count': self.total_questions - self.correct_count,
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
        pygame.display.set_caption("Story Recall - Verbal Memory Assessment")
        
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
                            self.start_test()
                        elif self.state == "STORY" and self.story_card and self.story_card.reveal_progress >= 1.0:
                            self.state = "QUESTIONS"
                            self.question_start_time = time.time()
                        elif self.state == "QUESTIONS":
                            current_card = self.question_cards[self.current_question]
                            if current_card.selected_option is not None and self.current_question < len(self.question_cards) - 1:
                                self.current_question += 1
                                self.question_start_time = time.time()
                            elif current_card.selected_option is not None:
                                self.completion_time = time.time() - self.start_time
                                self.state = "FEEDBACK"
                    
                    elif event.key in [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4] and self.state == "QUESTIONS":
                        if self.current_question < len(self.question_cards):
                            option_index = event.key - pygame.K_1  # 0, 1, 2, 3
                            if 0 <= option_index < 4:
                                current_card = self.question_cards[self.current_question]
                                if current_card.selected_option is None:
                                    # Record reaction time
                                    reaction_time = (time.time() - self.question_start_time) * 1000
                                    self.reaction_times.append(reaction_time)
                                    
                                    # Check answer
                                    is_correct = current_card.select_option(option_index)
                                    if is_correct:
                                        self.correct_count += 1
                                        self.score += 100
                                    else:
                                        self.score = max(0, self.score - 25)
                
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_clicked = True
                    
                    if self.state == "MENU":
                        if self.start_button.check_click(mouse_pos, mouse_clicked):
                            self.start_test()
                    
                    elif self.state == "STORY":
                        if self.continue_button.check_click(mouse_pos, mouse_clicked):
                            if self.story_card and self.story_card.reveal_progress >= 1.0:
                                self.state = "QUESTIONS"
                                self.question_start_time = time.time()
                    
                    elif self.state == "QUESTIONS":
                        if self.current_question < len(self.question_cards):
                            current_card = self.question_cards[self.current_question]
                            
                            # Check if clicking on an option
                            option_height = 50
                            option_spacing = 10
                            start_y = CENTER_Y - 30 - 250 + 120  # Adjusted for card position
                            
                            for i in range(4):
                                option_y = start_y + i * (option_height + option_spacing)
                                option_rect = pygame.Rect(CENTER_X - 400 + 40,
                                                        option_y,
                                                        720,  # 800 - 80
                                                        option_height)
                                
                                if option_rect.collidepoint(mouse_pos) and current_card.selected_option is None:
                                    # Record reaction time
                                    reaction_time = (time.time() - self.question_start_time) * 1000
                                    self.reaction_times.append(reaction_time)
                                    
                                    # Check answer
                                    is_correct = current_card.select_option(i)
                                    if is_correct:
                                        self.correct_count += 1
                                        self.score += 100
                                    else:
                                        self.score = max(0, self.score - 25)
                                    break
                            
                            # Check button clicks
                            if current_card.selected_option is None:
                                if self.submit_button.check_click(mouse_pos, mouse_clicked):
                                    # Auto-submit if no selection
                                    if current_card.selected_option is None:
                                        # Record as wrong answer with max time
                                        self.reaction_times.append(30000)  # 30 seconds penalty
                                        current_card.select_option(-1)  # Force no selection
                                        self.score = max(0, self.score - 50)
                            else:
                                if self.next_button.check_click(mouse_pos, mouse_clicked):
                                    if self.current_question < len(self.question_cards) - 1:
                                        self.current_question += 1
                                        self.question_start_time = time.time()
                                    else:
                                        self.completion_time = time.time() - self.start_time
                                        self.state = "FEEDBACK"
                    
                    elif self.state == "FEEDBACK":
                        if self.continue_button.check_click(mouse_pos, mouse_clicked):
                            self.state = "RESULTS"
                            self.save_results()
                    
                    elif self.state == "RESULTS":
                        if self.restart_button.check_click(mouse_pos, mouse_clicked):
                            self.__init__()
                            self.attempt_no += 1
                            self.start_test()
                        elif self.menu_button.check_click(mouse_pos, mouse_clicked):
                            self.__init__()  # Reset to menu
            
            # Update timers
            if self.state == "STORY":
                self.story_timer -= 1/60  # Decrease by 1 second per 60 frames
                if self.story_timer <= 0:
                    self.state = "QUESTIONS"
                    self.question_start_time = time.time()
            
            # Draw everything
            self.draw(screen)
            
            pygame.display.flip()
            clock.tick(60)
        
        pygame.quit()

# Run the game
if __name__ == "__main__":
    game = StoryRecallGame()
    game.run()
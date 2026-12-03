import pygame
import sys
import random
import time
import pyttsx3
import math
import csv
from pygame import gfxdraw
from datetime import datetime

# Initialize pygame
pygame.init()
pygame.font.init()

# Initialize the text-to-speech engine
engine = pyttsx3.init()
engine.setProperty('rate', 150)
engine.setProperty('volume', 0.9)

# Screen dimensions
WIDTH, HEIGHT = 1000, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Word List Recall Memory Game")

# Colors
BACKGROUND = (25, 25, 40)
PRIMARY = (70, 130, 180)
SECONDARY = (90, 180, 220)
ACCENT = (255, 215, 0)
TEXT_COLOR = (240, 240, 240)
HIGHLIGHT = (100, 200, 255)
BUTTON_COLOR = (60, 100, 160)
BUTTON_HOVER = (80, 140, 200)
BUTTON_TEXT = (255, 255, 255)
INPUT_BG = (40, 40, 60)

# Fonts
title_font = pygame.font.SysFont("Arial", 48, bold=True)
heading_font = pygame.font.SysFont("Arial", 36, bold=True)
normal_font = pygame.font.SysFont("Arial", 28)
small_font = pygame.font.SysFont("Arial", 22)

# Pre-defined lists of words to avoid practice effects
WORD_LISTS = {
    "A": ["apple", "river", "paper", "cloud", "music", "chair", "pencil", "horse", "light", "table"],
    "B": ["book", "mountain", "water", "sun", "door", "computer", "cat", "phone", "shoe", "clock"],
    "C": ["desk", "bird", "street", "rain", "bread", "radio", "bus", "dog", "lamp", "money"]
}

# Animation variables
current_phase = 0
animation_progress = 0
word_display_index = 0
word_display_time = 0
current_words = []
recalled_words = []
recalled_words_delayed = []
current_input = ""
show_results = False
immediate_score = 0
delayed_score = 0
immediate_correct = []
delayed_correct = []
immediate_intrusions = []
delayed_intrusions = []
selected_list = ""
countdown_time = 10  # 10 seconds for testing, change to 60 for real use

# Add these new variables for tracking metrics
immediate_start_time = None
immediate_end_time = None
delayed_start_time = None
delayed_end_time = None
immediate_reaction_times = []
delayed_reaction_times = []
current_input_start_time = None
attempt_no = 0

# User and game configuration - you can modify these
USER_ID = "user_001"  # Replace with actual user ID
GAME_ID = "word_recall_memory"
COGNITIVE_DOMAIN = "episodic_memory"
CSV_FILE = "score.csv"

class Button:
    def __init__(self, x, y, width, height, text, action=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action = action
        self.hovered = False
        
    def draw(self, surface):
        color = BUTTON_HOVER if self.hovered else BUTTON_COLOR
        pygame.draw.rect(surface, color, self.rect, border_radius=10)
        pygame.draw.rect(surface, PRIMARY, self.rect, 3, border_radius=10)
        
        text_surf = normal_font.render(self.text, True, BUTTON_TEXT)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)
        
    def check_hover(self, pos):
        self.hovered = self.rect.collidepoint(pos)
        return self.hovered
        
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.hovered:
            if self.action:
                self.action()
            return True
        return False

def save_to_csv(data):
    """Save game data to CSV file - appends to existing file"""
    try:
        # Read existing data to determine next user_id
        existing_data = []
        max_user_id = 0
        
        try:
            with open(CSV_FILE, 'r', newline='') as csvfile:
                reader = csv.DictReader(csvfile)
                if reader.fieldnames:
                    for row in reader:
                        existing_data.append(row)
                        try:
                            user_id = int(row.get('user_id', 0))
                            if user_id > max_user_id:
                                max_user_id = user_id
                        except (ValueError, TypeError):
                            pass
        except FileNotFoundError:
            print(f"{CSV_FILE} not found, creating new file")
        except Exception as e:
            print(f"Error reading existing CSV: {e}")
        
        # Determine next user_id for this game session
        # Since you want to append to existing data, use next available ID
        next_user_id = max_user_id + 1
        
        # Update data with calculated user_id
        data['user_id'] = next_user_id
        
        # Append data to CSV file
        with open(CSV_FILE, 'a', newline='') as csvfile:
            fieldnames = ['user_id', 'game_id', 'cognitive_domain', 'attempt_no', 
                         'accuracy', 'reaction_time_ms', 'completion_time_sec', 
                         'error_count', 'score', 'session_date']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            # Only write header if file is empty/new
            if not existing_data:
                writer.writeheader()
            
            writer.writerow(data)
            print(f"Saved data to {CSV_FILE}: {data}")
            
    except Exception as e:
        print(f"Error saving to CSV: {e}")

def calculate_metrics(phase, score, total_words, correct_words, intrusions, start_time, end_time, reaction_times):
    """Calculate all metrics for a phase"""
    if start_time and end_time:
        completion_time = end_time - start_time
    else:
        completion_time = 0
    
    # Calculate average reaction time
    if reaction_times:
        avg_reaction_time = sum(reaction_times) / len(reaction_times) * 1000  # Convert to ms
    else:
        avg_reaction_time = 0
    
    # Calculate accuracy percentage
    if total_words > 0:
        accuracy = (score / total_words) * 100
    else:
        accuracy = 0
    
    # Create data record
    data = {
        'user_id': 0,  # Will be calculated in save_to_csv
        'game_id': GAME_ID,
        'cognitive_domain': COGNITIVE_DOMAIN,
        'attempt_no': attempt_no,
        'accuracy': round(accuracy, 2),
        'reaction_time_ms': round(avg_reaction_time, 2),
        'completion_time_sec': round(completion_time, 2),
        'error_count': len(intrusions),
        'score': score,
        'session_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    # Add phase-specific information to game_id
    if phase == "immediate":
        data['game_id'] = f"{GAME_ID}_immediate"
    elif phase == "delayed":
        data['game_id'] = f"{GAME_ID}_delayed"
    
    return data

def draw_gradient_background():
    for y in range(HEIGHT):
        r = int(25 + (y / HEIGHT) * 5)
        g = int(25 + (y / HEIGHT) * 10)
        b = int(40 + (y / HEIGHT) * 15)
        pygame.draw.line(screen, (r, g, b), (0, y), (WIDTH, y))

def draw_particles():
    for i in range(50):
        x = (time.time() * 20 + i * 20) % WIDTH
        y = (time.time() * 10 + i * 25) % HEIGHT
        size = 2 + (i % 3)
        alpha = 100 + (int(time.time() * 20) + i * 10) % 155
        s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*PRIMARY, alpha), (size, size), size)
        screen.blit(s, (x, y))

def draw_rounded_rect(surface, rect, color, corner_radius):
    if corner_radius < 0:
        raise ValueError(f"Corner radius {corner_radius} must be >= 0")
    
    corner_radius = min(corner_radius, rect.width // 2, rect.height // 2)
    
    pygame.draw.rect(surface, color, rect.inflate(-2*corner_radius, 0), border_radius=corner_radius)
    pygame.draw.rect(surface, color, rect.inflate(0, -2*corner_radius), border_radius=corner_radius)
    
    pygame.draw.circle(surface, color, (rect.left + corner_radius, rect.top + corner_radius), corner_radius)
    pygame.draw.circle(surface, color, (rect.left + corner_radius, rect.bottom - corner_radius), corner_radius)
    pygame.draw.circle(surface, color, (rect.right - corner_radius, rect.top + corner_radius), corner_radius)
    pygame.draw.circle(surface, color, (rect.right - corner_radius, rect.bottom - corner_radius), corner_radius)

def draw_phase_indicator():
    phases = ["Word Presentation", "Immediate Recall", "Distractor Task", "Delayed Recall", "Results"]
    
    bar_width = WIDTH - 100
    bar_rect = pygame.Rect(50, 20, bar_width, 20)
    pygame.draw.rect(screen, INPUT_BG, bar_rect, border_radius=10)
    
    progress_width = int((current_phase / 4) * bar_width)
    progress_rect = pygame.Rect(50, 20, progress_width, 20)
    pygame.draw.rect(screen, PRIMARY, progress_rect, border_radius=10)
    
    for i, phase in enumerate(phases):
        color = ACCENT if i == current_phase else TEXT_COLOR
        phase_text = small_font.render(phase, True, color)
        phase_x = 50 + (i * bar_width / 4)
        screen.blit(phase_text, (phase_x, 45))

def draw_word_selection():
    global selected_list, current_phase
    
    title = title_font.render("Select Word List", True, ACCENT)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))
    
    instruction = normal_font.render("Choose a list or press Random for a random selection", True, TEXT_COLOR)
    screen.blit(instruction, (WIDTH//2 - instruction.get_width()//2, 150))
    
    button_width = 200
    button_height = 60
    button_y = 250
    button_spacing = 50
    
    buttons = []
    
    for i, key in enumerate(WORD_LISTS.keys()):
        btn = Button(WIDTH//2 - button_width//2, button_y + i*(button_height + button_spacing), 
                    button_width, button_height, f"List {key}", 
                    lambda k=key: select_list(k))
        buttons.append(btn)
    
    random_btn = Button(WIDTH//2 - button_width//2, button_y + len(WORD_LISTS)*(button_height + button_spacing), 
                       button_width, button_height, "Random", 
                       lambda: select_list(random.choice(list(WORD_LISTS.keys()))))
    buttons.append(random_btn)
    
    return buttons

def select_list(key):
    global selected_list, current_words, current_phase, word_display_time, attempt_no
    selected_list = key
    current_words = WORD_LISTS[key]
    current_phase = 1  # Move to word presentation phase
    word_display_time = time.time()
    attempt_no += 1  # Increment attempt number for each new game
    speak(f"Selected list {key}")

def draw_word_presentation():
    global word_display_index, word_display_time, current_phase
    
    title = title_font.render("Memorize These Words", True, ACCENT)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))
    
    instruction = normal_font.render("Each word will be shown for 3 seconds. Pay attention!", True, TEXT_COLOR)
    screen.blit(instruction, (WIDTH//2 - instruction.get_width()//2, 150))
    
    if word_display_index < len(current_words):
        word = current_words[word_display_index]
        word_text = heading_font.render(word, True, HIGHLIGHT)
        screen.blit(word_text, (WIDTH//2 - word_text.get_width()//2, HEIGHT//2 - 50))
        
        bar_width = 400
        bar_rect = pygame.Rect(WIDTH//2 - bar_width//2, HEIGHT//2 + 50, bar_width, 20)
        pygame.draw.rect(screen, INPUT_BG, bar_rect, border_radius=10)
        
        progress = (time.time() - word_display_time) / 3.0
        if progress > 1:
            progress = 1
            
        progress_width = int(bar_width * progress)
        progress_rect = pygame.Rect(WIDTH//2 - bar_width//2, HEIGHT//2 + 50, progress_width, 20)
        pygame.draw.rect(screen, PRIMARY, progress_rect, border_radius=10)
        
        if time.time() - word_display_time >= 3.0:
            word_display_index += 1
            word_display_time = time.time()
            if word_display_index < len(current_words):
                speak(current_words[word_display_index])
    else:
        current_phase = 2  # Move to immediate recall phase
        speak("Now try to recall the words.")

def draw_immediate_recall():
    global current_input, recalled_words, current_phase, immediate_start_time, current_input_start_time
    
    title = title_font.render("Immediate Recall", True, ACCENT)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))
    
    instruction = normal_font.render("Type as many words as you can remember", True, TEXT_COLOR)
    screen.blit(instruction, (WIDTH//2 - instruction.get_width()//2, 150))
    
    instruction2 = normal_font.render("Press Enter after each word. Type 'done' when finished.", True, TEXT_COLOR)
    screen.blit(instruction2, (WIDTH//2 - instruction2.get_width()//2, 190))
    
    # Start timing when this phase begins
    if immediate_start_time is None:
        immediate_start_time = time.time()
        current_input_start_time = time.time()
    
    # Draw input box
    input_rect = pygame.Rect(WIDTH//2 - 200, 250, 400, 50)
    pygame.draw.rect(screen, INPUT_BG, input_rect, border_radius=10)
    pygame.draw.rect(screen, PRIMARY, input_rect, 3, border_radius=10)
    
    input_text = normal_font.render(current_input, True, TEXT_COLOR)
    screen.blit(input_text, (input_rect.x + 10, input_rect.y + 10))
    
    if recalled_words:
        recalled_text = normal_font.render("Recalled words: " + ", ".join(recalled_words), True, HIGHLIGHT)
        screen.blit(recalled_text, (WIDTH//2 - recalled_text.get_width()//2, 330))
    
    # Draw done button
    done_btn = Button(WIDTH//2 - 100, 400, 200, 50, "Done", finish_immediate_recall)
    done_btn.draw(screen)
    
    return done_btn

def finish_immediate_recall():
    global current_phase, current_input, immediate_end_time, current_input_start_time
    
    if current_input.strip().lower() and current_input.strip().lower() != 'done':
        # Record reaction time for this word
        reaction_time = time.time() - current_input_start_time
        immediate_reaction_times.append(reaction_time)
        recalled_words.append(current_input.strip().lower())
        current_input = ""
    
    immediate_end_time = time.time()
    current_phase = 3  # Move to distractor task
    
    # Save immediate recall results
    immediate_score_local, immediate_correct_local, immediate_intrusions_local = calculate_score(recalled_words, current_words)
    data = calculate_metrics("immediate", immediate_score_local, len(current_words), 
                            immediate_correct_local, immediate_intrusions_local,
                            immediate_start_time, immediate_end_time, immediate_reaction_times)
    save_to_csv(data)
    
    speak("Now we will do a distractor task.")

def draw_distractor_task():
    global countdown_time, current_phase, countdown_start, delayed_start_time
    
    title = title_font.render("Distractor Task", True, ACCENT)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))
    
    instruction = normal_font.render("Count backwards from 100 by 3s", True, TEXT_COLOR)
    screen.blit(instruction, (WIDTH//2 - instruction.get_width()//2, 150))
    
    example = normal_font.render("Example: 100, 97, 94, 91, ...", True, TEXT_COLOR)
    screen.blit(example, (WIDTH//2 - example.get_width()//2, 200))
    
    # Initialize delayed recall start time
    if delayed_start_time is None and current_phase == 3:
        delayed_start_time = time.time()
    
    # Draw countdown timer
    timer_text = heading_font.render(f"Time remaining: {countdown_time} seconds", True, HIGHLIGHT)
    screen.blit(timer_text, (WIDTH//2 - timer_text.get_width()//2, 300))
    
    center_x, center_y = WIDTH//2, 500
    radius = 80
    pygame.draw.circle(screen, INPUT_BG, (center_x, center_y), radius)
    pygame.draw.circle(screen, PRIMARY, (center_x, center_y), radius, 5)
    
    progress = countdown_time / 10.0
    if progress < 0:
        progress = 0
        
    for i in range(int(360 * progress)):
        angle = math.radians(i - 90)
        x = center_x + radius * math.cos(angle)
        y = center_y + radius * math.sin(angle)
        pygame.draw.circle(screen, ACCENT, (int(x), int(y)), 3)
    
    if time.time() - countdown_start >= 1.0:
        countdown_time -= 1
        countdown_start = time.time()
        if countdown_time % 5 == 0 or countdown_time <= 3:
            speak(f"{countdown_time} seconds remaining")
    
    if countdown_time <= 0:
        current_phase = 4  # Move to delayed recall
        speak("Now try to recall the original words again.")

def draw_delayed_recall():
    global current_input, recalled_words_delayed, current_phase, current_input_start_time
    
    title = title_font.render("Delayed Recall", True, ACCENT)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))
    
    instruction = normal_font.render("Type as many original words as you can remember", True, TEXT_COLOR)
    screen.blit(instruction, (WIDTH//2 - instruction.get_width()//2, 150))
    
    instruction2 = normal_font.render("Press Enter after each word. Type 'done' when finished.", True, TEXT_COLOR)
    screen.blit(instruction2, (WIDTH//2 - instruction2.get_width()//2, 190))
    
    # Reset input start time if this is the first time in delayed recall
    if current_input_start_time is None:
        current_input_start_time = time.time()
    
    # Draw input box
    input_rect = pygame.Rect(WIDTH//2 - 200, 250, 400, 50)
    pygame.draw.rect(screen, INPUT_BG, input_rect, border_radius=10)
    pygame.draw.rect(screen, PRIMARY, input_rect, 3, border_radius=10)
    
    input_text = normal_font.render(current_input, True, TEXT_COLOR)
    screen.blit(input_text, (input_rect.x + 10, input_rect.y + 10))
    
    if recalled_words_delayed:
        recalled_text = normal_font.render("Recalled words: " + ", ".join(recalled_words_delayed), True, HIGHLIGHT)
        screen.blit(recalled_text, (WIDTH//2 - recalled_text.get_width()//2, 330))
    
    # Draw done button
    done_btn = Button(WIDTH//2 - 100, 400, 200, 50, "Done", finish_delayed_recall)
    done_btn.draw(screen)
    
    return done_btn

def finish_delayed_recall():
    global current_phase, current_input, show_results, immediate_score, delayed_score
    global immediate_correct, delayed_correct, immediate_intrusions, delayed_intrusions
    global delayed_end_time, current_input_start_time
    
    if current_input.strip().lower() and current_input.strip().lower() != 'done':
        # Record reaction time for this word
        reaction_time = time.time() - current_input_start_time
        delayed_reaction_times.append(reaction_time)
        recalled_words_delayed.append(current_input.strip().lower())
        current_input = ""
    
    delayed_end_time = time.time()
    
    # Calculate results
    immediate_score, immediate_correct, immediate_intrusions = calculate_score(recalled_words, current_words)
    delayed_score, delayed_correct, delayed_intrusions = calculate_score(recalled_words_delayed, current_words)
    
    # Save delayed recall results
    data = calculate_metrics("delayed", delayed_score, len(current_words), 
                            delayed_correct, delayed_intrusions,
                            delayed_start_time, delayed_end_time, delayed_reaction_times)
    save_to_csv(data)
    
    show_results = True
    current_phase = 5  # Move to results phase
    speak("Here are your results from the memory test.")

def draw_results():
    title = title_font.render("Memory Test Results", True, ACCENT)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 50))
    
    orig_title = heading_font.render("Original Words:", True, TEXT_COLOR)
    screen.blit(orig_title, (50, 120))
    
    words_text = normal_font.render(", ".join(current_words), True, HIGHLIGHT)
    screen.blit(words_text, (50, 160))
    
    imm_title = heading_font.render("Immediate Recall:", True, TEXT_COLOR)
    screen.blit(imm_title, (50, 220))
    
    imm_score = normal_font.render(f"Score: {immediate_score}/{len(current_words)}", True, HIGHLIGHT)
    screen.blit(imm_score, (50, 260))
    
    imm_correct = normal_font.render(f"Correct: {', '.join(immediate_correct) if immediate_correct else 'None'}", True, (100, 255, 100))
    screen.blit(imm_correct, (50, 300))
    
    imm_intrusions = normal_font.render(f"Intrusions: {', '.join(immediate_intrusions) if immediate_intrusions else 'None'}", True, (255, 100, 100))
    screen.blit(imm_intrusions, (50, 340))
    
    del_title = heading_font.render("Delayed Recall:", True, TEXT_COLOR)
    screen.blit(del_title, (50, 400))
    
    del_score = normal_font.render(f"Score: {delayed_score}/{len(current_words)}", True, HIGHLIGHT)
    screen.blit(del_score, (50, 440))
    
    del_correct = normal_font.render(f"Correct: {', '.join(delayed_correct) if delayed_correct else 'None'}", True, (100, 255, 100))
    screen.blit(del_correct, (50, 480))
    
    del_intrusions = normal_font.render(f"Intrusions: {', '.join(delayed_intrusions) if delayed_intrusions else 'None'}", True, (255, 100, 100))
    screen.blit(del_intrusions, (50, 520))
    
    if immediate_score > 0:
        retention = (delayed_score / immediate_score) * 100
        overall_recall = (delayed_score / len(current_words)) * 100
        
        retention_text1 = normal_font.render(f"You retained {retention:.1f}% of what you originally remembered", True, ACCENT)
        retention_text2 = normal_font.render(f"You recalled {overall_recall:.1f}% of the total original list", True, ACCENT)
        
        screen.blit(retention_text1, (WIDTH//2 - retention_text1.get_width()//2, 580))
        screen.blit(retention_text2, (WIDTH//2 - retention_text2.get_width()//2, 620))
    else:
        retention_text = normal_font.render("Retention Rate: Cannot calculate (0 immediate recall)", True, ACCENT)
        screen.blit(retention_text, (WIDTH//2 - retention_text.get_width()//2, 580))
    
    # Draw restart button
    restart_btn = Button(WIDTH - 250, HEIGHT - 80, 200, 50, "Play Again", restart_game)
    restart_btn.draw(screen)
    
    return restart_btn

def restart_game():
    global current_phase, animation_progress, word_display_index, word_display_time
    global current_words, recalled_words, recalled_words_delayed, current_input, show_results
    global immediate_score, delayed_score, immediate_correct, delayed_correct
    global immediate_intrusions, delayed_intrusions, selected_list, countdown_time, countdown_start
    global immediate_start_time, immediate_end_time, delayed_start_time, delayed_end_time
    global immediate_reaction_times, delayed_reaction_times, current_input_start_time
    
    current_phase = 0
    animation_progress = 0
    word_display_index = 0
    word_display_time = 0
    current_words = []
    recalled_words = []
    recalled_words_delayed = []
    current_input = ""
    show_results = False
    immediate_score = 0
    delayed_score = 0
    immediate_correct = []
    delayed_correct = []
    immediate_intrusions = []
    delayed_intrusions = []
    selected_list = ""
    countdown_time = 10
    countdown_start = time.time()
    
    # Reset timing variables
    immediate_start_time = None
    immediate_end_time = None
    delayed_start_time = None
    delayed_end_time = None
    immediate_reaction_times = []
    delayed_reaction_times = []
    current_input_start_time = None

def speak(text):
    """Function to convert text to speech"""
    print(f"[AUDIO]: {text}")
    engine.say(text)
    engine.runAndWait()
    time.sleep(0.5)

def calculate_score(recalled_words, target_list):
    """Calculate the number of correct words and identify intrusions"""
    correct_words = []
    intrusions = []
    
    for word in recalled_words:
        if word in target_list:
            correct_words.append(word)
        else:
            intrusions.append(word)
            
    score = len(correct_words)
    return score, correct_words, intrusions

def main():
    global current_input, recalled_words, recalled_words_delayed, word_display_time
    global countdown_start, countdown_time, current_input_start_time
    
    clock = pygame.time.Clock()
    running = True
    
    buttons = []
    countdown_start = time.time()
    # Initialize current_input_start_time here
    current_input_start_time = time.time()
    
    # DON'T overwrite the CSV file - just append to it
    print(f"Will append results to existing {CSV_FILE} file")
    
    speak("Welcome to the Word List Recall Memory Game!")
    
    while running:
        mouse_pos = pygame.mouse.get_pos()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                
            if event.type == pygame.KEYDOWN:
                if current_phase == 2 or current_phase == 4:  # Input phases
                    if event.key == pygame.K_RETURN:
                        word = current_input.strip().lower()
                        if word:
                            if word == 'done':
                                if current_phase == 2:
                                    finish_immediate_recall()
                                else:
                                    finish_delayed_recall()
                            else:
                                # Record reaction time for each word
                                # Make sure current_input_start_time is defined
                                if current_input_start_time is None:
                                    current_input_start_time = time.time()
                                    
                                reaction_time = time.time() - current_input_start_time
                                
                                if current_phase == 2:
                                    immediate_reaction_times.append(reaction_time)
                                    recalled_words.append(word)
                                    speak(f"Added {word}")
                                else:
                                    delayed_reaction_times.append(reaction_time)
                                    recalled_words_delayed.append(word)
                                    speak(f"Added {word}")
                                
                                current_input = ""
                                current_input_start_time = time.time()  # Reset for next word
                    elif event.key == pygame.K_BACKSPACE:
                        current_input = current_input[:-1]
                    else:
                        if event.unicode.isalpha() or event.unicode == ' ':
                            current_input += event.unicode
            
            for button in buttons:
                button.handle_event(event)
        
        draw_gradient_background()
        draw_particles()
        draw_phase_indicator()
        
        buttons = []
        if current_phase == 0:
            buttons = draw_word_selection()
        elif current_phase == 1:
            draw_word_presentation()
        elif current_phase == 2:
            buttons = [draw_immediate_recall()]
        elif current_phase == 3:
            draw_distractor_task()
        elif current_phase == 4:
            buttons = [draw_delayed_recall()]
        elif current_phase == 5:
            buttons = [draw_results()]
        
        for button in buttons:
            button.check_hover(mouse_pos)
            button.draw(screen)
        
        pygame.display.flip()
        clock.tick(60)
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
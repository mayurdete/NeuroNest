import pygame
import sys
import random
import time
import math
import numpy as np
import csv
from collections import deque
from datetime import datetime

# Initialize pygame
pygame.init()

# Screen dimensions
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Reaction Time Test")

# Colors
BACKGROUND = (25, 25, 40)
TEXT_COLOR = (220, 220, 220)
ACCENT_COLOR = (70, 130, 180)
TARGET_COLOR = (220, 60, 60)
SUCCESS_COLOR = (60, 220, 60)
NEUTRAL_COLOR = (200, 200, 200)
WARNING_COLOR = (220, 170, 60)

# Fonts
title_font = pygame.font.SysFont("Arial", 48, bold=True)
main_font = pygame.font.SysFont("Arial", 28)
small_font = pygame.font.SysFont("Arial", 18)

# Game states
MENU = 0
PLAYING = 1
RESULTS = 2
game_state = MENU

# Game variables
score = 0
total_tests = 10
tests_completed = 0
reaction_times = []
start_time = 0
waiting_for_click = False
current_target = None
focus_level = 0
attention_span = 0
animation_time = 0
particles = []
history = deque(maxlen=5)  # Store last 5 reaction times

# CSV file configuration
CSV_FILE = "score.csv"
GAME_ID = "Reaction_Time"
COGNITIVE_DOMAIN = "attention"
attempt_no = 0

# Target properties
MIN_TARGET_SIZE = 30
MAX_TARGET_SIZE = 70
MIN_DELAY = 1.0  # seconds
MAX_DELAY = 3.0  # seconds

# Sound effects functions
def generate_beep_sound(frequency=440, duration=0.1, volume=0.5):
    """Generate a simple beep sound"""
    sample_rate = 44100
    n_samples = int(round(duration * sample_rate))
    
    # Initialize the buffer
    buf = np.zeros((n_samples, 2), dtype=np.int16)
    max_amplitude = 32767 * volume
    
    # Generate the sound wave
    for i in range(n_samples):
        t = float(i) / sample_rate  # time in seconds
        # Sine wave with slight fade in/out
        fade = min(1.0, t * 10) * min(1.0, (duration - t) * 10)
        value = int(max_amplitude * fade * math.sin(2 * math.pi * frequency * t))
        buf[i][0] = value  # left channel
        buf[i][1] = value  # right channel
    
    # Convert to pygame sound
    sound = pygame.sndarray.make_sound(buf)
    return sound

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
            print(f"Saved reaction time data to {CSV_FILE}: {data}")
            
    except Exception as e:
        print(f"Error saving to CSV: {e}")

# Create sound effects
try:
    click_sound = generate_beep_sound(300, 0.05, 0.3)
    success_sound = generate_beep_sound(800, 0.2, 0.7)
    error_sound = generate_beep_sound(200, 0.3, 0.6)
    start_sound = generate_beep_sound(500, 0.15, 0.8)
    
    # Set up sound channels
    sound_channel1 = pygame.mixer.Channel(0)
    sound_channel2 = pygame.mixer.Channel(1)
    sound_channel3 = pygame.mixer.Channel(2)
    
except Exception as e:
    print(f"Audio initialization error: {e}. Continuing without sound.")
    # Create dummy sound functions if audio fails
    class DummySound:
        def play(self): pass
        def set_volume(self, vol): pass
    
    click_sound = success_sound = error_sound = start_sound = DummySound()
    sound_channel1 = sound_channel2 = sound_channel3 = None

class Target:
    def __init__(self):
        self.radius = random.randint(MIN_TARGET_SIZE, MAX_TARGET_SIZE)
        self.x = random.randint(self.radius, WIDTH - self.radius)
        self.y = random.randint(self.radius, HEIGHT - self.radius)
        self.color = TARGET_COLOR
        self.pulse_value = 0
        self.pulse_direction = 1
        
    def draw(self):
        # Pulsing effect
        self.pulse_value += 0.05 * self.pulse_direction
        if self.pulse_value >= 1.0:
            self.pulse_direction = -1
        elif self.pulse_value <= 0.0:
            self.pulse_direction = 1
            
        pulse_offset = int(5 * self.pulse_value)
        pygame.draw.circle(screen, self.color, (self.x, self.y), self.radius + pulse_offset)
        pygame.draw.circle(screen, (255, 255, 255), (self.x, self.y), self.radius + pulse_offset, 2)

class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.size = random.randint(2, 6)
        self.speed = random.uniform(0.5, 2.5)
        self.angle = random.uniform(0, 2 * math.pi)
        self.life = 1.0  # 1.0 = full life, 0.0 = dead
        
    def update(self):
        self.x += math.cos(self.angle) * self.speed
        self.y += math.sin(self.angle) * self.speed
        self.life -= 0.02
        return self.life > 0
        
    def draw(self):
        alpha = int(self.life * 255)
        size = int(self.size * self.life)
        s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, alpha), (size, size), size)
        screen.blit(s, (int(self.x - size), int(self.y - size)))

def create_particles(x, y, color, count=15):
    for _ in range(count):
        particles.append(Particle(x, y, color))

def play_sound(sound, channel=None):
    try:
        if channel:
            channel.play(sound)
        else:
            sound.play()
    except:
        pass  # Silently fail if audio isn't available

def draw_menu():
    screen.fill(BACKGROUND)
    
    # Title with shadow effect
    title_shadow = title_font.render("Reaction Time Test", True, (10, 10, 20))
    title_text = title_font.render("Reaction Time Test", True, ACCENT_COLOR)
    screen.blit(title_shadow, (WIDTH//2 - title_shadow.get_width()//2 + 3, 103))
    screen.blit(title_text, (WIDTH//2 - title_text.get_width()//2, 100))
    
    # Description
    desc_text = main_font.render("Test your reaction time and focus level", True, TEXT_COLOR)
    screen.blit(desc_text, (WIDTH//2 - desc_text.get_width()//2, 180))
    
    # Start button
    button_rect = (WIDTH//2 - 100, 250, 200, 60)
    pygame.draw.rect(screen, ACCENT_COLOR, button_rect, border_radius=15)
    pygame.draw.rect(screen, (50, 100, 150), button_rect, 3, border_radius=15)
    start_text = main_font.render("Start Test", True, (255, 255, 255))
    screen.blit(start_text, (WIDTH//2 - start_text.get_width()//2, 265))
    
    # Instructions
    instructions = [
        "Click the target as quickly as possible when it appears",
        "The test consists of 10 targets",
        "Your reaction time and focus level will be measured"
    ]
    
    for i, instruction in enumerate(instructions):
        text = small_font.render(instruction, True, NEUTRAL_COLOR)
        screen.blit(text, (WIDTH//2 - text.get_width()//2, 350 + i*30))

def draw_playing():
    screen.fill(BACKGROUND)
    
    # Draw particles
    for particle in particles[:]:
        if not particle.update():
            particles.remove(particle)
        else:
            particle.draw()
    
    # Draw target if it exists
    if current_target:
        current_target.draw()
    
    # HUD
    pygame.draw.rect(screen, (40, 40, 60), (0, 0, WIDTH, 40))
    progress_text = main_font.render(f"Test: {tests_completed}/{total_tests}", True, TEXT_COLOR)
    screen.blit(progress_text, (20, 8))
    
    if waiting_for_click and current_target:
        prompt_text = main_font.render("Click now!", True, WARNING_COLOR)
        screen.blit(prompt_text, (WIDTH - prompt_text.get_width() - 20, 8))
    else:
        waiting_text = main_font.render("Wait for the target...", True, NEUTRAL_COLOR)
        screen.blit(waiting_text, (WIDTH - waiting_text.get_width() - 20, 8))

def draw_results():
    screen.fill(BACKGROUND)
    
    # Title
    title_text = title_font.render("Test Results", True, ACCENT_COLOR)
    screen.blit(title_text, (WIDTH//2 - title_text.get_width()//2, 50))
    
    if reaction_times:
        avg_reaction = sum(reaction_times) / len(reaction_times)
        best_reaction = min(reaction_times)
        consistency = calculate_consistency()
        
        # Calculate scores (lower is better for reaction time)
        reaction_score = max(0, 100 - (avg_reaction * 10))
        consistency_score = consistency * 100
        focus_score = (reaction_score * 0.7 + consistency_score * 0.3)
        
        # Display metrics
        y_pos = 130
        metrics = [
            (f"Average Reaction Time: {avg_reaction:.3f} seconds", NEUTRAL_COLOR),
            (f"Best Reaction Time: {best_reaction:.3f} seconds", SUCCESS_COLOR),
            (f"Consistency: {consistency:.2%}", NEUTRAL_COLOR),
            (f"Reaction Score: {reaction_score:.1f}/100", ACCENT_COLOR),
            (f"Consistency Score: {consistency_score:.1f}/100", ACCENT_COLOR),
            (f"Overall Focus Level: {focus_score:.1f}/100", ACCENT_COLOR if focus_score > 70 else WARNING_COLOR),
        ]
        
        for metric, color in metrics:
            text = main_font.render(metric, True, color)
            screen.blit(text, (WIDTH//2 - text.get_width()//2, y_pos))
            y_pos += 45
    
    # Restart button
    button_rect = (WIDTH//2 - 100, 450, 200, 60)
    pygame.draw.rect(screen, ACCENT_COLOR, button_rect, border_radius=15)
    pygame.draw.rect(screen, (50, 100, 150), button_rect, 3, border_radius=15)
    restart_text = main_font.render("Try Again", True, (255, 255, 255))
    screen.blit(restart_text, (WIDTH//2 - restart_text.get_width()//2, 465))
    
    # Save CSV button
    save_button_rect = (WIDTH//2 - 100, 520, 200, 40)
    pygame.draw.rect(screen, SUCCESS_COLOR, save_button_rect, border_radius=10)
    save_text = main_font.render("Save Results", True, (255, 255, 255))
    screen.blit(save_text, (WIDTH//2 - save_text.get_width()//2, 527))

def calculate_consistency():
    if len(reaction_times) < 2:
        return 0
    
    avg = sum(reaction_times) / len(reaction_times)
    variance = sum((x - avg) ** 2 for x in reaction_times) / len(reaction_times)
    std_dev = variance ** 0.5
    consistency = 1 - (std_dev / avg)  # Lower std deviation relative to mean = higher consistency
    return max(0, min(1, consistency))  # Clamp between 0 and 1

def save_game_results():
    """Save the game results to CSV"""
    if not reaction_times:
        print("No reaction times to save")
        return
    
    avg_reaction = sum(reaction_times) / len(reaction_times)
    consistency = calculate_consistency()
    
    # Calculate scores
    reaction_score = max(0, 100 - (avg_reaction * 10))
    consistency_score = consistency * 100
    overall_score = (reaction_score * 0.7 + consistency_score * 0.3)
    
    # Calculate accuracy (based on successful clicks)
    # Since we only count successful clicks, accuracy is 100% if all tests completed
    accuracy = 100.0 if tests_completed >= total_tests else (tests_completed / total_tests) * 100
    
    # Calculate error count (early clicks or missed clicks)
    error_count = total_tests - tests_completed
    
    # Calculate completion time (estimate)
    completion_time = time.time() - game_start_time if 'game_start_time' in globals() else 30.0
    
    # Calculate average reaction time in milliseconds
    avg_reaction_ms = avg_reaction * 1000
    
    # Prepare data for CSV
    data = {
        'user_id': 0,  # Will be calculated in save_to_csv
        'game_id': GAME_ID,
        'cognitive_domain': COGNITIVE_DOMAIN,
        'attempt_no': attempt_no,
        'accuracy': round(accuracy, 2),
        'reaction_time_ms': round(avg_reaction_ms, 2),
        'completion_time_sec': round(completion_time, 2),
        'error_count': error_count,
        'score': round(overall_score, 2),
        'session_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    # Save to CSV
    save_to_csv(data)
    
    # Show success message
    print(f"Game results saved to {CSV_FILE}")
    
    # Visual feedback
    create_particles(WIDTH//2, HEIGHT - 50, SUCCESS_COLOR, 20)
    play_sound(success_sound, sound_channel1)

def start_new_test():
    global waiting_for_click, current_target, start_time
    
    waiting_for_click = False
    current_target = None
    start_time = time.time() + random.uniform(MIN_DELAY, MAX_DELAY)

def check_button_click(pos, rect):
    x, y, width, height = rect
    return x <= pos[0] <= x + width and y <= pos[1] <= y + height

# Main game loop
clock = pygame.time.Clock()
running = True
game_start_time = 0

while running:
    current_time = time.time()
    animation_time += 0.05
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            
        if event.type == pygame.MOUSEBUTTONDOWN:
            pos = pygame.mouse.get_pos()
            play_sound(click_sound, sound_channel3)  # Play click sound for any click
            
            if game_state == MENU:
                if check_button_click(pos, (WIDTH//2 - 100, 250, 200, 60)):
                    play_sound(start_sound, sound_channel1)  # Play start sound
                    game_state = PLAYING
                    tests_completed = 0
                    reaction_times = []
                    attempt_no += 1
                    game_start_time = time.time()
                    start_new_test()
                    
            elif game_state == PLAYING:
                if waiting_for_click and current_target:
                    # Check if click is on target
                    distance = math.sqrt((pos[0] - current_target.x)**2 + (pos[1] - current_target.y)**2)
                    if distance <= current_target.radius:
                        reaction_time = current_time - start_time
                        reaction_times.append(reaction_time)
                        history.append(reaction_time)
                        create_particles(current_target.x, current_target.y, SUCCESS_COLOR, 30)
                        play_sound(success_sound, sound_channel1)  # Play success sound
                        tests_completed += 1
                        
                        if tests_completed >= total_tests:
                            game_state = RESULTS
                        else:
                            start_new_test()
                    else:
                        # Click missed the target
                        create_particles(pos[0], pos[1], WARNING_COLOR, 15)
                        play_sound(error_sound, sound_channel2)  # Play error sound
                        
            elif game_state == RESULTS:
                if check_button_click(pos, (WIDTH//2 - 100, 450, 200, 60)):
                    play_sound(start_sound, sound_channel1)  # Play start sound
                    game_state = MENU
                elif check_button_click(pos, (WIDTH//2 - 100, 520, 200, 40)):
                    save_game_results()
    
    # Update game state
    if game_state == PLAYING and not waiting_for_click and current_time >= start_time:
        waiting_for_click = True
        current_target = Target()
        play_sound(click_sound, sound_channel1)  # Play sound when target appears
    
    # Draw the appropriate screen
    if game_state == MENU:
        draw_menu()
    elif game_state == PLAYING:
        draw_playing()
    elif game_state == RESULTS:
        draw_results()
    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
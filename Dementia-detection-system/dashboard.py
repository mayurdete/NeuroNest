import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import sys
import os
from PIL import Image, ImageTk
import glob

class CognitiveTestsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Cognitive Tests Suite")
        self.root.geometry("1200x700")
        
        # Set background color
        self.root.configure(bg='#f0f0f0')
        
        # Dictionary mapping button names to their corresponding Python files
        self.test_files = {
            "Stroop Test": "stroop_test.py",
            "Story Recall": "story_recall.py",
            "Shape Rotator": "shape_rotator.py",
            "Reaction Time": "reaction_time.py",
            "Memory Grid": "memory_grid.py",
            "Match Pairs": "match_pairs.py",
            "Letter Alert": "Letter_Alert.py",
            "Word Recall": "word_recall.py"
        }
        
        # Button display names (shorter versions for captions)
        self.button_names = [
            "Stroop Test",
            "Story Recall", 
            "Shape Rotator",
            "Reaction Time",
            "Memory Grid",
            "Match Pairs",
            "Letter Alert",
            "Word Recall"
        ]
        
        # Load images
        self.images = []
        self.load_images()
        
        # Create main menu
        self.create_main_menu()
        
    def load_images(self):
        """Load and resize images for buttons"""
        image_files = ['img1.jpg', 'img2.jpg', 'img3.jpg', 'img4.jpg', 
                      'img5.jpg', 'img6.jpg', 'img7.jpg', 'img8.jpg']
        
        # Try to load each image
        for img_file in image_files:
            try:
                if os.path.exists(img_file):
                    img = Image.open(img_file)
                    # Resize image to fit button (200x200 pixels)
                    img = img.resize((200, 200), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    self.images.append(photo)
                else:
                    # If image doesn't exist, create a colored rectangle
                    print(f"Warning: {img_file} not found. Using default colored rectangle.")
                    self.images.append(None)
            except Exception as e:
                print(f"Error loading {img_file}: {e}")
                self.images.append(None)
    
    def create_main_menu(self):
        """Create the main menu with buttons"""
        # Title label
        title_label = tk.Label(
            self.root, 
            text="Cognitive Tests Suite",
            font=("Arial", 24, "bold"),
            bg='#f0f0f0',
            fg='#333333'
        )
        title_label.pack(pady=20)
        
        # Subtitle
        subtitle_label = tk.Label(
            self.root,
            text="Select a test to begin",
            font=("Arial", 14),
            bg='#f0f0f0',
            fg='#666666'
        )
        subtitle_label.pack(pady=10)
        
        # Create a frame for buttons with scrollbar
        main_frame = tk.Frame(self.root, bg='#f0f0f0')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=40, pady=20)
        
        # Create canvas for scrolling
        canvas = tk.Canvas(main_frame, bg='#f0f0f0', highlightthickness=0)
        scrollbar = tk.Scrollbar(main_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg='#f0f0f0')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Create grid of buttons (2 rows of 4 buttons)
        row = 0
        col = 0
        
        for i, name in enumerate(self.button_names):
            # Create button frame
            btn_frame = tk.Frame(
                scrollable_frame,
                bg='white',
                relief=tk.RAISED,
                bd=2
            )
            btn_frame.grid(row=row, column=col, padx=15, pady=15, sticky="nsew")
            
            # Configure grid weights
            scrollable_frame.grid_columnconfigure(col, weight=1)
            
            # Create image label or default rectangle
            if i < len(self.images) and self.images[i] is not None:
                img_label = tk.Label(btn_frame, image=self.images[i], bg='white')
                img_label.image = self.images[i]  # Keep a reference
            else:
                # Create a colored rectangle as placeholder
                placeholder = tk.Frame(btn_frame, width=200, height=200, bg='#4a90e2')
                placeholder.pack_propagate(False)
                placeholder.pack()
                # Add text on placeholder
                text_label = tk.Label(
                    placeholder,
                    text=name[0],
                    font=("Arial", 48, "bold"),
                    fg='white',
                    bg='#4a90e2'
                )
                text_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
                img_label = placeholder
            
            # Create button
            test_btn = tk.Button(
                btn_frame,
                text=name,
                font=("Arial", 12, "bold"),
                bg='#4a90e2',
                fg='black',
                activebackground='#357abd',
                activeforeground='white',
                relief=tk.FLAT,
                padx=10,
                pady=5,
                command=lambda x=name: self.run_test(x)
            )
            
            # Pack elements in button frame
            if isinstance(img_label, tk.Label):
                img_label.pack(padx=10, pady=(10, 5))
            else:
                img_label.pack(padx=10, pady=(10, 5))
            
            test_btn.pack(padx=10, pady=(5, 10), fill=tk.X)
            
            # Update grid position
            col += 1
            if col > 3:  # 4 buttons per row
                col = 0
                row += 1
        
        # Pack canvas and scrollbar
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Add mousewheel scrolling
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        # Add footer
        footer_frame = tk.Frame(self.root, bg="#2a2323", height=50)
        footer_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        footer_label = tk.Label(
            footer_frame,
            text="Click any test button to begin | Voice Control • Gesture Control • Show Power Consumption • Virtual Button",
            font=("Arial", 10),
            bg='#f0f0f0',
            fg='#888888'
        )
        footer_label.pack(pady=10)
        
        # Add exit button
        exit_btn = tk.Button(
            footer_frame,
            text="Exit Application",
            font=("Arial", 10),
            bg='#dc3545',
            fg='white',
            activebackground='#c82333',
            activeforeground='white',
            relief=tk.FLAT,
            padx=20,
            command=self.exit_app
        )
        exit_btn.pack(side=tk.RIGHT, padx=20)
    
    def run_test(self, test_name):
        """Run the selected test by executing its Python file"""
        test_file = self.test_files.get(test_name)
        
        if test_file and os.path.exists(test_file):
            try:
                # Run the Python file as a subprocess
                subprocess.run([sys.executable, test_file])
            except Exception as e:
                messagebox.showerror("Error", f"Failed to run {test_name}:\n{str(e)}")
        else:
            # If file doesn't exist, show a message
            messagebox.showinfo(
                "Test Not Available",
                f"The {test_name} test is not available yet.\n"
                f"Please ensure {test_file} exists in the application directory."
            )
    
    def exit_app(self):
        """Exit the application"""
        if messagebox.askyesno("Exit", "Are you sure you want to exit?"):
            self.root.quit()
            self.root.destroy()

def main():
    root = tk.Tk()
    app = CognitiveTestsApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
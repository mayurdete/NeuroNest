import tkinter as tk
from tkinter import messagebox
import mysql.connector
from mysql.connector import Error
import hashlib
import re
import subprocess
import sys

class SignupApp:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("Sign Up")
        self.window.geometry("450x600")
        self.window.resizable(False, False)
        self.window.configure(bg='#f0f0f0')
        
        # Database connection details
        self.db_config = {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'port': 3306
        }
        
        self.center_window()
        self.create_database_and_table()
        self.create_widgets()
        
    def center_window(self):
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_database_and_table(self):
        """Create database and table if not exists"""
        try:
            # First connect without database
            conn = mysql.connector.connect(
                host=self.db_config['host'],
                user=self.db_config['user'],
                password=self.db_config['password'],
                port=self.db_config['port']
            )
            cursor = conn.cursor()
            
            # Create database if it doesn't exist
            cursor.execute("CREATE DATABASE IF NOT EXISTS user_auth")
            cursor.execute("USE user_auth")
            
            # Create users table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id VARCHAR(50) UNIQUE NOT NULL,
                    username VARCHAR(100) NOT NULL,
                    email VARCHAR(100) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            cursor.close()
            conn.close()
            
            # Update db_config to include database
            self.db_config['database'] = 'user_auth'
            
        except Error as e:
            messagebox.showerror("Database Error", f"Failed to create database: {e}")
            sys.exit(1)
    
    def get_db_connection(self):
        """Get database connection"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            return conn
        except Error as e:
            messagebox.showerror("Database Error", f"Connection failed: {e}")
            return None
    
    def hash_password(self, password):
        """Hash password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def validate_email(self, email):
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def check_user_exists(self, user_id, email):
        """Check if user or email already exists"""
        conn = self.get_db_connection()
        if not conn:
            return True, "Database connection failed"
        
        try:
            cursor = conn.cursor()
            
            # Check user_id
            cursor.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
            if cursor.fetchone():
                cursor.close()
                conn.close()
                return True, "User ID already exists!"
            
            # Check email
            cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                cursor.close()
                conn.close()
                return True, "Email already registered!"
            
            cursor.close()
            conn.close()
            return False, ""
            
        except Error as e:
            return True, f"Database error: {e}"
    
    def create_user(self, user_id, username, email, password):
        """Create new user in database"""
        conn = self.get_db_connection()
        if not conn:
            return False, "Database connection failed"
        
        try:
            cursor = conn.cursor()
            
            hashed_password = self.hash_password(password)
            query = "INSERT INTO users (user_id, username, email, password) VALUES (%s, %s, %s, %s)"
            values = (user_id, username, email, hashed_password)
            
            cursor.execute(query, values)
            conn.commit()
            
            cursor.close()
            conn.close()
            return True, "User created successfully!"
            
        except Error as e:
            return False, f"Database error: {e}"
    
    def open_login(self):
        """Open login window"""
        self.window.destroy()
        subprocess.Popen([sys.executable, 'login.py'])
    
    def open_dashboard(self, user_id, username, email):
        """Open dashboard after successful signup"""
        self.window.destroy()
        subprocess.Popen([sys.executable, 'dashboard.py', user_id, username, email])
    
    def create_widgets(self):
        # Main frame
        main_frame = tk.Frame(self.window, bg='#f0f0f0', padx=40, pady=30)
        main_frame.pack(expand=True, fill='both')
        
        # Title
        tk.Label(
            main_frame,
            text="Create Account",
            font=('Arial', 24, 'bold'),
            bg='#f0f0f0',
            fg='#333'
        ).pack(pady=(0, 20))
        
        # User ID (required)
        tk.Label(
            main_frame,
            text="User ID *",
            font=('Arial', 12),
            bg='#f0f0f0',
            fg='red',
            anchor='w'
        ).pack(fill='x')
        
        self.user_id_entry = tk.Entry(
            main_frame,
            font=('Arial', 12),
            bd=2,
            relief='solid'
        )
        self.user_id_entry.pack(fill='x', pady=(5, 15))
        
        # Username
        tk.Label(
            main_frame,
            text="Username *",
            font=('Arial', 12),
            bg='#f0f0f0',
            fg='red',
            anchor='w'
        ).pack(fill='x')
        
        self.username_entry = tk.Entry(
            main_frame,
            font=('Arial', 12),
            bd=2,
            relief='solid'
        )
        self.username_entry.pack(fill='x', pady=(5, 15))
        
        # Email
        tk.Label(
            main_frame,
            text="Email *",
            font=('Arial', 12),
            bg='#f0f0f0',
            fg='red',
            anchor='w'
        ).pack(fill='x')
        
        self.email_entry = tk.Entry(
            main_frame,
            font=('Arial', 12),
            bd=2,
            relief='solid'
        )
        self.email_entry.pack(fill='x', pady=(5, 15))
        
        # Password
        tk.Label(
            main_frame,
            text="Password *",
            font=('Arial', 12),
            bg='#f0f0f0',
            fg='red',
            anchor='w'
        ).pack(fill='x')
        
        self.password_entry = tk.Entry(
            main_frame,
            font=('Arial', 12),
            show="•",
            bd=2,
            relief='solid'
        )
        self.password_entry.pack(fill='x', pady=(5, 15))
        
        # Confirm Password
        tk.Label(
            main_frame,
            text="Confirm Password *",
            font=('Arial', 12),
            bg='#f0f0f0',
            fg='red',
            anchor='w'
        ).pack(fill='x')
        
        self.confirm_entry = tk.Entry(
            main_frame,
            font=('Arial', 12),
            show="•",
            bd=2,
            relief='solid'
        )
        self.confirm_entry.pack(fill='x', pady=(5, 20))
        
        def do_signup():
            user_id = self.user_id_entry.get().strip()
            username = self.username_entry.get().strip()
            email = self.email_entry.get().strip()
            password = self.password_entry.get()
            confirm = self.confirm_entry.get()
            
            # Validate required fields
            if not all([user_id, username, email, password, confirm]):
                messagebox.showerror("Error", "All fields are required!")
                return
            
            # Validate email
            if not self.validate_email(email):
                messagebox.showerror("Error", "Invalid email format!")
                return
            
            # Check password match
            if password != confirm:
                messagebox.showerror("Error", "Passwords do not match!")
                return
            
            # Password strength
            if len(password) < 6:
                messagebox.showerror("Error", "Password must be at least 6 characters long!")
                return
            
            # Check if user exists
            exists, message = self.check_user_exists(user_id, email)
            if exists:
                messagebox.showerror("Error", message)
                return
            
            # Create user
            success, message = self.create_user(user_id, username, email, password)
            
            if success:
                messagebox.showinfo("Success", "Account created successfully!")
                self.open_dashboard(user_id, username, email)
            else:
                messagebox.showerror("Error", message)
        
        # Signup button
        tk.Button(
            main_frame,
            text="Sign Up",
            font=('Arial', 12, 'bold'),
            bg='#4CAF50',
            fg='white',
            height=2,
            command=do_signup
        ).pack(fill='x', pady=10)
        
        # Login button
        tk.Button(
            main_frame,
            text="Already have an account? Login",
            font=('Arial', 12),
            bg='#2196F3',
            fg='white',
            height=2,
            command=self.open_login
        ).pack(fill='x', pady=5)
        
        # Required fields note
        tk.Label(
            main_frame,
            text="* Required fields",
            font=('Arial', 10, 'italic'),
            bg='#f0f0f0',
            fg='red'
        ).pack(pady=10)
        
        # Bind Enter key
        self.window.bind('<Return>', lambda event: do_signup())
    
    def run(self):
        self.window.mainloop()

if __name__ == "__main__":
    app = SignupApp()
    app.run()
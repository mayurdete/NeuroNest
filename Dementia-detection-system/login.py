import tkinter as tk
from tkinter import messagebox
import mysql.connector
from mysql.connector import Error
import hashlib
import subprocess
import sys

class LoginApp:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("Login")
        self.window.geometry("400x500")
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
    
    def verify_login(self, user_id, password):
        """Verify user login credentials"""
        conn = self.get_db_connection()
        if not conn:
            return False, None
        
        try:
            cursor = conn.cursor(dictionary=True)
            hashed_password = self.hash_password(password)
            query = "SELECT * FROM users WHERE user_id = %s AND password = %s"
            cursor.execute(query, (user_id, hashed_password))
            user = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            return user is not None, user
            
        except Error as e:
            messagebox.showerror("Database Error", f"Login failed: {e}")
            return False, None
    
    def open_forgot_password(self):
        """Open forgot password window"""
        self.forgot_window = tk.Toplevel(self.window)
        self.forgot_window.title("Forgot Password")
        self.forgot_window.geometry("400x350")
        self.forgot_window.resizable(False, False)
        self.forgot_window.configure(bg='#f0f0f0')
        
        # Center the forgot password window
        self.forgot_window.update_idletasks()
        width = self.forgot_window.winfo_width()
        height = self.forgot_window.winfo_height()
        x = (self.forgot_window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.forgot_window.winfo_screenheight() // 2) - (height // 2)
        self.forgot_window.geometry(f'{width}x{height}+{x}+{y}')
        
        # Title
        tk.Label(
            self.forgot_window,
            text="Reset Password",
            font=('Arial', 18, 'bold'),
            bg='#f0f0f0'
        ).pack(pady=20)
        
        # Instructions
        tk.Label(
            self.forgot_window,
            text="Enter your User ID and Email to reset password",
            font=('Arial', 11),
            bg='#f0f0f0'
        ).pack(pady=5)
        
        # User ID
        tk.Label(
            self.forgot_window,
            text="User ID:",
            font=('Arial', 12),
            bg='#f0f0f0'
        ).pack(pady=(10, 0))
        
        user_id_entry = tk.Entry(
            self.forgot_window,
            font=('Arial', 12),
            width=30
        )
        user_id_entry.pack(pady=5)
        
        # Email
        tk.Label(
            self.forgot_window,
            text="Email:",
            font=('Arial', 12),
            bg='#f0f0f0'
        ).pack(pady=(10, 0))
        
        email_entry = tk.Entry(
            self.forgot_window,
            font=('Arial', 12),
            width=30
        )
        email_entry.pack(pady=5)
        
        def reset_password():
            user_id = user_id_entry.get().strip()
            email = email_entry.get().strip()
            
            if not user_id or not email:
                messagebox.showerror("Error", "Please fill in all fields!")
                return
            
            conn = self.get_db_connection()
            if not conn:
                return
            
            try:
                cursor = conn.cursor(dictionary=True)
                # Check if user exists with given user_id and email
                cursor.execute("SELECT * FROM users WHERE user_id = %s AND email = %s", (user_id, email))
                user = cursor.fetchone()
                
                if user:
                    # Generate new password
                    import random
                    import string
                    new_password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
                    hashed_password = self.hash_password(new_password)
                    
                    # Update password
                    cursor.execute("UPDATE users SET password = %s WHERE user_id = %s", 
                                 (hashed_password, user_id))
                    conn.commit()
                    
                    messagebox.showinfo("Success", 
                                      f"Password reset successful!\n\nYour new password is: {new_password}\n\nPlease save this password and login.")
                    self.forgot_window.destroy()
                else:
                    messagebox.showerror("Error", "User ID and Email combination not found!")
                
                cursor.close()
                conn.close()
                
            except Error as e:
                messagebox.showerror("Database Error", f"Failed to reset password: {e}")
        
        # Reset button
        tk.Button(
            self.forgot_window,
            text="Reset Password",
            font=('Arial', 12),
            bg='#FF9800',
            fg='white',
            width=20,
            command=reset_password
        ).pack(pady=20)
        
        # Close button
        tk.Button(
            self.forgot_window,
            text="Close",
            font=('Arial', 12),
            bg='#f44336',
            fg='white',
            width=20,
            command=self.forgot_window.destroy
        ).pack()
    
    def open_signup(self):
        """Open signup window"""
        self.window.destroy()
        subprocess.Popen([sys.executable, 'signup.py'])
    
    def open_dashboard(self, user):
        """Open dashboard with user info"""
        self.window.destroy()
        subprocess.Popen([sys.executable, 'dashboard.py', str(user['user_id']), 
                         user['username'], user['email']])
    
    def create_widgets(self):
        # Main frame
        main_frame = tk.Frame(self.window, bg='#f0f0f0', padx=40, pady=40)
        main_frame.pack(expand=True, fill='both')
        
        # Title
        tk.Label(
            main_frame,
            text="Login",
            font=('Arial', 24, 'bold'),
            bg='#f0f0f0',
            fg='#333'
        ).pack(pady=20)
        
        # User ID
        tk.Label(
            main_frame,
            text="User ID:",
            font=('Arial', 12),
            bg='#f0f0f0',
            anchor='w'
        ).pack(fill='x')
        
        self.user_id_entry = tk.Entry(
            main_frame,
            font=('Arial', 12),
            bd=2,
            relief='solid'
        )
        self.user_id_entry.pack(fill='x', pady=(5, 15))
        
        # Password
        tk.Label(
            main_frame,
            text="Password:",
            font=('Arial', 12),
            bg='#f0f0f0',
            anchor='w'
        ).pack(fill='x')
        
        self.password_entry = tk.Entry(
            main_frame,
            font=('Arial', 12),
            show="•",
            bd=2,
            relief='solid'
        )
        self.password_entry.pack(fill='x', pady=(5, 20))
        
        def do_login():
            user_id = self.user_id_entry.get().strip()
            password = self.password_entry.get()
            
            if not user_id or not password:
                messagebox.showerror("Error", "Please fill in all fields!")
                return
            
            success, user = self.verify_login(user_id, password)
            
            if success:
                messagebox.showinfo("Success", f"Welcome {user['username']}!")
                self.open_dashboard(user)
            else:
                messagebox.showerror("Error", "Invalid User ID or Password!")
        
        # Login button
        tk.Button(
            main_frame,
            text="Login",
            font=('Arial', 12, 'bold'),
            bg='#4CAF50',
            fg='white',
            height=2,
            command=do_login
        ).pack(fill='x', pady=10)
        
        # Signup button
        tk.Button(
            main_frame,
            text="Create New Account",
            font=('Arial', 12),
            bg='#2196F3',
            fg='white',
            height=2,
            command=self.open_signup
        ).pack(fill='x', pady=5)
        
        # Forgot Password button
        tk.Button(
            main_frame,
            text="Forgot Password?",
            font=('Arial', 12),
            bg='#FF9800',
            fg='white',
            height=2,
            command=self.open_forgot_password
        ).pack(fill='x', pady=5)
        
        # Bind Enter key
        self.window.bind('<Return>', lambda event: do_login())
    
    def run(self):
        self.window.mainloop()

if __name__ == "__main__":
    app = LoginApp()
    app.run()
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'stacs_secret_key_2024'

def get_db_connection():
    conn = sqlite3.connect('stacs.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_simple_db():
    """Initialize a simple database for testing"""
    conn = get_db_connection()
    
    # Users table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    
    # Create admin user if not exists
    admin_exists = conn.execute('SELECT COUNT(*) as count FROM users WHERE username = ?', ('admin',)).fetchone()
    if admin_exists['count'] == 0:
        hashed_password = generate_password_hash('admin123')
        conn.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)', ('admin', hashed_password, 'admin'))
        conn.commit()
    
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            
            if user['role'] == 'admin':
                return jsonify({'success': True, 'redirect': '/admin/dashboard'})
            else:
                return jsonify({'success': True, 'redirect': '/hod/dashboard'})
        else:
            return jsonify({'success': False, 'message': 'Invalid credentials'})
    
    return render_template('login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return '<h1>Admin Dashboard</h1><p>Welcome to STACS Admin Panel!</p><a href="/logout">Logout</a>'

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    # Remove old database
    if os.path.exists('stacs.db'):
        os.remove('stacs.db')
    
    # Initialize database
    init_simple_db()
    
    print("🚀 STACS Simple Test Server Starting...")
    print("📍 Access at: http://localhost:5000")
    print("🔑 Login: admin / admin123")
    
    app.run(debug=True, port=5000)

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import json
import pandas as pd
import io
import logging
from datetime import datetime
import os

# Import our custom modules
from database import init_db, get_db_connection
from timetable_generator import TimetableGenerator
from utils import setup_logging
from api_routes import api

app = Flask(__name__)
app.secret_key = 'stacs_secret_key_2024'

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Initialize database
init_db()

# Register blueprints
app.register_blueprint(api)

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
        user = conn.execute(
            'SELECT * FROM users WHERE username = ?', (username,)
        ).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['department'] = user['department']
            
            logger.info(f"User {username} logged in successfully")
            
            if user['role'] == 'admin':
                return jsonify({'success': True, 'redirect': '/admin/dashboard'})
            else:
                return jsonify({'success': True, 'redirect': '/hod/dashboard'})
        else:
            return jsonify({'success': False, 'message': 'Invalid credentials'})
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    username = session.get('username', 'Unknown')
    session.clear()
    logger.info(f"User {username} logged out")
    return redirect(url_for('index'))

# Admin Routes
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/dashboard.html')

@app.route('/admin/courses')
def admin_courses():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/courses.html')

@app.route('/admin/teachers')
def admin_teachers():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/teachers.html')

@app.route('/admin/departments')
def admin_departments():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/departments.html')

@app.route('/admin/classrooms')
def admin_classrooms():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/classrooms.html')

@app.route('/admin/general-data')
def admin_general_data():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/general_data.html')

@app.route('/admin/generate-timetable')
def admin_generate_timetable():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/generate_timetable.html')

@app.route('/admin/timetables')
def admin_timetables():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/timetables.html')

@app.route('/admin/timetables/<int:timetable_id>')
def admin_view_timetable(timetable_id):
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/view_timetable.html', timetable_id=timetable_id)

@app.route('/admin/timetables/<int:timetable_id>/edit')
def admin_edit_timetable(timetable_id):
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/edit_timetable.html', timetable_id=timetable_id)

@app.route('/admin/timetable-requests')
def admin_timetable_requests():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin/timetable_requests.html')

# HOD Routes
@app.route('/hod/dashboard')
def hod_dashboard():
    if 'user_id' not in session or session['role'] != 'hod':
        return redirect(url_for('login'))
    return render_template('hod/dashboard.html')

@app.route('/hod/review-timetables')
def hod_review_timetables():
    if 'user_id' not in session or session['role'] != 'hod':
        return redirect(url_for('login'))
    return render_template('hod/review_timetables.html')

@app.route('/hod/approve-timetable')
def hod_approve_timetable():
    if 'user_id' not in session or session['role'] != 'hod':
        return redirect(url_for('login'))
    return render_template('hod/approve_timetable.html')

@app.route('/hod/master-timetable')
def hod_master_timetable():
    if 'user_id' not in session or session['role'] != 'hod':
        return redirect(url_for('login'))
    return render_template('hod/master_timetable.html')

@app.route('/hod/teacher-availability')
def hod_teacher_availability():
    if 'user_id' not in session or session['role'] != 'hod':
        return redirect(url_for('login'))
    return render_template('hod/teacher_availability.html')

@app.route('/hod/classroom-availability')
def hod_classroom_availability():
    if 'user_id' not in session or session['role'] != 'hod':
        return redirect(url_for('login'))
    return render_template('hod/classroom_availability.html')

@app.route('/hod/substitution')
def hod_substitution():
    if 'user_id' not in session or session['role'] != 'hod':
        return redirect(url_for('login'))
    return render_template('hod/substitution.html')

if __name__ == '__main__':
    app.run(debug=True, port=5000)

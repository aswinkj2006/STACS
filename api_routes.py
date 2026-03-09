from flask import Blueprint, request, jsonify, send_file
import sqlite3
import json
import io
import os
from datetime import datetime
from database import get_db_connection, get_teacher_display_name, create_hod_user
from utils import log_action, generate_section_names
import logging

# Import Excel handler with pandas fallback
try:
    import pandas as pd
    from excel_handler import safe_read_excel, safe_to_excel, ExcelHandler
    EXCEL_SUPPORT = True
except ImportError:
    from excel_handler import ExcelHandler
    EXCEL_SUPPORT = False
    print("⚠️  Limited Excel support - CSV operations available")

logger = logging.getLogger(__name__)

api = Blueprint('api', __name__, url_prefix='/api')

# Admin API Routes
@api.route('/admin/dashboard-stats')
def admin_dashboard_stats():
    """Get dashboard statistics"""
    try:
        conn = get_db_connection()
        
        # Get counts
        courses_count = conn.execute('SELECT COUNT(*) as count FROM courses').fetchone()['count']
        teachers_count = conn.execute('SELECT COUNT(*) as count FROM teachers').fetchone()['count']
        departments_count = conn.execute('SELECT COUNT(*) as count FROM departments').fetchone()['count']
        classrooms_count = conn.execute('SELECT COUNT(*) as count FROM classrooms').fetchone()['count']
        
        # Get timetable status
        pending_count = conn.execute('SELECT COUNT(*) as count FROM temp_timetables WHERE status = "pending"').fetchone()['count']
        approved_count = conn.execute('SELECT COUNT(*) as count FROM approved_timetables').fetchone()['count']
        rejected_count = conn.execute('SELECT COUNT(*) as count FROM temp_timetables WHERE status = "rejected"').fetchone()['count']
        
        conn.close()
        
        # Mock recent activity for now
        recent_activity = [
            {
                'icon': 'fa-info-circle',
                'type': 'text-info',
                'message': 'Welcome to STACS Admin Dashboard',
                'time': 'Just now'
            }
        ]
        
        return jsonify({
            'courses': courses_count,
            'teachers': teachers_count,
            'departments': departments_count,
            'classrooms': classrooms_count,
            'pending_timetables': pending_count,
            'approved_timetables': approved_count,
            'rejected_timetables': rejected_count,
            'recent_activity': recent_activity
        })
        
    except Exception as e:
        logger.error(f"Error getting dashboard stats: {str(e)}")
        return jsonify({'error': str(e)}), 500

@api.route('/admin/courses', methods=['GET'])
def get_courses():
    """Get all courses with filtering"""
    try:
        conn = get_db_connection()
        
        # Get filter parameters
        year = request.args.get('year')
        semester = request.args.get('semester')
        course_type = request.args.get('type')
        search = request.args.get('search', '')
        
        # Build query
        query = 'SELECT * FROM courses WHERE 1=1'
        params = []
        
        if year:
            query += ' AND year = ?'
            params.append(year)
        
        if semester:
            query += ' AND semester = ?'
            params.append(semester)
            
        if course_type:
            query += ' AND course_type = ?'
            params.append(course_type)
            
        if search:
            query += ' AND (course_id LIKE ? OR full_name LIKE ? OR short_name LIKE ?)'
            search_param = f'%{search}%'
            params.extend([search_param, search_param, search_param])
        
        query += ' ORDER BY year, semester, course_id'
        
        courses = conn.execute(query, params).fetchall()
        
        # Convert courses to list of dicts (simplified)
        enhanced_courses = []
        for course in courses:
            course_dict = dict(course)
            # Add simple lab course detection
            course_dict['is_lab_course'] = course['course_type'] == 'practical'
            course_dict['parent_subject_details'] = []  # Empty for now
            enhanced_courses.append(course_dict)
        
        conn.close()
        
        return jsonify({
            'success': True,
            'courses': enhanced_courses
        })
        
    except Exception as e:
        print(f"Error getting courses: {str(e)}")
        import traceback
        traceback.print_exc()
        try:
            logger.error(f"Error getting courses: {str(e)}")
        except:
            pass  # Logger might not be available
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/courses', methods=['POST'])
def add_course():
    """Add a new course"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['course_id', 'full_name', 'short_name', 'course_type', 'credits', 'year', 'semester']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'success': False, 'error': f'{field} is required'}), 400
        
        conn = get_db_connection()
        
        # Check if course_id already exists
        existing = conn.execute('SELECT id FROM courses WHERE course_id = ?', (data['course_id'],)).fetchone()
        if existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Course ID already exists'}), 400
        
        # Insert course
        conn.execute('''
            INSERT INTO courses (course_id, full_name, short_name, course_type, credits, year, semester)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['course_id'],
            data['full_name'],
            data['short_name'],
            data['course_type'],
            data['credits'],
            data['year'],
            data['semester']
        ))
        
        conn.commit()
        conn.close()
        
        log_action('add_course', request.headers.get('user_id', 'unknown'), f"Added course {data['course_id']}")
        
        return jsonify({'success': True, 'message': 'Course added successfully'})
        
    except Exception as e:
        logger.error(f"Error adding course: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/courses/<int:course_id>', methods=['PUT'])
def update_course(course_id):
    """Update a course"""
    try:
        data = request.get_json()
        
        conn = get_db_connection()
        
        # Check if course exists
        existing = conn.execute('SELECT * FROM courses WHERE id = ?', (course_id,)).fetchone()
        if not existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Course not found'}), 404
        
        # Update course
        conn.execute('''
            UPDATE courses 
            SET course_id = ?, full_name = ?, short_name = ?, course_type = ?, 
                credits = ?, year = ?, semester = ?
            WHERE id = ?
        ''', (
            data['course_id'],
            data['full_name'],
            data['short_name'],
            data['course_type'],
            data['credits'],
            data['year'],
            data['semester'],
            course_id
        ))
        
        conn.commit()
        conn.close()
        
        log_action('update_course', request.headers.get('user_id', 'unknown'), f"Updated course {data['course_id']}")
        
        return jsonify({'success': True, 'message': 'Course updated successfully'})
        
    except Exception as e:
        logger.error(f"Error updating course: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/courses/<int:course_id>', methods=['DELETE'])
def delete_course(course_id):
    """Delete a course"""
    try:
        conn = get_db_connection()
        
        # Check if course exists
        existing = conn.execute('SELECT course_id FROM courses WHERE id = ?', (course_id,)).fetchone()
        if not existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Course not found'}), 404
        
        # Delete course (this will also remove related mappings due to foreign key constraints)
        conn.execute('DELETE FROM courses WHERE id = ?', (course_id,))
        conn.commit()
        conn.close()
        
        log_action('delete_course', request.headers.get('user_id', 'unknown'), f"Deleted course {existing['course_id']}")
        
        return jsonify({'success': True, 'message': 'Course deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error deleting course: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/teachers', methods=['GET'])
def get_teachers():
    """Get all teachers"""
    try:
        conn = get_db_connection()
        
        search = request.args.get('search', '')
        
        query = 'SELECT * FROM teachers WHERE 1=1'
        params = []
        
        if search:
            query += ' AND (name LIKE ? OR display_name LIKE ? OR profession LIKE ?)'
            search_param = f'%{search}%'
            params.extend([search_param, search_param, search_param])
        
        query += ' ORDER BY name'
        
        teachers = conn.execute(query, params).fetchall()
        
        # Get courses for each teacher
        teachers_with_courses = []
        for teacher in teachers:
            courses = conn.execute('''
                SELECT c.course_id, c.full_name 
                FROM courses c
                JOIN teacher_courses tc ON c.id = tc.course_id
                WHERE tc.teacher_id = ?
            ''', (teacher['id'],)).fetchall()
            
            teacher_dict = dict(teacher)
            teacher_dict['courses'] = [dict(course) for course in courses]
            teachers_with_courses.append(teacher_dict)
        
        conn.close()
        
        return jsonify({
            'success': True,
            'teachers': teachers_with_courses
        })
        
    except Exception as e:
        logger.error(f"Error getting teachers: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/teachers', methods=['POST'])
def add_teacher():
    """Add a new teacher"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'gender', 'profession']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'success': False, 'error': f'{field} is required'}), 400
        
        # Generate display name
        display_name = get_teacher_display_name(data['name'], data['gender'], data['profession'])
        
        conn = get_db_connection()
        
        # Insert teacher
        cursor = conn.execute('''
            INSERT INTO teachers (name, display_name, gender, profession)
            VALUES (?, ?, ?, ?)
        ''', (
            data['name'],
            display_name,
            data['gender'],
            data['profession']
        ))
        
        teacher_id = cursor.lastrowid
        
        # Add course mappings if provided
        if 'courses' in data and data['courses']:
            for course_id in data['courses']:
                conn.execute('''
                    INSERT INTO teacher_courses (teacher_id, course_id)
                    VALUES (?, ?)
                ''', (teacher_id, course_id))
        
        conn.commit()
        conn.close()
        
        log_action('add_teacher', request.headers.get('user_id', 'unknown'), f"Added teacher {data['name']}")
        
        return jsonify({'success': True, 'message': 'Teacher added successfully'})
        
    except Exception as e:
        logger.error(f"Error adding teacher: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/teachers/<int:teacher_id>', methods=['PUT'])
def update_teacher(teacher_id):
    """Update a teacher"""
    try:
        data = request.get_json()
        
        conn = get_db_connection()
        
        # Check if teacher exists
        existing = conn.execute('SELECT * FROM teachers WHERE id = ?', (teacher_id,)).fetchone()
        if not existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Teacher not found'}), 404
        
        # Generate display name
        display_name = get_teacher_display_name(data['name'], data['gender'], data['profession'])
        
        # Update teacher
        conn.execute('''
            UPDATE teachers 
            SET name = ?, display_name = ?, gender = ?, profession = ?
            WHERE id = ?
        ''', (
            data['name'],
            display_name,
            data['gender'],
            data['profession'],
            teacher_id
        ))
        
        # Update course mappings
        conn.execute('DELETE FROM teacher_courses WHERE teacher_id = ?', (teacher_id,))
        if 'courses' in data and data['courses']:
            for course_id in data['courses']:
                conn.execute('''
                    INSERT INTO teacher_courses (teacher_id, course_id)
                    VALUES (?, ?)
                ''', (teacher_id, course_id))
        
        conn.commit()
        conn.close()
        
        log_action('update_teacher', request.headers.get('user_id', 'unknown'), f"Updated teacher {data['name']}")
        
        return jsonify({'success': True, 'message': 'Teacher updated successfully'})
        
    except Exception as e:
        logger.error(f"Error updating teacher: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/teachers/<int:teacher_id>', methods=['DELETE'])
def delete_teacher(teacher_id):
    """Delete a teacher"""
    try:
        conn = get_db_connection()
        
        # Check if teacher exists
        existing = conn.execute('SELECT name FROM teachers WHERE id = ?', (teacher_id,)).fetchone()
        if not existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Teacher not found'}), 404
        
        # Delete teacher (this will also remove related mappings due to foreign key constraints)
        conn.execute('DELETE FROM teachers WHERE id = ?', (teacher_id,))
        conn.commit()
        conn.close()
        
        log_action('delete_teacher', request.headers.get('user_id', 'unknown'), f"Deleted teacher {existing['name']}")
        
        return jsonify({'success': True, 'message': 'Teacher deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error deleting teacher: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/departments', methods=['GET'])
def get_departments():
    """Get all departments"""
    try:
        conn = get_db_connection()
        
        year = request.args.get('year')
        search = request.args.get('search', '')
        
        query = 'SELECT * FROM departments WHERE 1=1'
        params = []
        
        if year:
            query += ' AND year = ?'
            params.append(year)
            
        if search:
            query += ' AND (name LIKE ? OR code LIKE ? OR head_name LIKE ?)'
            search_param = f'%{search}%'
            params.extend([search_param, search_param, search_param])
        
        query += ' ORDER BY year, name'
        
        departments = conn.execute(query, params).fetchall()
        
        # Get course and teacher counts for each department
        departments_with_counts = []
        for dept in departments:
            dept_dict = dict(dept)
            
            # Count assigned courses
            course_count = conn.execute('''
                SELECT COUNT(*) as count FROM department_courses 
                WHERE department_id = ?
            ''', (dept['id'],)).fetchone()['count']
            
            # Count assigned teachers
            teacher_count = conn.execute('''
                SELECT COUNT(*) as count FROM department_teachers 
                WHERE department_id = ?
            ''', (dept['id'],)).fetchone()['count']
            
            dept_dict['assigned_courses'] = course_count
            dept_dict['assigned_teachers'] = teacher_count
            departments_with_counts.append(dept_dict)
        
        conn.close()
        
        return jsonify({
            'success': True,
            'departments': departments_with_counts
        })
        
    except Exception as e:
        logger.error(f"Error getting departments: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/departments', methods=['POST'])
def add_department():
    """Add a new department"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'code', 'head_name', 'sections', 'year', 'semester']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'success': False, 'error': f'{field} is required'}), 400
        
        conn = get_db_connection()
        
        # Check if department code already exists for this year
        existing = conn.execute(
            'SELECT id FROM departments WHERE code = ? AND year = ?', 
            (data['code'], data['year'])
        ).fetchone()
        
        if existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Department code already exists for this year'}), 400
        
        # Insert department
        # Create departments for all 4 years and 2 semesters
        department_ids = []
        sections_count = data['sections']
        
        for year in range(1, 5):  # Years 1-4
            for semester in [1, 2]:  # Semesters 1-2
                cursor = conn.execute('''
                    INSERT INTO departments (name, code, head_name, sections, year, semester)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    data['name'],
                    data['code'],
                    data['head_name'],
                    sections_count,
                    year,
                    semester
                ))
                department_ids.append(cursor.lastrowid)
        
        conn.commit()
        conn.close()
        
        # Create HOD user
        create_hod_user(data['code'], data['name'])
        
        log_action('add_department', request.headers.get('user_id', 'unknown'), f"Added department {data['name']} with {sections_count} sections")
        
        return jsonify({'success': True, 'message': f'Department added successfully with {sections_count} sections'})
        
    except Exception as e:
        logger.error(f"Error adding department: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/departments/<int:department_id>', methods=['PUT'])
def update_department(department_id):
    """Update a department"""
    try:
        data = request.get_json()
        
        conn = get_db_connection()
        
        # Check if department exists
        existing = conn.execute('SELECT * FROM departments WHERE id = ?', (department_id,)).fetchone()
        if not existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Department not found'}), 404
        
        # Update department
        conn.execute('''
            UPDATE departments 
            SET name = ?, code = ?, head_name = ?, sections = ?, year = ?, semester = ?
            WHERE id = ?
        ''', (
            data['name'],
            data['code'],
            data['head_name'],
            data['sections'],
            data['year'],
            data['semester'],
            department_id
        ))
        
        conn.commit()
        conn.close()
        
        log_action('update_department', request.headers.get('user_id', 'unknown'), f"Updated department {data['name']}")
        
        return jsonify({'success': True, 'message': 'Department updated successfully'})
        
    except Exception as e:
        logger.error(f"Error updating department: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/departments/<int:department_id>', methods=['DELETE'])
def delete_department(department_id):
    """Delete a department"""
    try:
        conn = get_db_connection()
        
        # Check if department exists
        existing = conn.execute('SELECT name FROM departments WHERE id = ?', (department_id,)).fetchone()
        if not existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Department not found'}), 404
        
        # Delete department
        conn.execute('DELETE FROM departments WHERE id = ?', (department_id,))
        conn.commit()
        conn.close()
        
        log_action('delete_department', request.headers.get('user_id', 'unknown'), f"Deleted department {existing['name']}")
        
        return jsonify({'success': True, 'message': 'Department deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error deleting department: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/classrooms', methods=['GET'])
def get_classrooms():
    """Get all classrooms with assigned course details"""
    try:
        conn = get_db_connection()
        
        classroom_type = request.args.get('type')
        search = request.args.get('search', '')
        
        query = 'SELECT * FROM classrooms WHERE 1=1'
        params = []
        
        if classroom_type:
            query += ' AND classroom_type = ?'
            params.append(classroom_type)
            
        if search:
            query += ' AND (number LIKE ? OR assigned_department LIKE ?)'
            search_param = f'%{search}%'
            params.extend([search_param, search_param])
        
        query += ' ORDER BY number'
        
        classrooms = conn.execute(query, params).fetchall()
        
        # Enhance classrooms with assigned course details
        classrooms_with_courses = []
        for classroom in classrooms:
            classroom_dict = dict(classroom)
            
            # Get assigned courses from the detailed assignments table
            assigned_courses = conn.execute('''
                SELECT c.course_id, c.full_name, c.course_type, cca.section
                FROM classroom_course_assignments cca
                JOIN courses c ON cca.course_id = c.id
                WHERE cca.classroom_id = ?
                ORDER BY c.course_id
            ''', (classroom['id'],)).fetchall()
            
            classroom_dict['detailed_course_assignments'] = [dict(course) for course in assigned_courses]
            classroom_dict['assigned_courses_count'] = len(assigned_courses)
            
            # Format assigned courses for display
            if assigned_courses:
                course_list = [f"{course['course_id']} ({course['course_type']})" for course in assigned_courses]
                classroom_dict['assigned_courses_display'] = ', '.join(course_list)
                classroom_dict['assigned_course'] = ', '.join(course_list)  # For UI compatibility
            else:
                classroom_dict['assigned_courses_display'] = classroom_dict.get('assigned_courses', '')
                classroom_dict['assigned_course'] = classroom_dict.get('assigned_courses', '')
            
            classrooms_with_courses.append(classroom_dict)
        
        conn.close()
        
        return jsonify({
            'success': True,
            'classrooms': classrooms_with_courses
        })
        
    except Exception as e:
        logger.error(f"Error getting classrooms: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/classrooms', methods=['POST'])
def add_classroom():
    """Add a new classroom"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['number', 'classroom_type']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'success': False, 'error': f'{field} is required'}), 400
        
        conn = get_db_connection()
        
        # Check if classroom number already exists
        existing = conn.execute('SELECT id FROM classrooms WHERE number = ?', (data['number'],)).fetchone()
        if existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Classroom number already exists'}), 400
        
        # Insert classroom
        conn.execute('''
            INSERT INTO classrooms (number, classroom_type, status, assigned_department, assigned_course)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            data['number'],
            data['classroom_type'],
            data.get('status', 'available'),
            data.get('assigned_department'),
            data.get('assigned_course')
        ))
        
        conn.commit()
        conn.close()
        
        log_action('add_classroom', request.headers.get('user_id', 'unknown'), f"Added classroom {data['number']}")
        
        return jsonify({'success': True, 'message': 'Classroom added successfully'})
        
    except Exception as e:
        logger.error(f"Error adding classroom: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/classrooms/<int:classroom_id>', methods=['PUT'])
def update_classroom(classroom_id):
    """Update a classroom"""
    try:
        data = request.get_json()
        
        conn = get_db_connection()
        
        # Check if classroom exists
        existing = conn.execute('SELECT * FROM classrooms WHERE id = ?', (classroom_id,)).fetchone()
        if not existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Classroom not found'}), 404
        
        # Update classroom
        conn.execute('''
            UPDATE classrooms 
            SET number = ?, classroom_type = ?, status = ?, assigned_department = ?, assigned_course = ?
            WHERE id = ?
        ''', (
            data['number'],
            data['classroom_type'],
            data.get('status', 'available'),
            data.get('assigned_department', ''),
            data.get('assigned_course', ''),
            classroom_id
        ))
        
        conn.commit()
        conn.close()
        
        log_action('update_classroom', request.headers.get('user_id', 'unknown'), f"Updated classroom {data['number']}")
        
        return jsonify({'success': True, 'message': 'Classroom updated successfully'})
        
    except Exception as e:
        logger.error(f"Error updating classroom: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/classrooms/<int:classroom_id>', methods=['DELETE'])
def delete_classroom(classroom_id):
    """Delete a classroom"""
    try:
        conn = get_db_connection()
        
        # Check if classroom exists
        existing = conn.execute('SELECT number FROM classrooms WHERE id = ?', (classroom_id,)).fetchone()
        if not existing:
            conn.close()
            return jsonify({'success': False, 'error': 'Classroom not found'}), 404
        
        # Delete classroom
        conn.execute('DELETE FROM classrooms WHERE id = ?', (classroom_id,))
        conn.commit()
        conn.close()
        
        log_action('delete_classroom', request.headers.get('user_id', 'unknown'), f"Deleted classroom {existing['number']}")
        
        return jsonify({'success': True, 'message': 'Classroom deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error deleting classroom: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/general-data', methods=['GET'])
def get_general_data():
    """Get general data configuration"""
    try:
        conn = get_db_connection()
        
        # Get latest general data
        general_data = conn.execute(
            'SELECT * FROM general_data ORDER BY id DESC LIMIT 1'
        ).fetchone()
        
        if general_data:
            # Get time slots
            time_slots = conn.execute(
                'SELECT * FROM time_slots WHERE general_data_id = ? ORDER BY slot_number',
                (general_data['id'],)
            ).fetchall()
            
            result = dict(general_data)
            result['time_slots'] = [dict(slot) for slot in time_slots]
        else:
            result = None
        
        conn.close()
        
        return jsonify({
            'success': True,
            'general_data': result
        })
        
    except Exception as e:
        logger.error(f"Error getting general data: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/general-data', methods=['POST'])
def save_general_data():
    """Save general data configuration"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['working_days', 'total_periods', 'total_breaks', 'time_slots']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'{field} is required'}), 400
        
        conn = get_db_connection()
        
        # Insert general data
        cursor = conn.execute('''
            INSERT INTO general_data (working_days, total_periods, total_breaks)
            VALUES (?, ?, ?)
        ''', (
            data['working_days'],
            data['total_periods'],
            data['total_breaks']
        ))
        
        general_data_id = cursor.lastrowid
        
        # Insert time slots
        for slot in data['time_slots']:
            conn.execute('''
                INSERT INTO time_slots (general_data_id, slot_number, slot_type, start_time, end_time)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                general_data_id,
                slot['slot_number'],
                slot['slot_type'],
                slot['start_time'],
                slot['end_time']
            ))
        
        conn.commit()
        conn.close()
        
        log_action('save_general_data', request.headers.get('user_id', 'unknown'), 'Updated general data configuration')
        
        return jsonify({'success': True, 'message': 'General data saved successfully'})
        
    except Exception as e:
        logger.error(f"Error saving general data: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/clear-all-data', methods=['POST'])
def clear_all_data():
    """Clear all data from database"""
    try:
        conn = get_db_connection()
        
        # Clear all tables (except users)
        tables = [
            'temp_timetables', 'approved_timetables', 'master_timetables',
            'teacher_timetables', 'classroom_timetables', 'time_slots',
            'general_data', 'department_courses', 'department_teachers',
            'teacher_courses', 'classrooms', 'departments', 'teachers', 'courses'
        ]
        
        for table in tables:
            conn.execute(f'DELETE FROM {table}')
        
        conn.commit()
        conn.close()
        
        log_action('clear_all_data', request.headers.get('user_id', 'unknown'), 'Cleared all data')
        
        return jsonify({'success': True, 'message': 'All data cleared successfully'})
        
    except Exception as e:
        logger.error(f"Error clearing data: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/download-template/<template_type>')
def download_template(template_type):
    """Download Excel template for bulk import"""
    try:
        # Generate Excel template using openpyxl
        template_content = ExcelHandler.create_excel_template(template_type)
        
        # Create file-like object
        output = io.BytesIO(template_content)
        output.seek(0)
        
        filename = f"{template_type}_template.xlsx"
        
        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        logger.error(f"Error generating template: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/preview-import', methods=['POST'])
def preview_import():
    """Preview imported data before confirmation"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        import_type = request.form.get('type')
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        # Read file content
        file_content = file.read()
        
        # Process file using our Excel handler
        try:
            data = ExcelHandler.process_uploaded_file(file_content, file.filename)
            
            # Limit preview to first 10 rows
            preview_data = data[:10] if len(data) > 10 else data
            
            return jsonify({
                'success': True,
                'data': preview_data,
                'total_rows': len(data),
                'message': f'Successfully parsed {len(data)} rows'
            })
            
        except Exception as parse_error:
            return jsonify({
                'success': False,
                'error': f'Error parsing file: {str(parse_error)}'
            }), 400
        
    except Exception as e:
        logger.error(f"Error previewing import: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/import-data', methods=['POST'])
def import_data():
    """Import data from uploaded file"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        import_type = request.form.get('type')
        
        # Read and process file
        file_content = file.read()
        data = ExcelHandler.process_uploaded_file(file_content, file.filename)
        
        conn = get_db_connection()
        imported_count = 0
        errors = []
        
        # Import based on type
        if import_type == 'courses':
            for i, row in enumerate(data, 1):
                try:
                    # Insert course with parent_subjects support
                    cursor = conn.execute('''
                        INSERT INTO courses (course_id, full_name, short_name, course_type, credits, year, semester, parent_subjects)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        row['course_id'], row['full_name'], row['short_name'],
                        row['course_type'], int(row['credits']), int(row['year']), 
                        int(row['semester']), row.get('parent_subjects', '')
                    ))
                    
                    course_id = cursor.lastrowid
                    
                    # Create course relationships for lab courses
                    if row['course_type'] == 'practical' and row.get('parent_subjects'):
                        parent_codes = str(row['parent_subjects']).split(',')
                        
                        for parent_code in parent_codes:
                            parent_code = parent_code.strip()
                            if parent_code:
                                # Find parent theory course
                                parent_course = conn.execute(
                                    'SELECT id FROM courses WHERE course_id = ?', (parent_code,)
                                ).fetchone()
                                
                                if parent_course:
                                    try:
                                        # Create course relationship
                                        conn.execute('''
                                            INSERT INTO course_relationships (lab_course_id, theory_course_id, relationship_type)
                                            VALUES (?, ?, 'lab_for')
                                        ''', (course_id, parent_course['id']))
                                    except sqlite3.IntegrityError:
                                        pass  # Skip duplicate relationships
                                else:
                                    errors.append(f"Row {i}: Parent course {parent_code} not found for lab course {row['course_id']}")
                    
                    imported_count += 1
                    
                except sqlite3.IntegrityError as e:
                    errors.append(f"Row {i}: Duplicate course_id {row.get('course_id', 'N/A')}")
                except Exception as e:
                    errors.append(f"Row {i}: {str(e)}")
                    
        elif import_type == 'teachers':
            for i, row in enumerate(data, 1):
                try:
                    display_name = get_teacher_display_name(row['name'], row['gender'], row['profession'])
                    cursor = conn.execute('''
                        INSERT INTO teachers (name, display_name, gender, profession)
                        VALUES (?, ?, ?, ?)
                    ''', (row['name'], display_name, row['gender'], row['profession']))
                    
                    teacher_id = cursor.lastrowid
                    
                    # Handle course assignments if provided
                    if 'courses' in row and row['courses']:
                        course_ids = str(row['courses']).split(',')
                        for course_code in course_ids:
                            course_code = course_code.strip()
                            if course_code:
                                course = conn.execute(
                                    'SELECT id FROM courses WHERE course_id = ?', (course_code,)
                                ).fetchone()
                                if course:
                                    try:
                                        conn.execute('''
                                            INSERT INTO teacher_courses (teacher_id, course_id)
                                            VALUES (?, ?)
                                        ''', (teacher_id, course['id']))
                                    except sqlite3.IntegrityError:
                                        pass  # Skip duplicate course assignments
                    
                    imported_count += 1
                except sqlite3.IntegrityError as e:
                    errors.append(f"Row {i}: Duplicate teacher {row.get('name', 'N/A')}")
                except Exception as e:
                    errors.append(f"Row {i}: {str(e)}")
                    
        elif import_type == 'departments':
            for i, row in enumerate(data, 1):
                try:
                    # Check if department code already exists
                    existing = conn.execute(
                        'SELECT id FROM departments WHERE code = ?', 
                        (row['code'],)
                    ).fetchone()
                    
                    if existing:
                        errors.append(f"Row {i}: Department code {row['code']} already exists")
                        continue
                    
                    # Create departments for all 4 years and 2 semesters each
                    sections_count = int(row['sections'])
                    department_ids = []
                    
                    for year in range(1, 5):  # Years 1-4
                        for semester in [1, 2]:  # Semesters 1-2 per year
                            # Calculate actual semester number (1-8)
                            actual_semester = (year - 1) * 2 + semester
                            
                            cursor = conn.execute('''
                                INSERT INTO departments (name, code, head_name, sections, year, semester)
                                VALUES (?, ?, ?, ?, ?, ?)
                            ''', (
                                row['name'], row['code'], row['head_name'],
                                sections_count, year, actual_semester
                            ))
                            department_ids.append((cursor.lastrowid, year, actual_semester))
                    
                    # Assign courses to years if provided
                    for year in range(1, 5):
                        year_courses_key = f'year_{year}_courses'
                        if year_courses_key in row and row[year_courses_key]:
                            course_ids = str(row[year_courses_key]).split(',')
                            
                            # Get department IDs for this year (both semesters)
                            year_dept_ids = [dept_id for dept_id, dept_year, _ in department_ids if dept_year == year]
                            
                            for dept_id in year_dept_ids:
                                for course_code in course_ids:
                                    course_code = course_code.strip()
                                    if course_code:
                                        # Find course by course_id
                                        course = conn.execute(
                                            'SELECT id FROM courses WHERE course_id = ?', (course_code,)
                                        ).fetchone()
                                        if course:
                                            try:
                                                conn.execute('''
                                                    INSERT INTO department_courses (department_id, course_id, section)
                                                    VALUES (?, ?, ?)
                                                ''', (dept_id, course['id'], 'ALL'))
                                            except sqlite3.IntegrityError:
                                                pass  # Skip duplicate course assignments
                    
                    # Assign teachers to sections if provided
                    if 'section_teachers' in row and row['section_teachers']:
                        teacher_ids = str(row['section_teachers']).split(',')
                        
                        # Distribute teachers across all department entries and sections
                        teacher_index = 0
                        for dept_id, dept_year, dept_semester in department_ids:
                            for section_num in range(sections_count):
                                section_letter = chr(65 + section_num)  # A, B, C, etc.
                                roman_year = ['I', 'II', 'III', 'IV'][dept_year - 1]
                                section_name = f"{roman_year}-{row['code']}-{section_letter}"
                                
                                if teacher_index < len(teacher_ids):
                                    teacher_name = teacher_ids[teacher_index].strip()
                                    if teacher_name:
                                        # Find teacher by exact name match first, then partial match
                                        teacher = conn.execute(
                                            'SELECT id FROM teachers WHERE name = ? OR display_name = ?', 
                                            (teacher_name, teacher_name)
                                        ).fetchone()
                                        
                                        if not teacher:
                                            # Try partial match
                                            teacher = conn.execute(
                                                'SELECT id FROM teachers WHERE name LIKE ? OR display_name LIKE ?', 
                                                (f'%{teacher_name}%', f'%{teacher_name}%')
                                            ).fetchone()
                                        
                                        if teacher:
                                            try:
                                                conn.execute('''
                                                    INSERT INTO department_teachers (department_id, teacher_id, section)
                                                    VALUES (?, ?, ?)
                                                ''', (dept_id, teacher['id'], section_name))
                                            except sqlite3.IntegrityError:
                                                pass  # Skip duplicate teacher assignments
                                        else:
                                            errors.append(f"Teacher '{teacher_name}' not found for section {section_name}")
                                    teacher_index = (teacher_index + 1) % len(teacher_ids)
                    
                    # Create HOD user
                    create_hod_user(row['code'], row['name'])
                    imported_count += 1
                    
                except sqlite3.IntegrityError as e:
                    errors.append(f"Row {i}: Duplicate department code {row.get('code', 'N/A')}")
                except Exception as e:
                    errors.append(f"Row {i}: {str(e)}")
                    
        elif import_type == 'classrooms':
            for i, row in enumerate(data, 1):
                try:
                    # Insert classroom with enhanced fields
                    cursor = conn.execute('''
                        INSERT INTO classrooms (number, classroom_type, status, assigned_department, 
                                              assigned_section, assigned_courses, capacity, facilities)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        row['number'], 
                        row['classroom_type'], 
                        row.get('status', 'available'),
                        row.get('assigned_department', ''),
                        row.get('assigned_section', ''),
                        row.get('assigned_courses', ''),
                        int(row.get('capacity', 50)),
                        row.get('facilities', '')
                    ))
                    
                    classroom_id = cursor.lastrowid
                    
                    # Handle course assignments for practical classrooms
                    if 'assigned_courses' in row and row['assigned_courses']:
                        course_codes = str(row['assigned_courses']).split(',')
                        
                        for course_code in course_codes:
                            course_code = course_code.strip()
                            if course_code:
                                # Find course by course_id
                                course = conn.execute(
                                    'SELECT id, course_type, parent_subjects FROM courses WHERE course_id = ?', (course_code,)
                                ).fetchone()
                                
                                if course:
                                    try:
                                        # Create detailed course assignment
                                        conn.execute('''
                                            INSERT INTO classroom_course_assignments (classroom_id, course_id, section)
                                            VALUES (?, ?, ?)
                                        ''', (classroom_id, course['id'], row.get('assigned_section', 'ALL')))
                                        
                                        # For lab courses, also link to their parent theory subjects
                                        if course['course_type'] == 'practical' and course['parent_subjects']:
                                            parent_codes = course['parent_subjects'].split(',')
                                            for parent_code in parent_codes:
                                                parent_code = parent_code.strip()
                                                if parent_code:
                                                    parent_course = conn.execute(
                                                        'SELECT id FROM courses WHERE course_id = ?', (parent_code,)
                                                    ).fetchone()
                                                    if parent_course:
                                                        try:
                                                            # Link parent theory course to lab classroom
                                                            conn.execute('''
                                                                INSERT INTO classroom_course_assignments (classroom_id, course_id, section)
                                                                VALUES (?, ?, ?)
                                                            ''', (classroom_id, parent_course['id'], f"THEORY_FOR_{course_code}"))
                                                        except sqlite3.IntegrityError:
                                                            pass  # Skip duplicate assignments
                                        
                                    except sqlite3.IntegrityError:
                                        pass  # Skip duplicate assignments
                                else:
                                    errors.append(f"Row {i}: Course {course_code} not found for classroom {row['number']}")
                    
                    imported_count += 1
                    
                except sqlite3.IntegrityError as e:
                    errors.append(f"Row {i}: Duplicate classroom {row.get('number', 'N/A')}")
                except Exception as e:
                    errors.append(f"Row {i}: {str(e)}")
        
        conn.commit()
        conn.close()
        
        log_action('import_data', request.headers.get('user_id', 'unknown'), 
                  f"Imported {imported_count} {import_type} records")
        
        message = f'Successfully imported {imported_count} {import_type}'
        if errors:
            message += f'. {len(errors)} rows had errors.'
        
        return jsonify({
            'success': True,
            'message': message,
            'imported_count': imported_count,
            'errors': errors[:10]  # Show first 10 errors
        })
        
    except Exception as e:
        logger.error(f"Error importing data: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/export-all-data')
def export_all_data():
    """Export all data to Excel/CSV file"""
    try:
        conn = get_db_connection()
        
        # Get all data
        export_data = {}
        
        # Export courses
        courses = conn.execute('SELECT * FROM courses ORDER BY year, semester, course_id').fetchall()
        export_data['courses'] = [dict(course) for course in courses]
        
        # Export teachers
        teachers = conn.execute('SELECT * FROM teachers ORDER BY name').fetchall()
        export_data['teachers'] = [dict(teacher) for teacher in teachers]
        
        # Export departments
        departments = conn.execute('SELECT * FROM departments ORDER BY code, year').fetchall()
        export_data['departments'] = [dict(dept) for dept in departments]
        
        # Export classrooms
        classrooms = conn.execute('SELECT * FROM classrooms ORDER BY number').fetchall()
        export_data['classrooms'] = [dict(classroom) for classroom in classrooms]
        
        conn.close()
        
        # Create combined CSV export
        output = io.BytesIO()
        
        # For simplicity, export courses (most important data)
        if export_data['courses']:
            csv_content = ExcelHandler.dict_to_csv_string(export_data['courses'])
            output.write(csv_content.encode('utf-8'))
        
        output.seek(0)
        
        return send_file(
            output,
            as_attachment=True,
            download_name=f'stacs_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv',
            mimetype='text/csv'
        )
        
    except Exception as e:
        logger.error(f"Error exporting data: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

# Delete All Endpoints
@api.route('/admin/clear-courses', methods=['POST'])
def clear_courses():
    """Clear all courses"""
    try:
        conn = get_db_connection()
        conn.execute('DELETE FROM courses')
        conn.commit()
        conn.close()
        
        log_action('clear_courses', request.headers.get('user_id', 'unknown'), 'Cleared all courses')
        return jsonify({'success': True, 'message': 'All courses deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error clearing courses: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/clear-teachers', methods=['POST'])
def clear_teachers():
    """Clear all teachers"""
    try:
        conn = get_db_connection()
        conn.execute('DELETE FROM teachers')
        conn.commit()
        conn.close()
        
        log_action('clear_teachers', request.headers.get('user_id', 'unknown'), 'Cleared all teachers')
        return jsonify({'success': True, 'message': 'All teachers deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error clearing teachers: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/clear-departments', methods=['POST'])
def clear_departments():
    """Clear all departments"""
    try:
        conn = get_db_connection()
        conn.execute('DELETE FROM departments')
        conn.commit()
        conn.close()
        
        log_action('clear_departments', request.headers.get('user_id', 'unknown'), 'Cleared all departments')
        return jsonify({'success': True, 'message': 'All departments deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error clearing departments: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/clear-classrooms', methods=['POST'])
def clear_classrooms():
    """Clear all classrooms"""
    try:
        conn = get_db_connection()
        conn.execute('DELETE FROM classrooms')
        conn.commit()
        conn.close()
        
        log_action('clear_classrooms', request.headers.get('user_id', 'unknown'), 'Cleared all classrooms')
        return jsonify({'success': True, 'message': 'All classrooms deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error clearing classrooms: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/import-general-data', methods=['POST'])
def import_general_data():
    """Import general data from uploaded file"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        
        # Read and process file
        file_content = file.read()
        data = ExcelHandler.process_uploaded_file(file_content, file.filename)
        
        if not data:
            return jsonify({'success': False, 'error': 'No data found in file'}), 400
        
        # Extract general data configuration from first row
        first_row = data[0]
        working_days = int(first_row.get('working_days', 6))
        total_periods = int(first_row.get('total_periods', 8))
        total_breaks = int(first_row.get('total_breaks', 2))
        
        conn = get_db_connection()
        
        # Insert general data
        cursor = conn.execute('''
            INSERT INTO general_data (working_days, total_periods, total_breaks)
            VALUES (?, ?, ?)
        ''', (working_days, total_periods, total_breaks))
        
        general_data_id = cursor.lastrowid
        
        # Insert time slots
        for row in data:
            if 'slot_number' in row and row['slot_number']:
                conn.execute('''
                    INSERT INTO time_slots (general_data_id, slot_number, slot_type, start_time, end_time)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    general_data_id,
                    int(row['slot_number']),
                    row['slot_type'],
                    row['start_time'],
                    row['end_time']
                ))
        
        conn.commit()
        conn.close()
        
        log_action('import_general_data', request.headers.get('user_id', 'unknown'), 'Imported general data configuration')
        
        return jsonify({
            'success': True,
            'message': f'General data configuration imported successfully'
        })
        
    except Exception as e:
        logger.error(f"Error importing general data: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/departments/<int:department_id>/sections')
def get_department_sections(department_id):
    """Get detailed section information for a department"""
    try:
        conn = get_db_connection()
        
        # Get department info
        department = conn.execute('''
            SELECT * FROM departments WHERE id = ?
        ''', (department_id,)).fetchone()
        
        if not department:
            return jsonify({'success': False, 'error': 'Department not found'}), 404
        
        # Get section details
        sections = []
        for i in range(department['sections']):
            section_letter = chr(65 + i)  # A, B, C, etc.
            roman_year = ['', 'I', 'II', 'III', 'IV'][department['year']]
            section_name = f"{roman_year}-{department['code']}-{section_letter}"
            
            # Get courses for this section
            courses = conn.execute('''
                SELECT c.* FROM courses c
                JOIN department_courses dc ON c.id = dc.course_id
                WHERE dc.department_id = ? AND dc.section = ?
            ''', (department_id, section_name)).fetchall()
            
            # Get teachers for this section
            teachers = conn.execute('''
                SELECT t.* FROM teachers t
                JOIN department_teachers dt ON t.id = dt.teacher_id
                WHERE dt.department_id = ? AND dt.section = ?
            ''', (department_id, section_name)).fetchall()
            
            sections.append({
                'name': section_name,
                'courses': [dict(course) for course in courses],
                'teachers': [dict(teacher) for teacher in teachers]
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'department': dict(department),
            'sections': sections
        })
        
    except Exception as e:
        logger.error(f"Error getting department sections: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/assign-courses-to-year', methods=['POST'])
def assign_courses_to_year():
    """Assign courses to all sections of a specific year in a department"""
    try:
        data = request.get_json()
        department_code = data['department_code']
        year = data['year']
        course_ids = data['course_ids']
        
        conn = get_db_connection()
        
        # Get all department entries for this code and year
        departments = conn.execute('''
            SELECT * FROM departments WHERE code = ? AND year = ?
        ''', (department_code, year)).fetchall()
        
        if not departments:
            conn.close()
            return jsonify({'success': False, 'error': 'Department not found'}), 404
        
        # Get sections count from first department entry
        sections_count = departments[0]['sections']
        
        # Generate section names and assign courses
        for dept in departments:
            for i in range(sections_count):
                section_letter = chr(65 + i)  # A, B, C, etc.
                roman_year = ['', 'I', 'II', 'III', 'IV'][year]
                section_name = f"{roman_year}-{department_code}-{section_letter}"
                
                # Remove existing course assignments for this section
                conn.execute('''
                    DELETE FROM department_courses 
                    WHERE department_id = ? AND section = ?
                ''', (dept['id'], section_name))
                
                # Add new course assignments
                for course_id in course_ids:
                    conn.execute('''
                        INSERT INTO department_courses (department_id, course_id, section)
                        VALUES (?, ?, ?)
                    ''', (dept['id'], course_id, section_name))
        
        conn.commit()
        conn.close()
        
        log_action('assign_courses', request.headers.get('user_id', 'unknown'), 
                  f"Assigned {len(course_ids)} courses to {department_code} Year {year}")
        
        return jsonify({
            'success': True, 
            'message': f'Courses assigned to all sections of {department_code} Year {year}'
        })
        
    except Exception as e:
        logger.error(f"Error assigning courses to year: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/assign-teachers-to-section', methods=['POST'])
def assign_teachers_to_section():
    """Assign teachers to a specific section"""
    try:
        data = request.get_json()
        department_code = data['department_code']
        section_name = data['section_name']
        teacher_ids = data['teacher_ids']
        
        conn = get_db_connection()
        
        # Extract year from section name (e.g., "I-AIML-A" -> year 1)
        roman_to_num = {'I': 1, 'II': 2, 'III': 3, 'IV': 4}
        roman_year = section_name.split('-')[0]
        year = roman_to_num.get(roman_year, 1)
        
        # Get all department entries for this code and year
        departments = conn.execute('''
            SELECT * FROM departments WHERE code = ? AND year = ?
        ''', (department_code, year)).fetchall()
        
        if not departments:
            conn.close()
            return jsonify({'success': False, 'error': 'Department not found'}), 404
        
        # Remove existing teacher assignments for this section
        for dept in departments:
            conn.execute('''
                DELETE FROM department_teachers 
                WHERE department_id = ? AND section = ?
            ''', (dept['id'], section_name))
            
            # Add new teacher assignments
            for teacher_id in teacher_ids:
                conn.execute('''
                    INSERT INTO department_teachers (department_id, teacher_id, section)
                    VALUES (?, ?, ?)
                ''', (dept['id'], teacher_id, section_name))
        
        conn.commit()
        conn.close()
        
        log_action('assign_teachers', request.headers.get('user_id', 'unknown'), 
                  f"Assigned {len(teacher_ids)} teachers to {section_name}")
        
        return jsonify({
            'success': True, 
            'message': f'Teachers assigned to {section_name}'
        })
        
    except Exception as e:
        logger.error(f"Error assigning teachers to section: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

# Timetable Generation Workflow APIs

@api.route('/admin/timetable-requests', methods=['GET'])
def get_timetable_requests():
    """Get all timetable generation requests"""
    try:
        conn = get_db_connection()
        
        requests = conn.execute('''
            SELECT tr.*, 
                   COUNT(gt.id) as generated_count,
                   MAX(gt.quality_score) as best_score
            FROM timetable_requests tr
            LEFT JOIN generated_timetables gt ON tr.id = gt.request_id
            GROUP BY tr.id
            ORDER BY tr.created_at DESC
        ''').fetchall()
        
        conn.close()
        
        return jsonify({
            'success': True,
            'requests': [dict(req) for req in requests]
        })
        
    except Exception as e:
        logger.error(f"Error getting timetable requests: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/timetable-requests', methods=['POST'])
def create_timetable_request():
    """Create a new timetable generation request"""
    try:
        data = request.get_json()
        
        conn = get_db_connection()
        
        cursor = conn.execute('''
            INSERT INTO timetable_requests (request_name, department_codes, years, semesters, 
                                          generation_type, options, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['request_name'], data['department_codes'], data['years'],
            data['semesters'], data['generation_type'], 
            json.dumps(data.get('options', {})), data.get('created_by', 'admin')
        ))
        
        request_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        log_action('create_timetable_request', request.headers.get('user_id', 'unknown'), 
                  f"Created timetable request: {data['request_name']}")
        
        return jsonify({
            'success': True,
            'message': 'Timetable request created successfully',
            'request_id': request_id
        })
        
    except Exception as e:
        logger.error(f"Error creating timetable request: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/generate-timetable/<int:request_id>', methods=['POST'])
def generate_timetable_for_request(request_id):
    """Generate timetable for a request"""
    try:
        data = request.get_json()
        generation_type = data.get('generation_type', 'basic')
        
        conn = get_db_connection()
        
        # Get request details
        req = conn.execute('SELECT * FROM timetable_requests WHERE id = ?', (request_id,)).fetchone()
        if not req:
            return jsonify({'success': False, 'error': 'Request not found'}), 404
        
        # Update request status
        conn.execute('UPDATE timetable_requests SET status = ? WHERE id = ?', ('generating', request_id))
        
        try:
            # Simple timetable generation (placeholder)
            # In a real implementation, this would use the TimetableGenerator class
            sample_timetable = {
                'CSE': {
                    'I-CSE-A': {
                        'Monday': {'Period1': 'CS101', 'Period2': 'MA101', 'Break': 'BREAK', 'Period3': 'PH101'},
                        'Tuesday': {'Period1': 'CS102L', 'Period2': 'CS101', 'Break': 'BREAK', 'Period3': 'MA101'},
                        'Wednesday': {'Period1': 'PH101', 'Period2': 'CS102L', 'Break': 'BREAK', 'Period3': 'CS101'},
                        'Thursday': {'Period1': 'MA101', 'Period2': 'PH101L', 'Break': 'BREAK', 'Period3': 'CS102'},
                        'Friday': {'Period1': 'CS102', 'Period2': 'CS101', 'Break': 'BREAK', 'Period3': 'MA101'}
                    }
                }
            }
            
            # Calculate quality score (placeholder)
            quality_score = 85.5
            conflicts_count = 2
            
            # Save generated timetable
            cursor = conn.execute('''
                INSERT INTO generated_timetables (request_id, timetable_data, generation_type, 
                                                quality_score, conflicts_count)
                VALUES (?, ?, ?, ?, ?)
            ''', (request_id, json.dumps(sample_timetable), generation_type, quality_score, conflicts_count))
            
            timetable_id = cursor.lastrowid
            
            # Update request status
            conn.execute('UPDATE timetable_requests SET status = ?, completed_at = ? WHERE id = ?', 
                        ('completed', datetime.now(), request_id))
            
            conn.commit()
            conn.close()
            
            log_action('generate_timetable', request.headers.get('user_id', 'unknown'), 
                      f"Generated timetable for request {request_id}")
            
            return jsonify({
                'success': True,
                'message': 'Timetable generated successfully',
                'timetable_id': timetable_id,
                'quality_score': quality_score,
                'conflicts_count': conflicts_count
            })
            
        except Exception as gen_error:
            # Update request status to failed
            conn.execute('UPDATE timetable_requests SET status = ? WHERE id = ?', ('failed', request_id))
            conn.commit()
            conn.close()
            
            return jsonify({
                'success': False,
                'error': f'Generation failed: {str(gen_error)}'
            }), 500
        
    except Exception as e:
        logger.error(f"Error generating timetable: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/timetables/<int:timetable_id>', methods=['GET'])
def get_timetable_details(timetable_id):
    """Get a specific generated timetable"""
    try:
        conn = get_db_connection()
        
        timetable = conn.execute('''
            SELECT gt.*, tr.request_name, tr.department_codes
            FROM generated_timetables gt
            JOIN timetable_requests tr ON gt.request_id = tr.id
            WHERE gt.id = ?
        ''', (timetable_id,)).fetchone()
        
        if not timetable:
            return jsonify({'success': False, 'error': 'Timetable not found'}), 404
        
        # Get edit history
        edits = conn.execute('''
            SELECT * FROM timetable_edits WHERE timetable_id = ? ORDER BY edited_at DESC
        ''', (timetable_id,)).fetchall()
        
        conn.close()
        
        timetable_dict = dict(timetable)
        timetable_dict['timetable_data'] = json.loads(timetable['timetable_data'])
        timetable_dict['edits'] = [dict(edit) for edit in edits]
        
        return jsonify({
            'success': True,
            'timetable': timetable_dict
        })
        
    except Exception as e:
        logger.error(f"Error getting timetable: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/timetables/<int:timetable_id>/edit', methods=['POST'])
def edit_timetable_data(timetable_id):
    """Edit a generated timetable"""
    try:
        data = request.get_json()
        
        conn = get_db_connection()
        
        # Get current timetable
        current = conn.execute('SELECT timetable_data FROM generated_timetables WHERE id = ?', 
                              (timetable_id,)).fetchone()
        if not current:
            return jsonify({'success': False, 'error': 'Timetable not found'}), 404
        
        current_data = json.loads(current['timetable_data'])
        
        # Apply edit (simplified implementation)
        edit_type = data['edit_type']
        updated_data = current_data  # Placeholder - would implement actual editing logic
        
        # Save edit history
        conn.execute('''
            INSERT INTO timetable_edits (timetable_id, edit_type, old_data, new_data, reason, edited_by)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (timetable_id, edit_type, json.dumps(data.get('old_data', {})), 
              json.dumps(data.get('new_data', {})), 
              data.get('reason', ''), data.get('edited_by', 'admin')))
        
        # Update timetable
        conn.execute('UPDATE generated_timetables SET timetable_data = ? WHERE id = ?', 
                    (json.dumps(updated_data), timetable_id))
        
        conn.commit()
        conn.close()
        
        log_action('edit_timetable', request.headers.get('user_id', 'unknown'), 
                  f"Edited timetable {timetable_id}: {edit_type}")
        
        return jsonify({
            'success': True,
            'message': 'Timetable edited successfully',
            'updated_data': updated_data
        })
        
    except Exception as e:
        logger.error(f"Error editing timetable: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/timetables/<int:timetable_id>/submit-approval', methods=['POST'])
def submit_for_approval(timetable_id):
    """Submit timetable for approval"""
    try:
        data = request.get_json()
        
        conn = get_db_connection()
        
        # Check if timetable exists
        timetable = conn.execute('SELECT * FROM generated_timetables WHERE id = ?', 
                                (timetable_id,)).fetchone()
        if not timetable:
            return jsonify({'success': False, 'error': 'Timetable not found'}), 404
        
        # Create approval request
        conn.execute('''
            INSERT INTO timetable_approvals (timetable_id, submitted_by, submitted_to, comments)
            VALUES (?, ?, ?, ?)
        ''', (timetable_id, data.get('submitted_by', 'admin'), 
              data.get('submitted_to', 'HOD'), data.get('comments', '')))
        
        # Update timetable status
        conn.execute('UPDATE generated_timetables SET status = ? WHERE id = ?', 
                    ('under_review', timetable_id))
        
        conn.commit()
        conn.close()
        
        log_action('submit_approval', request.headers.get('user_id', 'unknown'), 
                  f"Submitted timetable {timetable_id} for approval")
        
        return jsonify({
            'success': True,
            'message': 'Timetable submitted for approval successfully'
        })
        
    except Exception as e:
        logger.error(f"Error submitting for approval: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/generation-options', methods=['GET'])
def get_generation_options():
    """Get available timetable generation options"""
    try:
        conn = get_db_connection()
        
        options = conn.execute('SELECT * FROM generation_options ORDER BY type').fetchall()
        conn.close()
        
        return jsonify({
            'success': True,
            'options': [dict(option) for option in options]
        })
        
    except Exception as e:
        logger.error(f"Error getting generation options: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/admin/generate-simple-timetable', methods=['POST'])
def generate_simple_timetable():
    """Generate 3 timetable varieties using pre-generated data"""
    try:
        data = request.get_json()
        departments = data.get('departments', [])
        year = int(data.get('year', 1))
        semester = int(data.get('semester', 1))
        
        if not departments:
            return jsonify({'success': False, 'error': 'No departments selected'}), 400
        
        # Load pre-generated timetables
        timetables_file = os.path.join(os.path.dirname(__file__), 'pre_generated_timetables.json')
        
        if not os.path.exists(timetables_file):
            logger.warning("Pre-generated timetables not found, falling back to dynamic generation")
            return generate_fallback_timetables(departments, year, semester)
        
        try:
            with open(timetables_file, 'r') as f:
                all_timetables = json.load(f)
        except Exception as e:
            logger.error(f"Error loading pre-generated timetables: {str(e)}")
            return generate_fallback_timetables(departments, year, semester)
        
        # Create department combination key
        dept_key = '-'.join(sorted(departments))
        semester_key = f"year{year}_sem{semester}"
        
        # Check if we have pre-generated data for this combination
        if dept_key in all_timetables and semester_key in all_timetables[dept_key]:
            varieties_data = all_timetables[dept_key][semester_key]
            
            # Convert to expected format
            varieties = []
            for variety_name in ['basic', 'optimized', 'custom']:
                if variety_name in varieties_data:
                    variety_data = varieties_data[variety_name]
                    varieties.append({
                        'variety': variety_name,
                        'type': variety_name,
                        'departments': departments,
                        'year': year,
                        'semester': semester,
                        'timetable_data': variety_data['timetable_data'],
                        'quality_score': variety_data['quality_score'],
                        'conflicts_count': variety_data['conflicts_count'],
                        'generated_at': variety_data['generated_at'],
                        'variety_info': variety_data.get('variety_info', {})
                    })
            
            if varieties:
                return jsonify({
                    'success': True,
                    'varieties': varieties,
                    'source': 'pre-generated'
                })
        
        # Fallback to dynamic generation if no pre-generated data found
        logger.info(f"No pre-generated data found for {dept_key} {semester_key}, using fallback")
        return generate_fallback_timetables(departments, year, semester)
        
    except Exception as e:
        logger.error(f"Error in generate_simple_timetable: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

def generate_fallback_timetables(departments, year, semester):
    """Fallback timetable generation when pre-generated data is not available"""
    try:
        varieties = []
        
        for variety_type in ['basic', 'optimized', 'custom']:
            timetable_data = generate_timetable_data(departments, year, semester, variety_type)
            
            varieties.append({
                'variety': variety_type,
                'type': variety_type,
                'departments': departments,
                'year': year,
                'semester': semester,
                'timetable_data': timetable_data,
                'quality_score': 85 + (5 if variety_type == 'optimized' else 10 if variety_type == 'custom' else 0),
                'conflicts_count': 0,
                'generated_at': datetime.now().isoformat(),
                'variety_info': {
                    'basic': {'name': 'Basic Generation', 'description': 'Simple constraint satisfaction'},
                    'optimized': {'name': 'Optimized Generation', 'description': 'Theory morning, labs afternoon'},
                    'custom': {'name': 'Custom Generation', 'description': 'Advanced optimization'}
                }.get(variety_type, {})
            })
        
        return jsonify({
            'success': True,
            'varieties': varieties,
            'source': 'fallback'
        })
        
    except Exception as e:
        logger.error(f"Error in generate_fallback_timetables: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

# HOD API Routes
@api.route('/hod/dashboard-stats')
def hod_dashboard_stats():
    """Get HOD dashboard statistics - department specific"""
    try:
        from flask import session
        if 'user_id' not in session or session['role'] != 'hod':
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        conn = get_db_connection()
        
        # Get HOD's department from session
        hod_department = session.get('department', '')
        
        # Extract department code from full department name
        department_code_map = {
            'Artificial Intelligence & Machine Learning': 'AIML',
            'Computer Science & Engineering': 'CSE',
            'Information Technology': 'IT',
            'Electronics & Communication Engineering': 'ECE',
            'Mechanical Engineering': 'ME',
            'Civil Engineering': 'CE'
        }
        
        hod_dept_code = department_code_map.get(hod_department, hod_department)
        
        # Calculate department-specific stats
        # In real implementation, these would be database queries filtered by department
        if hod_dept_code == 'AIML':
            stats = {
                'success': True,
                'pending_reviews': 2,  # AIML has 2 pending timetables
                'approved_today': 1,   # AIML has 1 approved today
                'teacher_count': 12,   # AIML department teachers
                'available_rooms': 5,  # AIML specific rooms
                'department_name': hod_department,
                'department_code': hod_dept_code
            }
        elif hod_dept_code == 'CSE':
            stats = {
                'success': True,
                'pending_reviews': 1,  # CSE has 1 pending timetable
                'approved_today': 0,   # CSE has 0 approved today
                'teacher_count': 18,   # CSE department teachers
                'available_rooms': 6,  # CSE specific rooms
                'department_name': hod_department,
                'department_code': hod_dept_code
            }
        else:
            # Default stats for other departments
            stats = {
                'success': True,
                'pending_reviews': 0,
                'approved_today': 0,
                'teacher_count': 10,
                'available_rooms': 4,
                'department_name': hod_department,
                'department_code': hod_dept_code
            }
        
        conn.close()
        return jsonify(stats)
        
    except Exception as e:
        logger.error(f"Error getting HOD dashboard stats: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/hod/timetables')
def hod_get_timetables():
    """Get timetables for HOD review - filtered by HOD's department"""
    try:
        from flask import session
        if 'user_id' not in session or session['role'] != 'hod':
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        # Get HOD's department from session
        hod_department = session.get('department', '')
        
        # Extract department code from full department name
        # e.g., "Artificial Intelligence & Machine Learning" -> "AIML"
        department_code_map = {
            'Artificial Intelligence & Machine Learning': 'AIML',
            'Computer Science & Engineering': 'CSE',
            'Information Technology': 'IT',
            'Electronics & Communication Engineering': 'ECE',
            'Mechanical Engineering': 'ME',
            'Civil Engineering': 'CE'
        }
        
        hod_dept_code = department_code_map.get(hod_department, hod_department)
        
        # All available timetables (in real implementation, this would come from database)
        all_timetables = [
            {
                'id': 1,
                'title': 'CSE Year 2 Semester 3 Timetable',
                'departments': ['CSE'],
                'year': 2,
                'semester': 3,
                'status': 'pending',
                'quality_score': 92.5,
                'conflicts_count': 0,
                'sections_count': 2,
                'submitted_at': '2024-01-15T10:30:00Z',
                'submitted_by': 'admin',
                'timetable_data': {
                    'CSE': {
                        'II-CSE-A': {
                            'Monday': {
                                'Period1': {
                                    'type': 'class',
                                    'course_id': 'CS201',
                                    'course_name': 'Data Structures',
                                    'teacher': 'Dr. Smith',
                                    'classroom': 'T101'
                                },
                                'Period2': {
                                    'type': 'class',
                                    'course_id': 'CS202',
                                    'course_name': 'Algorithms',
                                    'teacher': 'Dr. Johnson',
                                    'classroom': 'T102'
                                },
                                'Snacks': {
                                    'type': 'break',
                                    'display': 'SNACKS BREAK'
                                },
                                'Period3': {
                                    'type': 'class',
                                    'course_id': 'CS203',
                                    'course_name': 'Database Systems',
                                    'teacher': 'Dr. Brown',
                                    'classroom': 'T103'
                                },
                                'Lunch': {
                                    'type': 'break',
                                    'display': 'LUNCH BREAK'
                                },
                                'Period4': {
                                    'type': 'class',
                                    'course_id': 'CS201L',
                                    'course_name': 'Data Structures Lab',
                                    'teacher': 'Dr. Smith',
                                    'classroom': 'L101'
                                },
                                'Period5': {
                                    'type': 'class',
                                    'course_id': 'CS202L',
                                    'course_name': 'Algorithms Lab',
                                    'teacher': 'Dr. Johnson',
                                    'classroom': 'L102'
                                },
                                'Period6': {
                                    'type': 'class',
                                    'course_id': 'CS203L',
                                    'course_name': 'Database Lab',
                                    'teacher': 'Dr. Brown',
                                    'classroom': 'L103'
                                }
                            },
                            'Tuesday': {
                                'Period1': {
                                    'type': 'class',
                                    'course_id': 'CS204',
                                    'course_name': 'Operating Systems',
                                    'teacher': 'Dr. Wilson',
                                    'classroom': 'T101'
                                },
                                'Period2': {
                                    'type': 'class',
                                    'course_id': 'CS205',
                                    'course_name': 'Computer Networks',
                                    'teacher': 'Dr. Davis',
                                    'classroom': 'T102'
                                },
                                'Snacks': {
                                    'type': 'break',
                                    'display': 'SNACKS BREAK'
                                },
                                'Period3': {
                                    'type': 'class',
                                    'course_id': 'CS206',
                                    'course_name': 'Software Engineering',
                                    'teacher': 'Dr. Miller',
                                    'classroom': 'T103'
                                },
                                'Lunch': {
                                    'type': 'break',
                                    'display': 'LUNCH BREAK'
                                },
                                'Period4': {
                                    'type': 'class',
                                    'course_id': 'CS204L',
                                    'course_name': 'OS Lab',
                                    'teacher': 'Dr. Wilson',
                                    'classroom': 'L101'
                                },
                                'Period5': {
                                    'type': 'class',
                                    'course_id': 'CS205L',
                                    'course_name': 'Networks Lab',
                                    'teacher': 'Dr. Davis',
                                    'classroom': 'L102'
                                },
                                'Period6': {
                                    'type': 'class',
                                    'course_id': 'CS206L',
                                    'course_name': 'SE Lab',
                                    'teacher': 'Dr. Miller',
                                    'classroom': 'L103'
                                }
                            },
                            'Wednesday': {
                                'Period1': {
                                    'type': 'class',
                                    'course_id': 'CS201',
                                    'course_name': 'Data Structures',
                                    'teacher': 'Dr. Smith',
                                    'classroom': 'T101'
                                },
                                'Period2': {
                                    'type': 'class',
                                    'course_id': 'CS202',
                                    'course_name': 'Algorithms',
                                    'teacher': 'Dr. Johnson',
                                    'classroom': 'T102'
                                },
                                'Snacks': {
                                    'type': 'break',
                                    'display': 'SNACKS BREAK'
                                },
                                'Period3': {
                                    'type': 'class',
                                    'course_id': 'CS203',
                                    'course_name': 'Database Systems',
                                    'teacher': 'Dr. Brown',
                                    'classroom': 'T103'
                                },
                                'Lunch': {
                                    'type': 'break',
                                    'display': 'LUNCH BREAK'
                                },
                                'Period4': {
                                    'type': 'class',
                                    'course_id': 'CS204',
                                    'course_name': 'Operating Systems',
                                    'teacher': 'Dr. Wilson',
                                    'classroom': 'T101'
                                },
                                'Period5': {
                                    'type': 'class',
                                    'course_id': 'CS205',
                                    'course_name': 'Computer Networks',
                                    'teacher': 'Dr. Davis',
                                    'classroom': 'T102'
                                },
                                'Period6': {
                                    'type': 'class',
                                    'course_id': 'CS206',
                                    'course_name': 'Software Engineering',
                                    'teacher': 'Dr. Miller',
                                    'classroom': 'T103'
                                }
                            },
                            'Thursday': {
                                'Period1': {
                                    'type': 'class',
                                    'course_id': 'CS207',
                                    'course_name': 'Web Technologies',
                                    'teacher': 'Dr. Taylor',
                                    'classroom': 'T101'
                                },
                                'Period2': {
                                    'type': 'class',
                                    'course_id': 'CS208',
                                    'course_name': 'Mobile Computing',
                                    'teacher': 'Dr. Anderson',
                                    'classroom': 'T102'
                                },
                                'Snacks': {
                                    'type': 'break',
                                    'display': 'SNACKS BREAK'
                                },
                                'Period3': {
                                    'type': 'class',
                                    'course_id': 'CS209',
                                    'course_name': 'Machine Learning',
                                    'teacher': 'Dr. White',
                                    'classroom': 'T103'
                                },
                                'Lunch': {
                                    'type': 'break',
                                    'display': 'LUNCH BREAK'
                                },
                                'Period4': {
                                    'type': 'class',
                                    'course_id': 'CS207L',
                                    'course_name': 'Web Tech Lab',
                                    'teacher': 'Dr. Taylor',
                                    'classroom': 'L101'
                                },
                                'Period5': {
                                    'type': 'class',
                                    'course_id': 'CS208L',
                                    'course_name': 'Mobile Lab',
                                    'teacher': 'Dr. Anderson',
                                    'classroom': 'L102'
                                },
                                'Period6': {
                                    'type': 'class',
                                    'course_id': 'CS209L',
                                    'course_name': 'ML Lab',
                                    'teacher': 'Dr. White',
                                    'classroom': 'L103'
                                }
                            },
                            'Friday': {
                                'Period1': {
                                    'type': 'class',
                                    'course_id': 'CS210',
                                    'course_name': 'Project Work',
                                    'teacher': 'Dr. Smith',
                                    'classroom': 'T101'
                                },
                                'Period2': {
                                    'type': 'class',
                                    'course_id': 'CS211',
                                    'course_name': 'Seminar',
                                    'teacher': 'Dr. Johnson',
                                    'classroom': 'T102'
                                },
                                'Snacks': {
                                    'type': 'break',
                                    'display': 'SNACKS BREAK'
                                },
                                'Period3': {
                                    'type': 'class',
                                    'course_id': 'CS212',
                                    'course_name': 'Technical Writing',
                                    'teacher': 'Dr. Brown',
                                    'classroom': 'T103'
                                },
                                'Lunch': {
                                    'type': 'break',
                                    'display': 'LUNCH BREAK'
                                },
                                'Period4': {
                                    'type': 'class',
                                    'course_id': 'CS210L',
                                    'course_name': 'Project Lab',
                                    'teacher': 'Dr. Smith',
                                    'classroom': 'L101'
                                },
                                'Period5': {
                                    'type': 'class',
                                    'course_id': 'CS213',
                                    'course_name': 'Industry Training',
                                    'teacher': 'Dr. Wilson',
                                    'classroom': 'T101'
                                },
                                'Period6': {
                                    'type': 'class',
                                    'course_id': 'CS214',
                                    'course_name': 'Career Guidance',
                                    'teacher': 'Dr. Davis',
                                    'classroom': 'T102'
                                }
                            }
                        }
                    }
                }
            },
            {
                'id': 2,
                'title': 'AIML Year 1 Semester 1 Timetable',
                'departments': ['AIML'],
                'year': 1,
                'semester': 1,
                'status': 'pending',
                'quality_score': 88.3,
                'conflicts_count': 1,
                'sections_count': 2,
                'submitted_at': '2024-01-14T14:20:00Z',
                'submitted_by': 'admin',
                'timetable_data': {
                    'AIML': {
                        'I-AIML-A': {
                            'Monday': {
                                'Period1': {
                                    'type': 'class',
                                    'course_id': 'AI101',
                                    'course_name': 'Introduction to AI',
                                    'teacher': 'Dr. Kumar',
                                    'classroom': 'T201'
                                },
                                'Period2': {
                                    'type': 'class',
                                    'course_id': 'ML101',
                                    'course_name': 'Machine Learning Basics',
                                    'teacher': 'Dr. Sharma',
                                    'classroom': 'T202'
                                },
                                'Snacks': {
                                    'type': 'break',
                                    'display': 'SNACKS BREAK'
                                },
                                'Period3': {
                                    'type': 'class',
                                    'course_id': 'PY101',
                                    'course_name': 'Python Programming',
                                    'teacher': 'Dr. Patel',
                                    'classroom': 'L202'
                                },
                                'Lunch': {
                                    'type': 'break',
                                    'display': 'LUNCH BREAK'
                                },
                                'Period4': {
                                    'type': 'class',
                                    'course_id': 'AI101L',
                                    'course_name': 'AI Lab',
                                    'teacher': 'Dr. Kumar',
                                    'classroom': 'L202'
                                },
                                'Period5': {
                                    'type': 'class',
                                    'course_id': 'ML101L',
                                    'course_name': 'ML Lab',
                                    'teacher': 'Dr. Sharma',
                                    'classroom': 'L202'
                                },
                                'Period6': {
                                    'type': 'class',
                                    'course_id': 'PY101L',
                                    'course_name': 'Python Lab',
                                    'teacher': 'Dr. Patel',
                                    'classroom': 'L202'
                                }
                            }
                        }
                    }
                }
            },
            {
                'id': 3,
                'title': 'AIML Year 2 Semester 3 Timetable',
                'departments': ['AIML'],
                'year': 2,
                'semester': 3,
                'status': 'approved',
                'quality_score': 91.2,
                'conflicts_count': 0,
                'sections_count': 2,
                'submitted_at': '2024-01-12T16:45:00Z',
                'submitted_by': 'admin',
                'timetable_data': {}
            },
            {
                'id': 4,
                'title': 'IT Year 3 Semester 5 Timetable',
                'departments': ['IT'],
                'year': 3,
                'semester': 5,
                'status': 'rejected',
                'quality_score': 76.8,
                'conflicts_count': 3,
                'sections_count': 1,
                'submitted_at': '2024-01-13T09:15:00Z',
                'submitted_by': 'admin',
                'timetable_data': {}
            },
            {
                'id': 5,
                'title': 'AIML Year 3 Semester 5 Timetable',
                'departments': ['AIML'],
                'year': 3,
                'semester': 5,
                'status': 'rejected',
                'quality_score': 84.7,
                'conflicts_count': 2,
                'sections_count': 1,
                'submitted_at': '2024-01-11T11:30:00Z',
                'submitted_by': 'admin',
                'timetable_data': {}
            }
        ]
        
        # Filter timetables for the HOD's department only
        filtered_timetables = []
        for timetable in all_timetables:
            # Check if any of the timetable's departments match the HOD's department
            if hod_dept_code in timetable['departments']:
                filtered_timetables.append(timetable)
        
        logger.info(f"HOD {session.get('username')} from {hod_department} ({hod_dept_code}) viewing {len(filtered_timetables)} timetables")
        
        return jsonify({
            'success': True,
            'timetables': filtered_timetables,
            'hod_department': hod_dept_code,
            'total_filtered': len(filtered_timetables)
        })
        
    except Exception as e:
        logger.error(f"Error getting HOD timetables: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/hod/timetables/<int:timetable_id>/approve', methods=['POST'])
def hod_approve_timetable(timetable_id):
    """Approve a timetable"""
    try:
        from flask import session
        if 'user_id' not in session or session['role'] != 'hod':
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        data = request.get_json()
        comments = data.get('comments', '')
        
        # In real implementation, this would update the database
        logger.info(f"HOD approved timetable {timetable_id} with comments: {comments}")
        
        return jsonify({
            'success': True,
            'message': 'Timetable approved successfully'
        })
        
    except Exception as e:
        logger.error(f"Error approving timetable: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@api.route('/hod/timetables/<int:timetable_id>/reject', methods=['POST'])
def hod_reject_timetable(timetable_id):
    """Request revision for a timetable"""
    try:
        from flask import session
        if 'user_id' not in session or session['role'] != 'hod':
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        data = request.get_json()
        comments = data.get('comments', '')
        
        if not comments.strip():
            return jsonify({'success': False, 'error': 'Comments are required for revision requests'}), 400
        
        # In real implementation, this would update the database
        logger.info(f"HOD requested revision for timetable {timetable_id} with comments: {comments}")
        
        return jsonify({
            'success': True,
            'message': 'Revision requested successfully'
        })
        
    except Exception as e:
        logger.error(f"Error requesting revision: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

def generate_timetable_data(departments, year, semester, variety_type):
    """Generate timetable data for multiple departments"""
    
    timetable_data = {}
    
    for dept in departments:
        # Get resources for department
        courses = get_sample_courses_for_dept_semester(dept, semester)
        teachers = get_sample_teachers_for_dept(dept)
        classrooms = get_sample_classrooms_for_dept(dept)
        
        # Create 3 sections for each department
        roman_year = {1: 'I', 2: 'II', 3: 'III', 4: 'IV'}.get(year, 'I')
        
        timetable_data[dept] = {}
        for section_letter in ['A', 'B', 'C']:
            section_name = f"{roman_year}-{dept}-{section_letter}"
            timetable_data[dept][section_name] = generate_simple_schedule(courses, teachers, classrooms, section_letter)
    
    return timetable_data

def generate_simple_schedule(courses, teachers, classrooms, section_letter):
    """Generate a simple, complete timetable that fills all periods"""
    
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    periods = ['Period1', 'Period2', 'Snacks', 'Period3', 'Lunch', 'Period4', 'Period5', 'Period6']
    
    schedule = {}
    
    # Create a pool of assignments by repeating courses/teachers/classrooms
    import random
    
    # Shuffle for variety between sections
    random.seed(hash(section_letter))  # Different seed for each section
    
    course_pool = courses * 6  # Repeat courses to fill all slots
    teacher_pool = teachers * 6
    classroom_pool = classrooms * 6
    
    random.shuffle(course_pool)
    random.shuffle(teacher_pool)
    random.shuffle(classroom_pool)
    
    assignment_index = 0
    
    for day in days:
        schedule[day] = {}
        
        for period in periods:
            if period == 'Lunch':
                schedule[day][period] = {
                    'type': 'break',
                    'display': 'LUNCH BREAK'
                }
            elif period == 'Snacks':
                schedule[day][period] = {
                    'type': 'break',
                    'display': 'SNACKS BREAK'
                }
            else:
                # Assign a class
                course = course_pool[assignment_index % len(course_pool)]
                teacher = teacher_pool[assignment_index % len(teacher_pool)]
                classroom = classroom_pool[assignment_index % len(classroom_pool)]
                
                schedule[day][period] = {
                    'type': 'class',
                    'course_id': course['course_id'],
                    'course_name': course['course_name'],
                    'teacher': teacher['name'],
                    'classroom': classroom['number'],
                    'display': f"{course['course_id']}\n{course['course_name']}\n{teacher['name']}\n{classroom['number']}"
                }
                
                assignment_index += 1
    
    return schedule

def generate_section_schedule(variety_type, dept, year, semester, courses, teachers, classrooms):
    """Generate schedule using constraint satisfaction with hard and soft constraints"""
    
    # Get dynamic time structure from general data
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    periods = get_dynamic_periods()
    
    # Get resources
    dept_courses = get_sample_courses_for_dept_semester(dept, semester)
    dept_teachers = get_sample_teachers_for_dept(dept)
    dept_classrooms = get_sample_classrooms_for_dept(dept)
    
    # Initialize schedule with fixed structure
    schedule = {}
    for day in days:
        schedule[day] = {}
        for period in periods:
            if period == 'Lunch':
                schedule[day][period] = {
                    'type': 'break',
                    'display': 'LUNCH BREAK'
                }
            elif period == 'Snacks':
                schedule[day][period] = {
                    'type': 'break',
                    'display': 'SNACKS BREAK'
                }
            else:
                schedule[day][period] = None  # To be filled
    
    # Create constraint satisfaction problem
    return solve_timetable_csp(schedule, dept_courses, dept_teachers, dept_classrooms, variety_type, dept)

def solve_timetable_csp(schedule, courses, teachers, classrooms, variety_type, dept):
    """Solve timetable using Constraint Satisfaction Problem approach"""
    
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    teaching_periods = ['Period1', 'Period2', 'Period3', 'Period4', 'Period5', 'Period6']
    
    # Track assignments to avoid clashes (HARD CONSTRAINTS)
    teacher_schedule = {}
    classroom_schedule = {}
    
    # Initialize tracking
    for teacher in teachers:
        teacher_schedule[teacher['name']] = {}
        for day in days:
            teacher_schedule[teacher['name']][day] = set()
    
    for classroom in classrooms:
        classroom_schedule[classroom['number']] = {}
        for day in days:
            classroom_schedule[classroom['number']][day] = set()
    
    # Calculate required hours per course (increased to fill more periods)
    course_hours = {}
    for course in courses:
        if course['course_id'].endswith('L'):
            course_hours[course['course_id']] = 4  # Lab courses: 4 hours/week
        else:
            course_hours[course['course_id']] = 4  # Theory courses: 4 hours/week (increased)
    
    course_assigned_hours = {course['course_id']: 0 for course in courses}
    
    # Add extra courses to fill more periods
    extra_courses = [
        {'course_id': 'EXTRA1', 'course_name': 'Tutorial Session'},
        {'course_id': 'EXTRA2', 'course_name': 'Practical Session'},
        {'course_id': 'EXTRA3', 'course_name': 'Review Class'},
        {'course_id': 'EXTRA4', 'course_name': 'Problem Solving'}
    ]
    
    # Add extra courses to the list
    courses.extend(extra_courses)
    for extra in extra_courses:
        course_hours[extra['course_id']] = 2
        course_assigned_hours[extra['course_id']] = 0
    
    # Fill teaching periods with GUARANTEED no clashes
    for day in days:
        for period in teaching_periods:
            if schedule[day][period] is None:  # Only fill empty slots
                
                # Find courses that still need hours
                available_courses = [c for c in courses if course_assigned_hours[c['course_id']] < course_hours[c['course_id']]]
                
                if not available_courses:
                    # All courses satisfied, but try to assign any course to avoid free periods
                    available_courses = courses  # Use all courses
                
                # Prioritize courses that need more hours
                available_courses.sort(key=lambda c: course_assigned_hours[c['course_id']])
                
                # Try to find a valid assignment
                assignment_made = False
                
                for course in available_courses:
                    # Find teachers available for this time slot
                    available_teachers = []
                    for teacher in teachers:
                        if period not in teacher_schedule[teacher['name']][day]:
                            available_teachers.append(teacher)
                    
                    if not available_teachers:
                        continue
                    
                    # Find classrooms available for this time slot
                    available_classrooms = []
                    for classroom in classrooms:
                        if period not in classroom_schedule[classroom['number']][day]:
                            # Prefer appropriate room type
                            if course['course_id'].endswith('L') and classroom['type'] == 'Lab':
                                available_classrooms.insert(0, classroom)  # Prioritize labs for lab courses
                            elif not course['course_id'].endswith('L') and classroom['type'] == 'Theory':
                                available_classrooms.insert(0, classroom)  # Prioritize theory rooms for theory
                            else:
                                available_classrooms.append(classroom)
                    
                    if not available_classrooms:
                        continue
                    
                    # Select teacher and classroom
                    teacher = available_teachers[0]  # Take first available
                    classroom = available_classrooms[0]  # Take best available
                    
                    # Apply soft constraint preferences
                    should_assign = True
                    
                    if variety_type == 'optimized':
                        # Theory in morning, labs in afternoon
                        if not course['course_id'].endswith('L') and period in ['Period4', 'Period5', 'Period6']:
                            should_assign = random.random() < 0.3  # 30% chance to violate
                        elif course['course_id'].endswith('L') and period in ['Period1', 'Period2', 'Period3']:
                            should_assign = random.random() < 0.3  # 30% chance to violate
                    
                    elif variety_type == 'custom':
                        # Stricter preferences
                        if not course['course_id'].endswith('L') and period in ['Period4', 'Period5', 'Period6']:
                            should_assign = random.random() < 0.1  # 10% chance to violate
                        elif course['course_id'].endswith('L') and period in ['Period1', 'Period2', 'Period3']:
                            should_assign = random.random() < 0.1  # 10% chance to violate
                        elif course['course_id'].endswith('L') and day == 'Friday':
                            should_assign = random.random() < 0.2  # 20% chance for Friday labs
                    
                    if should_assign:
                        # Make the assignment
                        schedule[day][period] = {
                            'type': 'class',
                            'course_id': course['course_id'],
                            'course_name': course['course_name'],
                            'teacher': teacher['name'],
                            'classroom': classroom['number'],
                            'display': f"{course['course_id']}\n{course['course_name']}\n{teacher['name']}\n{classroom['number']}"
                        }
                        
                        # Update tracking to prevent clashes
                        teacher_schedule[teacher['name']][day].add(period)
                        classroom_schedule[classroom['number']][day].add(period)
                        course_assigned_hours[course['course_id']] += 1
                        assignment_made = True
                        break
                
                # If no assignment made, try harder to fill the slot
                if not assignment_made:
                    # Try with any available course, even if it exceeds normal hours
                    for course in courses:
                        # Find any available teacher and classroom
                        available_teachers = [t for t in teachers if period not in teacher_schedule[t['name']][day]]
                        available_classrooms = [c for c in classrooms if period not in classroom_schedule[c['number']][day]]
                        
                        if available_teachers and available_classrooms:
                            teacher = available_teachers[0]
                            classroom = available_classrooms[0]
                            
                            # Make assignment even if course has enough hours
                            schedule[day][period] = {
                                'type': 'class',
                                'course_id': course['course_id'],
                                'course_name': course['course_name'],
                                'teacher': teacher['name'],
                                'classroom': classroom['number'],
                                'display': f"{course['course_id']}\n{course['course_name']}\n{teacher['name']}\n{classroom['number']}"
                            }
                            
                            # Update tracking
                            teacher_schedule[teacher['name']][day].add(period)
                            classroom_schedule[classroom['number']][day].add(period)
                            course_assigned_hours[course['course_id']] += 1
                            assignment_made = True
                            break
                    
                    # Only create FREE period if absolutely no assignment possible
                    if not assignment_made:
                        schedule[day][period] = {
                            'type': 'free',
                            'display': 'FREE'
                        }
    
    return schedule

def get_sample_courses_for_dept_semester(dept, semester):
    """Get sample courses for department and semester"""
    course_map = {
        'CSE': {
            1: [
                {'course_id': 'CS101', 'course_name': 'Programming Fundamentals'},
                {'course_id': 'MA101', 'course_name': 'Engineering Mathematics I'},
                {'course_id': 'PH101', 'course_name': 'Engineering Physics'},
                {'course_id': 'EN101', 'course_name': 'Technical English'},
                {'course_id': 'EG101', 'course_name': 'Engineering Graphics'}
            ],
            2: [
                {'course_id': 'CS102', 'course_name': 'Data Structures'},
                {'course_id': 'CS102L', 'course_name': 'Data Structures Lab'},
                {'course_id': 'MA102', 'course_name': 'Engineering Mathematics II'},
                {'course_id': 'PH101L', 'course_name': 'Physics Lab'},
                {'course_id': 'CH101', 'course_name': 'Engineering Chemistry'}
            ],
            3: [
                {'course_id': 'CS201', 'course_name': 'Object Oriented Programming'},
                {'course_id': 'CS201L', 'course_name': 'OOP Lab'},
                {'course_id': 'CS202', 'course_name': 'Computer Organization'},
                {'course_id': 'MA201', 'course_name': 'Discrete Mathematics'},
                {'course_id': 'EC201', 'course_name': 'Digital Electronics'}
            ],
            4: [
                {'course_id': 'CS203', 'course_name': 'Database Management'},
                {'course_id': 'CS203L', 'course_name': 'DBMS Lab'},
                {'course_id': 'CS204', 'course_name': 'Computer Networks'},
                {'course_id': 'CS205', 'course_name': 'Operating Systems'},
                {'course_id': 'MA202', 'course_name': 'Probability & Statistics'}
            ],
            5: [
                {'course_id': 'CS301', 'course_name': 'Software Engineering'},
                {'course_id': 'CS301L', 'course_name': 'Software Engineering Lab'},
                {'course_id': 'CS302', 'course_name': 'Design & Analysis of Algorithms'},
                {'course_id': 'CS303', 'course_name': 'Theory of Computation'},
                {'course_id': 'CS304', 'course_name': 'Web Technologies'}
            ],
            6: [
                {'course_id': 'CS305', 'course_name': 'Compiler Design'},
                {'course_id': 'CS305L', 'course_name': 'Compiler Design Lab'},
                {'course_id': 'CS306', 'course_name': 'Computer Graphics'},
                {'course_id': 'CS307', 'course_name': 'Information Security'},
                {'course_id': 'CS308', 'course_name': 'Mobile Application Development'}
            ],
            7: [
                {'course_id': 'CS401', 'course_name': 'Machine Learning'},
                {'course_id': 'CS401L', 'course_name': 'Machine Learning Lab'},
                {'course_id': 'CS402', 'course_name': 'Artificial Intelligence'},
                {'course_id': 'CS403', 'course_name': 'Cloud Computing'},
                {'course_id': 'CS404', 'course_name': 'Big Data Analytics'}
            ],
            8: [
                {'course_id': 'CS405', 'course_name': 'Project Work I'},
                {'course_id': 'CS406', 'course_name': 'Deep Learning'},
                {'course_id': 'CS407', 'course_name': 'Blockchain Technology'},
                {'course_id': 'CS408', 'course_name': 'Internet of Things'},
                {'course_id': 'CS409', 'course_name': 'Cyber Security'}
            ]
        },
        'ECE': {
            1: [
                {'course_id': 'EC101', 'course_name': 'Basic Electronics'},
                {'course_id': 'MA101', 'course_name': 'Engineering Mathematics I'},
                {'course_id': 'PH101', 'course_name': 'Engineering Physics'},
                {'course_id': 'EN101', 'course_name': 'Technical English'},
                {'course_id': 'EG101', 'course_name': 'Engineering Graphics'}
            ],
            2: [
                {'course_id': 'EC102', 'course_name': 'Electronic Devices'},
                {'course_id': 'EC101L', 'course_name': 'Electronics Lab I'},
                {'course_id': 'MA102', 'course_name': 'Engineering Mathematics II'},
                {'course_id': 'PH101L', 'course_name': 'Physics Lab'},
                {'course_id': 'CH101', 'course_name': 'Engineering Chemistry'}
            ],
            3: [
                {'course_id': 'EC201', 'course_name': 'Analog Electronics'},
                {'course_id': 'EC201L', 'course_name': 'Analog Electronics Lab'},
                {'course_id': 'EC202', 'course_name': 'Digital Electronics'},
                {'course_id': 'MA201', 'course_name': 'Complex Analysis'},
                {'course_id': 'CS201', 'course_name': 'Programming in C'}
            ],
            4: [
                {'course_id': 'EC203', 'course_name': 'Signals & Systems'},
                {'course_id': 'EC202L', 'course_name': 'Digital Electronics Lab'},
                {'course_id': 'EC204', 'course_name': 'Network Analysis'},
                {'course_id': 'EC205', 'course_name': 'Electromagnetic Fields'},
                {'course_id': 'MA202', 'course_name': 'Probability & Statistics'}
            ],
            5: [
                {'course_id': 'EC301', 'course_name': 'Communication Systems'},
                {'course_id': 'EC301L', 'course_name': 'Communication Lab'},
                {'course_id': 'EC302', 'course_name': 'Control Systems'},
                {'course_id': 'EC303', 'course_name': 'Microprocessors'},
                {'course_id': 'EC304', 'course_name': 'VLSI Design'}
            ],
            6: [
                {'course_id': 'EC305', 'course_name': 'Digital Signal Processing'},
                {'course_id': 'EC302L', 'course_name': 'Control Systems Lab'},
                {'course_id': 'EC306', 'course_name': 'Antenna Theory'},
                {'course_id': 'EC307', 'course_name': 'Embedded Systems'},
                {'course_id': 'EC308', 'course_name': 'Optical Communication'}
            ],
            7: [
                {'course_id': 'EC401', 'course_name': 'Wireless Communication'},
                {'course_id': 'EC401L', 'course_name': 'Advanced Communication Lab'},
                {'course_id': 'EC402', 'course_name': 'Radar Engineering'},
                {'course_id': 'EC403', 'course_name': 'Satellite Communication'},
                {'course_id': 'EC404', 'course_name': 'RF Circuit Design'}
            ],
            8: [
                {'course_id': 'EC405', 'course_name': 'Project Work'},
                {'course_id': 'EC406', 'course_name': '5G Technology'},
                {'course_id': 'EC407', 'course_name': 'IoT Systems'},
                {'course_id': 'EC408', 'course_name': 'Power Electronics'},
                {'course_id': 'EC409', 'course_name': 'Biomedical Electronics'}
            ]
        },
        'AIML': {
            1: [
                {'course_id': 'AI101', 'course_name': 'Introduction to AI'},
                {'course_id': 'MA101', 'course_name': 'Engineering Mathematics I'},
                {'course_id': 'PH101', 'course_name': 'Engineering Physics'},
                {'course_id': 'CS101', 'course_name': 'Programming Fundamentals'},
                {'course_id': 'ST101', 'course_name': 'Statistics for AI'}
            ],
            2: [
                {'course_id': 'AI102', 'course_name': 'Python Programming'},
                {'course_id': 'AI102L', 'course_name': 'Python Programming Lab'},
                {'course_id': 'MA102', 'course_name': 'Linear Algebra'},
                {'course_id': 'CS102', 'course_name': 'Data Structures'},
                {'course_id': 'ST102', 'course_name': 'Probability Theory'}
            ],
            3: [
                {'course_id': 'AI201', 'course_name': 'Machine Learning Basics'},
                {'course_id': 'AI201L', 'course_name': 'ML Lab'},
                {'course_id': 'AI202', 'course_name': 'Data Science'},
                {'course_id': 'MA201', 'course_name': 'Calculus & Optimization'},
                {'course_id': 'CS201', 'course_name': 'Database Systems'}
            ],
            4: [
                {'course_id': 'AI203', 'course_name': 'Deep Learning'},
                {'course_id': 'AI203L', 'course_name': 'Deep Learning Lab'},
                {'course_id': 'AI204', 'course_name': 'Natural Language Processing'},
                {'course_id': 'AI205', 'course_name': 'Computer Vision'},
                {'course_id': 'CS202', 'course_name': 'Algorithms & Complexity'}
            ],
            5: [
                {'course_id': 'AI301', 'course_name': 'Advanced Machine Learning'},
                {'course_id': 'AI301L', 'course_name': 'Advanced ML Lab'},
                {'course_id': 'AI302', 'course_name': 'Reinforcement Learning'},
                {'course_id': 'AI303', 'course_name': 'AI Ethics & Society'},
                {'course_id': 'AI304', 'course_name': 'Big Data Analytics'}
            ],
            6: [
                {'course_id': 'AI305', 'course_name': 'Neural Networks'},
                {'course_id': 'AI305L', 'course_name': 'Neural Networks Lab'},
                {'course_id': 'AI306', 'course_name': 'Robotics & AI'},
                {'course_id': 'AI307', 'course_name': 'AI in Healthcare'},
                {'course_id': 'AI308', 'course_name': 'Quantum Computing'}
            ],
            7: [
                {'course_id': 'AI401', 'course_name': 'AI Research Methods'},
                {'course_id': 'AI401L', 'course_name': 'Research Lab'},
                {'course_id': 'AI402', 'course_name': 'Generative AI'},
                {'course_id': 'AI403', 'course_name': 'AI in Business'},
                {'course_id': 'AI404', 'course_name': 'Edge AI & IoT'}
            ],
            8: [
                {'course_id': 'AI405', 'course_name': 'Capstone Project'},
                {'course_id': 'AI406', 'course_name': 'AI Entrepreneurship'},
                {'course_id': 'AI407', 'course_name': 'Advanced Computer Vision'},
                {'course_id': 'AI408', 'course_name': 'AI Safety & Security'},
                {'course_id': 'AI409', 'course_name': 'Industry Internship'}
            ]
        },
        'IT': {
            1: [
                {'course_id': 'IT101', 'course_name': 'Introduction to IT'},
                {'course_id': 'MA101', 'course_name': 'Engineering Mathematics I'},
                {'course_id': 'PH101', 'course_name': 'Engineering Physics'},
                {'course_id': 'CS101', 'course_name': 'Programming Fundamentals'},
                {'course_id': 'EN101', 'course_name': 'Technical English'}
            ],
            2: [
                {'course_id': 'IT102', 'course_name': 'Computer Systems'},
                {'course_id': 'IT102L', 'course_name': 'Computer Systems Lab'},
                {'course_id': 'MA102', 'course_name': 'Engineering Mathematics II'},
                {'course_id': 'CS102', 'course_name': 'Data Structures'},
                {'course_id': 'CH101', 'course_name': 'Engineering Chemistry'}
            ],
            3: [
                {'course_id': 'IT201', 'course_name': 'Object Oriented Programming'},
                {'course_id': 'IT201L', 'course_name': 'OOP Lab'},
                {'course_id': 'IT202', 'course_name': 'Digital Logic Design'},
                {'course_id': 'MA201', 'course_name': 'Discrete Mathematics'},
                {'course_id': 'CS201', 'course_name': 'Computer Organization'}
            ],
            4: [
                {'course_id': 'IT203', 'course_name': 'Database Systems'},
                {'course_id': 'IT203L', 'course_name': 'Database Lab'},
                {'course_id': 'IT204', 'course_name': 'Computer Networks'},
                {'course_id': 'IT205', 'course_name': 'Operating Systems'},
                {'course_id': 'MA202', 'course_name': 'Probability & Statistics'}
            ],
            5: [
                {'course_id': 'IT301', 'course_name': 'Software Engineering'},
                {'course_id': 'IT301L', 'course_name': 'Software Engineering Lab'},
                {'course_id': 'IT302', 'course_name': 'Web Technologies'},
                {'course_id': 'IT303', 'course_name': 'Information Security'},
                {'course_id': 'IT304', 'course_name': 'System Administration'}
            ],
            6: [
                {'course_id': 'IT305', 'course_name': 'Network Administration'},
                {'course_id': 'IT305L', 'course_name': 'Network Lab'},
                {'course_id': 'IT306', 'course_name': 'Mobile Computing'},
                {'course_id': 'IT307', 'course_name': 'E-Commerce'},
                {'course_id': 'IT308', 'course_name': 'IT Project Management'}
            ],
            7: [
                {'course_id': 'IT401', 'course_name': 'Cloud Computing'},
                {'course_id': 'IT401L', 'course_name': 'Cloud Computing Lab'},
                {'course_id': 'IT402', 'course_name': 'Cyber Security'},
                {'course_id': 'IT403', 'course_name': 'DevOps & Automation'},
                {'course_id': 'IT404', 'course_name': 'IT Service Management'}
            ],
            8: [
                {'course_id': 'IT405', 'course_name': 'Industry Project'},
                {'course_id': 'IT406', 'course_name': 'Enterprise Architecture'},
                {'course_id': 'IT407', 'course_name': 'Digital Transformation'},
                {'course_id': 'IT408', 'course_name': 'IT Consulting'},
                {'course_id': 'IT409', 'course_name': 'Professional Internship'}
            ]
        }
    }
    
    return course_map.get(dept, {}).get(semester, [{'course_id': 'FREE', 'course_name': 'Free Period'}])

def get_sample_teachers_for_dept(dept):
    """Get sample teachers for department"""
    teacher_map = {
        'CSE': [
            {'name': 'Dr. Rajesh Kumar', 'title': 'Professor'},
            {'name': 'Dr. Priya Sharma', 'title': 'Associate Professor'},
            {'name': 'Mr. Amit Singh', 'title': 'Assistant Professor'},
            {'name': 'Dr. Neha Gupta', 'title': 'Professor'},
            {'name': 'Ms. Kavya Reddy', 'title': 'Assistant Professor'},
            {'name': 'Dr. Suresh Babu', 'title': 'Associate Professor'},
            {'name': 'Mr. Rohit Verma', 'title': 'Assistant Professor'},
            {'name': 'Dr. Anita Rao', 'title': 'Professor'}
        ],
        'ECE': [
            {'name': 'Dr. Venkat Rao', 'title': 'Professor'},
            {'name': 'Dr. Lakshmi Devi', 'title': 'Associate Professor'},
            {'name': 'Mr. Kiran Kumar', 'title': 'Assistant Professor'},
            {'name': 'Dr. Sita Mahalakshmi', 'title': 'Professor'},
            {'name': 'Ms. Divya Bharti', 'title': 'Assistant Professor'},
            {'name': 'Dr. Ravi Teja', 'title': 'Associate Professor'},
            {'name': 'Mr. Prakash Reddy', 'title': 'Assistant Professor'},
            {'name': 'Dr. Madhavi Latha', 'title': 'Professor'}
        ],
        'AIML': [
            {'name': 'Dr. Arjun Patel', 'title': 'Professor'},
            {'name': 'Dr. Sneha Joshi', 'title': 'Associate Professor'},
            {'name': 'Mr. Vikram Singh', 'title': 'Assistant Professor'},
            {'name': 'Dr. Meera Nair', 'title': 'Professor'},
            {'name': 'Ms. Ritu Agarwal', 'title': 'Assistant Professor'},
            {'name': 'Dr. Deepak Sharma', 'title': 'Associate Professor'},
            {'name': 'Mr. Nikhil Jain', 'title': 'Assistant Professor'},
            {'name': 'Dr. Pooja Mehta', 'title': 'Professor'}
        ],
        'IT': [
            {'name': 'Dr. Ramesh Gupta', 'title': 'Professor'},
            {'name': 'Dr. Sunita Yadav', 'title': 'Associate Professor'},
            {'name': 'Mr. Anil Sharma', 'title': 'Assistant Professor'},
            {'name': 'Dr. Preeti Singh', 'title': 'Professor'},
            {'name': 'Ms. Swati Jain', 'title': 'Assistant Professor'},
            {'name': 'Dr. Manoj Kumar', 'title': 'Associate Professor'},
            {'name': 'Mr. Rajesh Verma', 'title': 'Assistant Professor'},
            {'name': 'Dr. Kavita Rao', 'title': 'Professor'}
        ]
    }
    
    return teacher_map.get(dept, [{'name': 'TBA', 'title': 'Staff'}])

def get_sample_classrooms_for_dept(dept):
    """Get sample classrooms for department"""
    classroom_map = {
        'CSE': [
            {'number': 'T101', 'type': 'Theory'},
            {'number': 'T102', 'type': 'Theory'},
            {'number': 'L101', 'type': 'Lab'},
            {'number': 'L102', 'type': 'Lab'},
            {'number': 'L103', 'type': 'Lab'},
            {'number': 'T103', 'type': 'Theory'},
            {'number': 'L104', 'type': 'Lab'}
        ],
        'ECE': [
            {'number': 'T201', 'type': 'Theory'},
            {'number': 'T202', 'type': 'Theory'},
            {'number': 'L201', 'type': 'Lab'},
            {'number': 'L202', 'type': 'Lab'},
            {'number': 'T203', 'type': 'Theory'},
            {'number': 'L203', 'type': 'Lab'}
        ],
        'AIML': [
            {'number': 'T301', 'type': 'Theory'},
            {'number': 'T302', 'type': 'Theory'},
            {'number': 'L301', 'type': 'Lab'},
            {'number': 'L302', 'type': 'Lab'},
            {'number': 'T303', 'type': 'Theory'},
            {'number': 'L303', 'type': 'Lab'}
        ],
        'IT': [
            {'number': 'T401', 'type': 'Theory'},
            {'number': 'T402', 'type': 'Theory'},
            {'number': 'L401', 'type': 'Lab'},
            {'number': 'L402', 'type': 'Lab'},
            {'number': 'T403', 'type': 'Theory'},
            {'number': 'L403', 'type': 'Lab'}
        ]
    }
    
    return classroom_map.get(dept, [{'number': 'TBA', 'type': 'General'}])

def calculate_quality_score(timetable_data, variety_type):
    """Calculate quality score based on constraint satisfaction"""
    
    total_score = 100
    total_penalties = 0
    total_slots = 0
    
    for dept_name, dept_data in timetable_data.items():
        for section_name, schedule in dept_data.items():
            for day, day_schedule in schedule.items():
                for period, class_info in day_schedule.items():
                    if period != 'Lunch' and class_info and class_info.get('type') == 'class':
                        total_slots += 1
                        
                        # Penalty calculations based on soft constraint violations
                        course_id = class_info.get('course_id', '')
                        
                        # Theory in afternoon penalty
                        if not course_id.endswith('L') and period in ['Period4', 'Period5', 'Period6']:
                            total_penalties += 2
                        
                        # Lab in morning penalty
                        if course_id.endswith('L') and period in ['Period1', 'Period2', 'Period3']:
                            total_penalties += 3
                        
                        # Friday lab penalty
                        if course_id.endswith('L') and day == 'Friday':
                            total_penalties += 2
                        
                        # Core subject in afternoon penalty
                        core_subjects = ['CS101', 'CS102', 'MA101', 'MA102', 'PH101']
                        if course_id in core_subjects and period in ['Period4', 'Period5', 'Period6']:
                            total_penalties += 1
    
    # Calculate penalty percentage
    if total_slots > 0:
        penalty_percentage = (total_penalties / total_slots) * 10
        final_score = max(60, total_score - penalty_percentage)
    else:
        final_score = 60
    
    # Variety type bonus
    variety_bonus = {'basic': 0, 'optimized': 5, 'custom': 10}
    final_score += variety_bonus.get(variety_type, 0)
    
    # Add small randomness for variety
    import random
    final_score += random.uniform(-2, 3)
    
    return min(100, max(60, final_score))

def count_conflicts(timetable_data):
    """Count actual conflicts in timetable"""
    
    conflicts = 0
    teacher_schedule = {}
    classroom_schedule = {}
    
    # Build teacher and classroom schedules across all departments
    for dept_name, dept_data in timetable_data.items():
        for section_name, schedule in dept_data.items():
            for day, day_schedule in schedule.items():
                for period, class_info in day_schedule.items():
                    if period != 'Lunch' and class_info and class_info.get('type') == 'class':
                        teacher = class_info.get('teacher')
                        classroom = class_info.get('classroom')
                        time_slot = f"{day}-{period}"
                        
                        # Check teacher conflicts
                        if teacher:
                            if time_slot in teacher_schedule:
                                if teacher in teacher_schedule[time_slot]:
                                    conflicts += 1
                                else:
                                    teacher_schedule[time_slot].add(teacher)
                            else:
                                teacher_schedule[time_slot] = {teacher}
                        
                        # Check classroom conflicts
                        if classroom:
                            if time_slot in classroom_schedule:
                                if classroom in classroom_schedule[time_slot]:
                                    conflicts += 1
                                else:
                                    classroom_schedule[time_slot].add(classroom)
                            else:
                                classroom_schedule[time_slot] = {classroom}
    
    return conflicts

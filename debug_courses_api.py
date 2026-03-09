#!/usr/bin/env python3
"""
Debug script to test the courses API function directly
"""

import sys
import traceback
from database import get_db_connection
from flask import Flask, request, jsonify
import logging

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def debug_get_courses():
    """Debug version of get_courses function"""
    try:
        print("=== Starting get_courses debug ===")
        
        conn = get_db_connection()
        print("✅ Database connection successful")
        
        # Test basic query first
        print("Testing basic query...")
        courses = conn.execute('SELECT * FROM courses LIMIT 3').fetchall()
        print(f"✅ Basic query successful, got {len(courses)} courses")
        
        if courses:
            print("Sample course columns:", list(courses[0].keys()))
            print("Sample course data:", dict(courses[0]))
        
        # Test the full query with filters
        print("\nTesting full query...")
        query = 'SELECT * FROM courses WHERE 1=1 ORDER BY year, semester, course_id'
        courses = conn.execute(query).fetchall()
        print(f"✅ Full query successful, got {len(courses)} courses")
        
        # Test the enhancement loop
        print("\nTesting course enhancement...")
        enhanced_courses = []
        for i, course in enumerate(courses[:3]):  # Test first 3 only
            print(f"Processing course {i+1}: {course['course_id']}")
            course_dict = dict(course)
            
            # Check if parent_subjects column exists
            has_parent_subjects = 'parent_subjects' in course_dict
            print(f"  Has parent_subjects column: {has_parent_subjects}")
            
            # Add parent subject details for lab courses (safely check if column exists)
            try:
                if course['course_type'] == 'practical' and course.get('parent_subjects'):
                    print(f"  Processing practical course with parent subjects")
                    parent_codes = course['parent_subjects'].split(',')
                    parent_details = []
                    
                    for parent_code in parent_codes:
                        parent_code = parent_code.strip()
                        if parent_code:
                            parent = conn.execute(
                                'SELECT course_id, full_name FROM courses WHERE course_id = ?', (parent_code,)
                            ).fetchone()
                            if parent:
                                parent_details.append({
                                    'course_id': parent['course_id'],
                                    'full_name': parent['full_name']
                                })
                    
                    course_dict['parent_subject_details'] = parent_details
                    course_dict['is_lab_course'] = True
                else:
                    course_dict['parent_subject_details'] = []
                    course_dict['is_lab_course'] = course['course_type'] == 'practical'
                    print(f"  Set is_lab_course to: {course_dict['is_lab_course']}")
            except Exception as e:
                print(f"  Error in parent subjects processing: {e}")
                # parent_subjects column doesn't exist, skip this feature
                course_dict['parent_subject_details'] = []
                course_dict['is_lab_course'] = course['course_type'] == 'practical'
            
            enhanced_courses.append(course_dict)
            print(f"  ✅ Course {course['course_id']} processed successfully")
        
        conn.close()
        print(f"✅ Enhanced {len(enhanced_courses)} courses successfully")
        
        return {
            'success': True,
            'courses': enhanced_courses
        }
        
    except Exception as e:
        print(f"❌ Error in get_courses: {e}")
        traceback.print_exc()
        return {
            'success': False,
            'error': str(e)
        }

if __name__ == "__main__":
    result = debug_get_courses()
    print("\n=== FINAL RESULT ===")
    print(f"Success: {result['success']}")
    if result['success']:
        print(f"Courses count: {len(result['courses'])}")
    else:
        print(f"Error: {result['error']}")

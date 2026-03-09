#!/usr/bin/env python3
"""
Test script to verify courses are loaded in database
"""

from database import get_db_connection

def test_courses():
    try:
        conn = get_db_connection()
        
        # Check if courses table exists
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='courses'").fetchall()
        print(f"Courses table exists: {len(tables) > 0}")
        
        # Count courses
        count = conn.execute('SELECT COUNT(*) as count FROM courses').fetchone()
        print(f"Total courses: {count[0]}")
        
        # Show first 5 courses
        courses = conn.execute('SELECT course_id, full_name, year, semester FROM courses LIMIT 5').fetchall()
        print("\nFirst 5 courses:")
        for course in courses:
            print(f"  {course['course_id']}: {course['full_name']} (Year {course['year']}, Sem {course['semester']})")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    test_courses()

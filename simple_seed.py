import sqlite3
from database import init_db, get_db_connection, get_teacher_display_name, create_hod_user

def simple_seed():
    """Simple seed with just essential data"""
    try:
        # Initialize database first
        init_db()
        
        conn = get_db_connection()
        
        # Clear existing data
        tables = ['courses', 'teachers', 'departments', 'classrooms', 'users']
        for table in tables:
            try:
                conn.execute(f'DELETE FROM {table} WHERE id > 1')  # Keep admin user
            except:
                pass
        
        conn.commit()
        
        # 1. Add Courses
        courses = [
            ('AIML101', 'Machine Learning Basics', 'ML Basics', 'theory', 3, 1, 1),
            ('AIML102', 'Programming Lab', 'Prog Lab', 'practical', 2, 1, 1),
            ('IT101', 'Database Systems', 'DBMS', 'theory', 3, 1, 1),
            ('IT102', 'Web Development', 'Web Dev', 'practical', 2, 1, 1),
            ('CSE101', 'Data Structures', 'DS', 'theory', 3, 1, 1),
            ('CSE102', 'Algorithms Lab', 'Algo Lab', 'practical', 2, 1, 1),
        ]
        
        for course_id, full_name, short_name, course_type, credits, year, semester in courses:
            conn.execute('''
                INSERT INTO courses (course_id, full_name, short_name, course_type, credits, year, semester)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (course_id, full_name, short_name, course_type, credits, year, semester))
        
        # 2. Add Teachers
        teachers = [
            ('Dr. Sarah Johnson', 'female', 'Ph.D'),
            ('Mr. Rajesh Kumar', 'male', 'M.Tech'),
            ('Mrs. Priya Sharma', 'female', 'M.Tech'),
            ('Dr. Michael Chen', 'male', 'Ph.D'),
            ('Mr. Vikram Singh', 'male', 'M.Tech'),
            ('Dr. Lisa Anderson', 'female', 'Ph.D'),
        ]
        
        for name, gender, profession in teachers:
            display_name = get_teacher_display_name(name, gender, profession)
            conn.execute('''
                INSERT INTO teachers (name, display_name, gender, profession)
                VALUES (?, ?, ?, ?)
            ''', (name, display_name, gender, profession))
        
        # 3. Add Departments
        departments = [
            ('Artificial Intelligence and Machine Learning', 'AIML', 'Dr. Sarah Johnson', 2, 1, 1),
            ('Information Technology', 'IT', 'Mr. Vikram Singh', 1, 1, 1),
            ('Computer Science and Engineering', 'CSE', 'Dr. Lisa Anderson', 1, 1, 1),
        ]
        
        for name, code, head_name, sections, year, semester in departments:
            conn.execute('''
                INSERT INTO departments (name, code, head_name, sections, year, semester)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (name, code, head_name, sections, year, semester))
            
            # Create HOD user
            create_hod_user(code, name)
        
        # 4. Add Classrooms
        classrooms = [
            ('T101', 'theory', 'available', None, None),
            ('T102', 'theory', 'available', None, None),
            ('T103', 'theory', 'available', None, None),
            ('L201', 'practical', 'available', None, 'Programming Lab'),
            ('L202', 'practical', 'available', None, 'ML Lab'),
            ('L203', 'practical', 'available', None, 'Web Lab'),
        ]
        
        for number, classroom_type, status, assigned_dept, assigned_course in classrooms:
            conn.execute('''
                INSERT INTO classrooms (number, classroom_type, status, assigned_department, assigned_course)
                VALUES (?, ?, ?, ?, ?)
            ''', (number, classroom_type, status, assigned_dept, assigned_course))
        
        conn.commit()
        conn.close()
        
        print("✅ Simple seed data created successfully!")
        print("\n📊 Data Summary:")
        print(f"   • Courses: {len(courses)}")
        print(f"   • Teachers: {len(teachers)}")
        print(f"   • Departments: {len(departments)}")
        print(f"   • Classrooms: {len(classrooms)}")
        print("\n🔑 Login Credentials:")
        print("   • Admin: admin / admin123")
        print("   • HOD AIML: hod_aiml / aiml123")
        print("   • HOD IT: hod_it / it123")
        print("   • HOD CSE: hod_cse / cse123")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == '__main__':
    simple_seed()

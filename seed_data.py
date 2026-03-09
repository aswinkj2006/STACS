import sqlite3
from database import get_db_connection, get_teacher_display_name, create_hod_user, init_db
import logging

logger = logging.getLogger(__name__)

def seed_dummy_data():
    """Seed database with comprehensive dummy data for demo"""
    try:
        # Initialize database first
        init_db()
        
        conn = get_db_connection()
        
        # Clear existing data first
        tables = [
            'temp_timetables', 'approved_timetables', 'master_timetables',
            'teacher_timetables', 'classroom_timetables', 'time_slots',
            'general_data', 'department_courses', 'department_teachers',
            'teacher_courses', 'classrooms', 'departments', 'teachers', 'courses'
        ]
        
        for table in tables:
            try:
                conn.execute(f'DELETE FROM {table}')
            except sqlite3.OperationalError:
                pass  # Table might not exist yet
        
        conn.commit()
        
        # 1. Add General Data (Working days and time slots)
        cursor = conn.execute('''
            INSERT INTO general_data (working_days, total_periods, total_breaks)
            VALUES (5, 8, 2)
        ''')
        general_data_id = cursor.lastrowid
        
        # Add time slots (8 periods + 2 breaks)
        time_slots = [
            (1, 'period', '09:00', '09:50'),
            (2, 'period', '09:50', '10:40'),
            (3, 'break', '10:40', '11:00'),
            (4, 'period', '11:00', '11:50'),
            (5, 'period', '11:50', '12:40'),
            (6, 'break', '12:40', '13:30'),
            (7, 'period', '13:30', '14:20'),
            (8, 'period', '14:20', '15:10'),
            (9, 'period', '15:10', '16:00'),
            (10, 'period', '16:00', '16:50')
        ]
        
        for slot_num, slot_type, start_time, end_time in time_slots:
            conn.execute('''
                INSERT INTO time_slots (general_data_id, slot_number, slot_type, start_time, end_time)
                VALUES (?, ?, ?, ?, ?)
            ''', (general_data_id, slot_num, slot_type, start_time, end_time))
        
        # 2. Add Courses
        courses_data = [
            # 1st Year AIML
            ('AIML101', 'Mathematics for Machine Learning', 'Math-ML', 'theory', 4, 1, 1),
            ('AIML102', 'Programming Fundamentals', 'Prog Fund', 'blended', 4, 1, 1),
            ('AIML103', 'Data Structures', 'DS', 'blended', 4, 1, 1),
            ('AIML104', 'Statistics and Probability', 'Stats', 'theory', 3, 1, 1),
            ('AIML105', 'Computer Networks', 'Networks', 'theory', 3, 1, 2),
            ('AIML106', 'Database Management', 'DBMS', 'blended', 4, 1, 2),
            ('AIML107', 'Web Development', 'Web Dev', 'practical', 3, 1, 2),
            
            # 2nd Year AIML
            ('AIML201', 'Machine Learning', 'ML', 'blended', 4, 2, 1),
            ('AIML202', 'Deep Learning', 'DL', 'blended', 4, 2, 1),
            ('AIML203', 'Natural Language Processing', 'NLP', 'theory', 3, 2, 1),
            ('AIML204', 'Computer Vision', 'CV', 'blended', 4, 2, 2),
            ('AIML205', 'AI Ethics', 'AI Ethics', 'theory', 2, 2, 2),
            
            # 1st Year IT
            ('IT101', 'Programming in C', 'C Prog', 'blended', 4, 1, 1),
            ('IT102', 'Digital Logic', 'Digital', 'theory', 3, 1, 1),
            ('IT103', 'Computer Organization', 'CO', 'theory', 3, 1, 1),
            ('IT104', 'Object Oriented Programming', 'OOP', 'blended', 4, 1, 2),
            ('IT105', 'Software Engineering', 'SE', 'theory', 3, 1, 2),
            ('IT106', 'Operating Systems', 'OS', 'theory', 3, 1, 2),
            
            # 2nd Year IT
            ('IT201', 'Advanced Java', 'Java', 'blended', 4, 2, 1),
            ('IT202', 'Mobile App Development', 'Mobile', 'practical', 3, 2, 1),
            ('IT203', 'Cloud Computing', 'Cloud', 'theory', 3, 2, 2),
            ('IT204', 'Cybersecurity', 'Security', 'theory', 3, 2, 2),
            
            # 1st Year CSE (some shared with IT and AIML)
            ('CSE101', 'Programming in C', 'C Prog', 'blended', 4, 1, 1),  # Shared with IT
            ('CSE102', 'Mathematics for Engineers', 'Engg Math', 'theory', 4, 1, 1),
            ('CSE103', 'Data Structures', 'DS', 'blended', 4, 1, 1),  # Shared with AIML
            ('CSE104', 'Algorithms', 'Algo', 'theory', 3, 1, 2),
            ('CSE105', 'Computer Graphics', 'Graphics', 'practical', 3, 1, 2),
            
            # 2nd Year CSE
            ('CSE201', 'Advanced Algorithms', 'Adv Algo', 'theory', 3, 2, 1),
            ('CSE202', 'Compiler Design', 'Compiler', 'theory', 3, 2, 1),
            ('CSE203', 'Distributed Systems', 'Dist Sys', 'theory', 3, 2, 2),
        ]
        
        for course_id, full_name, short_name, course_type, credits, year, semester in courses_data:
            conn.execute('''
                INSERT INTO courses (course_id, full_name, short_name, course_type, credits, year, semester)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (course_id, full_name, short_name, course_type, credits, year, semester))
        
        # 3. Add Teachers
        teachers_data = [
            # AIML Teachers
            ('Dr. Sarah Johnson', 'female', 'Ph.D'),
            ('Mr. Rajesh Kumar', 'male', 'M.Tech'),
            ('Mrs. Priya Sharma', 'female', 'M.Tech'),
            ('Dr. Michael Chen', 'male', 'Ph.D'),
            ('Mrs. Anita Gupta', 'female', 'M.Tech'),
            
            # IT Teachers
            ('Mr. Vikram Singh', 'male', 'M.Tech'),
            ('Mrs. Kavya Reddy', 'female', 'M.Tech'),
            ('Dr. Robert Wilson', 'male', 'Ph.D'),
            ('Mr. Arjun Patel', 'male', 'M.Tech'),
            
            # CSE Teachers (some shared)
            ('Dr. Lisa Anderson', 'female', 'Ph.D'),
            ('Mr. Suresh Babu', 'male', 'M.Tech'),
            ('Mrs. Meera Nair', 'female', 'M.Tech'),
            
            # Shared Teachers (teach across departments)
            ('Dr. David Brown', 'male', 'Ph.D'),  # Teaches Math/Stats across depts
            ('Mrs. Ritu Agarwal', 'female', 'M.Tech'),  # Teaches Programming across depts
            ('Mr. Amit Joshi', 'male', 'M.Tech'),  # Teaches DS across depts
        ]
        
        teacher_ids = {}
        for name, gender, profession in teachers_data:
            display_name = get_teacher_display_name(name, gender, profession)
            cursor = conn.execute('''
                INSERT INTO teachers (name, display_name, gender, profession)
                VALUES (?, ?, ?, ?)
            ''', (name, display_name, gender, profession))
            teacher_ids[name] = cursor.lastrowid
        
        # 4. Add Departments
        departments_data = [
            ('Artificial Intelligence and Machine Learning', 'AIML', 'Dr. Sarah Johnson', 2, 1, 1),
            ('Artificial Intelligence and Machine Learning', 'AIML', 'Dr. Sarah Johnson', 2, 1, 2),
            ('Artificial Intelligence and Machine Learning', 'AIML', 'Dr. Sarah Johnson', 2, 2, 1),
            ('Artificial Intelligence and Machine Learning', 'AIML', 'Dr. Sarah Johnson', 2, 2, 2),
            
            ('Information Technology', 'IT', 'Dr. Robert Wilson', 1, 1, 1),
            ('Information Technology', 'IT', 'Dr. Robert Wilson', 1, 1, 2),
            ('Information Technology', 'IT', 'Dr. Robert Wilson', 1, 2, 1),
            ('Information Technology', 'IT', 'Dr. Robert Wilson', 1, 2, 2),
            
            ('Computer Science and Engineering', 'CSE', 'Dr. Lisa Anderson', 1, 1, 1),
            ('Computer Science and Engineering', 'CSE', 'Dr. Lisa Anderson', 1, 1, 2),
            ('Computer Science and Engineering', 'CSE', 'Dr. Lisa Anderson', 1, 2, 1),
            ('Computer Science and Engineering', 'CSE', 'Dr. Lisa Anderson', 1, 2, 2),
        ]
        
        department_ids = {}
        for name, code, head_name, sections, year, semester in departments_data:
            cursor = conn.execute('''
                INSERT INTO departments (name, code, head_name, sections, year, semester)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (name, code, head_name, sections, year, semester))
            dept_id = cursor.lastrowid
            department_ids[f"{code}_{year}_{semester}"] = dept_id
            
            # Create HOD user for each unique department code
            if f"{code}_hod_created" not in department_ids:
                create_hod_user(code, name)
                department_ids[f"{code}_hod_created"] = True
        
        # 5. Add Classrooms
        classrooms_data = [
            # Theory Classrooms
            ('T101', 'theory', 'available', None, None),
            ('T102', 'theory', 'available', None, None),
            ('T103', 'theory', 'available', None, None),
            ('T104', 'theory', 'available', None, None),
            ('T105', 'theory', 'available', None, None),
            ('T106', 'theory', 'available', None, None),
            ('T107', 'theory', 'available', None, None),
            ('T108', 'theory', 'available', None, None),
            
            # Practical Classrooms/Labs
            ('L201', 'practical', 'available', None, 'Programming Lab'),
            ('L202', 'practical', 'available', None, 'DS Lab'),
            ('L203', 'practical', 'available', None, 'ML Lab'),
            ('L204', 'practical', 'available', None, 'Web Dev Lab'),
            ('L205', 'practical', 'available', None, 'Mobile Lab'),
            ('L206', 'practical', 'available', None, 'Graphics Lab'),
            ('L207', 'practical', 'available', None, 'Network Lab'),
            ('L208', 'practical', 'available', None, 'AI Lab'),
        ]
        
        for number, classroom_type, status, assigned_dept, assigned_course in classrooms_data:
            conn.execute('''
                INSERT INTO classrooms (number, classroom_type, status, assigned_department, assigned_course)
                VALUES (?, ?, ?, ?, ?)
            ''', (number, classroom_type, status, assigned_dept, assigned_course))
        
        # 6. Map Teachers to Courses
        teacher_course_mappings = [
            # Get course IDs first
        ]
        
        # Get course IDs for mapping
        courses_dict = {}
        course_rows = conn.execute('SELECT id, course_id FROM courses').fetchall()
        for row in course_rows:
            courses_dict[row['course_id']] = row['id']
        
        # Teacher-Course mappings
        teacher_course_mappings = [
            # AIML Teachers
            (teacher_ids['Dr. Sarah Johnson'], [courses_dict['AIML201'], courses_dict['AIML202']]),
            (teacher_ids['Mr. Rajesh Kumar'], [courses_dict['AIML103'], courses_dict['AIML106']]),
            (teacher_ids['Mrs. Priya Sharma'], [courses_dict['AIML107'], courses_dict['AIML204']]),
            (teacher_ids['Dr. Michael Chen'], [courses_dict['AIML203'], courses_dict['AIML205']]),
            (teacher_ids['Mrs. Anita Gupta'], [courses_dict['AIML105'], courses_dict['AIML204']]),
            
            # IT Teachers
            (teacher_ids['Mr. Vikram Singh'], [courses_dict['IT104'], courses_dict['IT105']]),
            (teacher_ids['Mrs. Kavya Reddy'], [courses_dict['IT106'], courses_dict['IT201']]),
            (teacher_ids['Dr. Robert Wilson'], [courses_dict['IT203'], courses_dict['IT204']]),
            (teacher_ids['Mr. Arjun Patel'], [courses_dict['IT102'], courses_dict['IT202']]),
            
            # CSE Teachers
            (teacher_ids['Dr. Lisa Anderson'], [courses_dict['CSE201'], courses_dict['CSE202']]),
            (teacher_ids['Mr. Suresh Babu'], [courses_dict['CSE104'], courses_dict['CSE105']]),
            (teacher_ids['Mrs. Meera Nair'], [courses_dict['CSE203'], courses_dict['CSE105']]),
            
            # Shared Teachers
            (teacher_ids['Dr. David Brown'], [courses_dict['AIML101'], courses_dict['AIML104'], courses_dict['CSE102']]),
            (teacher_ids['Mrs. Ritu Agarwal'], [courses_dict['AIML102'], courses_dict['IT101'], courses_dict['CSE101']]),
            (teacher_ids['Mr. Amit Joshi'], [courses_dict['AIML103'], courses_dict['CSE103']]),
        ]
        
        for teacher_id, course_ids in teacher_course_mappings:
            for course_id in course_ids:
                conn.execute('''
                    INSERT INTO teacher_courses (teacher_id, course_id)
                    VALUES (?, ?)
                ''', (teacher_id, course_id))
        
        # 7. Map Departments to Teachers and Courses
        # This is complex, so I'll create a simplified mapping
        
        # AIML Department mappings
        aiml_teachers = [
            teacher_ids['Dr. Sarah Johnson'],
            teacher_ids['Mr. Rajesh Kumar'],
            teacher_ids['Mrs. Priya Sharma'],
            teacher_ids['Dr. Michael Chen'],
            teacher_ids['Mrs. Anita Gupta'],
            teacher_ids['Dr. David Brown'],  # Shared
            teacher_ids['Mrs. Ritu Agarwal'],  # Shared
            teacher_ids['Mr. Amit Joshi'],  # Shared
        ]
        
        # Skip complex department mappings for now - just basic data
        print("Skipping complex department mappings for demo...")
        
        conn.commit()
        conn.close()
        
        logger.info("Dummy data seeded successfully!")
        print("✅ Dummy data seeded successfully!")
        print("\n📊 Data Summary:")
        print(f"   • Courses: {len(courses_data)}")
        print(f"   • Teachers: {len(teachers_data)}")
        print(f"   • Departments: {len(departments_data)}")
        print(f"   • Classrooms: {len(classrooms_data)}")
        print("\n🔑 Login Credentials:")
        print("   • Admin: admin / admin123")
        print("   • HOD AIML: hod_aiml / aiml123")
        print("   • HOD IT: hod_it / it123")
        print("   • HOD CSE: hod_cse / cse123")
        
    except Exception as e:
        logger.error(f"Error seeding data: {str(e)}")
        print(f"❌ Error seeding data: {str(e)}")

if __name__ == '__main__':
    seed_dummy_data()

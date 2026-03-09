import sqlite3
import logging
from werkzeug.security import generate_password_hash

logger = logging.getLogger(__name__)

DATABASE = 'stacs.db'

def get_db_connection():
    """Get database connection with row factory"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with all required tables"""
    conn = get_db_connection()
    
    # Users table for authentication
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('admin', 'hod')),
            department TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Courses table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            short_name TEXT NOT NULL,
            course_type TEXT NOT NULL CHECK (course_type IN ('theory', 'practical', 'blended')),
            credits INTEGER NOT NULL,
            year INTEGER NOT NULL,
            semester INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Teachers table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS teachers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            display_name TEXT NOT NULL,
            gender TEXT NOT NULL CHECK (gender IN ('male', 'female')),
            profession TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Teacher-Course mapping
    conn.execute('''
        CREATE TABLE IF NOT EXISTS teacher_courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            FOREIGN KEY (teacher_id) REFERENCES teachers (id),
            FOREIGN KEY (course_id) REFERENCES courses (id),
            UNIQUE(teacher_id, course_id)
        )
    ''')
    
    # Departments table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            code TEXT UNIQUE NOT NULL,
            head_name TEXT NOT NULL,
            sections INTEGER NOT NULL DEFAULT 1,
            year INTEGER NOT NULL,
            semester INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Department-Teacher mapping
    conn.execute('''
        CREATE TABLE IF NOT EXISTS department_teachers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            section TEXT,
            FOREIGN KEY (department_id) REFERENCES departments (id),
            FOREIGN KEY (teacher_id) REFERENCES teachers (id)
        )
    ''')
    
    # Department-Course mapping
    conn.execute('''
        CREATE TABLE IF NOT EXISTS department_courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            section TEXT,
            FOREIGN KEY (department_id) REFERENCES departments (id),
            FOREIGN KEY (course_id) REFERENCES courses (id)
        )
    ''')
    
    # Classrooms table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS classrooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            number TEXT UNIQUE NOT NULL,
            classroom_type TEXT NOT NULL CHECK (classroom_type IN ('theory', 'practical')),
            status TEXT NOT NULL DEFAULT 'available' CHECK (status IN ('available', 'occupied')),
            assigned_department TEXT,
            assigned_course TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # General data for time slots
    conn.execute('''
        CREATE TABLE IF NOT EXISTS general_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            working_days INTEGER NOT NULL DEFAULT 5,
            total_periods INTEGER NOT NULL,
            total_breaks INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Time slots table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS time_slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            general_data_id INTEGER NOT NULL,
            slot_number INTEGER NOT NULL,
            slot_type TEXT NOT NULL CHECK (slot_type IN ('period', 'break')),
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            FOREIGN KEY (general_data_id) REFERENCES general_data (id)
        )
    ''')
    
    # Temporary timetables (for approval workflow)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS temp_timetables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            semester INTEGER NOT NULL,
            timetable_data TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
            created_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            reviewed_at TIMESTAMP,
            review_comments TEXT,
            FOREIGN KEY (department_id) REFERENCES departments (id),
            FOREIGN KEY (created_by) REFERENCES users (id)
        )
    ''')
    
    # Approved timetables
    conn.execute('''
        CREATE TABLE IF NOT EXISTS approved_timetables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            semester INTEGER NOT NULL,
            timetable_data TEXT NOT NULL,
            approved_by INTEGER NOT NULL,
            approved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (department_id) REFERENCES departments (id),
            FOREIGN KEY (approved_by) REFERENCES users (id)
        )
    ''')
    
    # Master timetables (consolidated view)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS master_timetables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_id INTEGER NOT NULL,
            timetable_data TEXT NOT NULL,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (department_id) REFERENCES departments (id)
        )
    ''')
    
    # Teacher timetables
    conn.execute('''
        CREATE TABLE IF NOT EXISTS teacher_timetables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER NOT NULL,
            timetable_data TEXT NOT NULL,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (teacher_id) REFERENCES teachers (id)
        )
    ''')
    
    # Classroom timetables
    conn.execute('''
        CREATE TABLE IF NOT EXISTS classroom_timetables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            classroom_id INTEGER NOT NULL,
            timetable_data TEXT NOT NULL,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (classroom_id) REFERENCES classrooms (id)
        )
    ''')
    
    conn.commit()
    
    # Create default admin user if not exists
    admin_exists = conn.execute(
        'SELECT COUNT(*) as count FROM users WHERE username = ?', ('admin',)
    ).fetchone()
    
    if admin_exists['count'] == 0:
        hashed_password = generate_password_hash('admin123')
        conn.execute(
            'INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
            ('admin', hashed_password, 'admin')
        )
        conn.commit()
        logger.info("Default admin user created: admin/admin123")
    
    conn.close()
    logger.info("Database initialized successfully")

def create_hod_user(department_code, department_name):
    """Create HOD user when department is created"""
    conn = get_db_connection()
    
    username = f"hod_{department_code.lower()}"
    password = f"{department_code.lower()}123"
    hashed_password = generate_password_hash(password)
    
    try:
        conn.execute(
            'INSERT INTO users (username, password, role, department) VALUES (?, ?, ?, ?)',
            (username, hashed_password, 'hod', department_name)
        )
        conn.commit()
        logger.info(f"HOD user created: {username}/{password}")
        return True
    except sqlite3.IntegrityError:
        logger.warning(f"HOD user {username} already exists")
        return False
    finally:
        conn.close()

def get_teacher_display_name(name, gender, profession):
    """Generate display name based on gender and profession"""
    if 'ph.d' in profession.lower() or 'phd' in profession.lower():
        return f"Dr. {name}"
    elif gender.lower() == 'female':
        return f"Mrs. {name}"
    else:
        return f"Mr. {name}"

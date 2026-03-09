import json
import logging
from itertools import combinations
from database import get_db_connection
from utils import get_working_days_list

logger = logging.getLogger(__name__)

class TimetableGenerator:
    def __init__(self):
        self.conn = get_db_connection()
        self.working_days = []
        self.time_slots = []
        self.periods_per_day = 0
        self.breaks_per_day = 0
        
    def load_general_data(self):
        """Load general data (working days, time slots)"""
        general_data = self.conn.execute(
            'SELECT * FROM general_data ORDER BY id DESC LIMIT 1'
        ).fetchone()
        
        if not general_data:
            raise ValueError("General data not configured. Please set up working days and time slots first.")
        
        self.working_days = get_working_days_list(general_data['working_days'])
        self.periods_per_day = general_data['total_periods']
        self.breaks_per_day = general_data['total_breaks']
        
        # Load time slots
        time_slots = self.conn.execute(
            'SELECT * FROM time_slots WHERE general_data_id = ? ORDER BY slot_number',
            (general_data['id'],)
        ).fetchall()
        
        self.time_slots = [dict(slot) for slot in time_slots]
        
    def get_department_data(self, department_ids, year, semester):
        """Get all data for selected departments"""
        dept_placeholders = ','.join(['?' for _ in department_ids])
        
        # Get departments
        departments = self.conn.execute(f'''
            SELECT * FROM departments 
            WHERE id IN ({dept_placeholders}) AND year = ? AND semester = ?
        ''', department_ids + [year, semester]).fetchall()
        
        # Get courses for these departments
        courses = self.conn.execute(f'''
            SELECT c.*, dc.department_id, dc.section 
            FROM courses c
            JOIN department_courses dc ON c.id = dc.course_id
            WHERE dc.department_id IN ({dept_placeholders})
        ''', department_ids).fetchall()
        
        # Get teachers for these departments
        teachers = self.conn.execute(f'''
            SELECT t.*, dt.department_id, dt.section 
            FROM teachers t
            JOIN department_teachers dt ON t.id = dt.teacher_id
            WHERE dt.department_id IN ({dept_placeholders})
        ''', department_ids).fetchall()
        
        # Get classrooms
        classrooms = self.conn.execute('SELECT * FROM classrooms').fetchall()
        
        return {
            'departments': [dict(d) for d in departments],
            'courses': [dict(c) for c in courses],
            'teachers': [dict(t) for t in teachers],
            'classrooms': [dict(cl) for cl in classrooms]
        }
    
    def get_approved_timetables(self):
        """Get all approved timetables for clash checking"""
        approved = self.conn.execute(
            'SELECT * FROM approved_timetables'
        ).fetchall()
        
        approved_data = []
        for tt in approved:
            tt_data = json.loads(tt['timetable_data'])
            approved_data.append({
                'department_id': tt['department_id'],
                'year': tt['year'],
                'semester': tt['semester'],
                'timetable': tt_data
            })
        
        return approved_data
    
    def check_hard_constraints(self, assignment, existing_assignments, approved_timetables):
        """Check all hard constraints"""
        day, period, teacher_id, course_id, classroom_id, section = assignment
        
        # 1. Teacher clash - check within current assignments
        for existing in existing_assignments:
            if (existing[0] == day and existing[1] == period and 
                existing[2] == teacher_id and existing != assignment):
                return False, "Teacher clash within current timetable"
        
        # 2. Teacher clash - check against approved timetables
        for approved in approved_timetables:
            for approved_day in approved['timetable']:
                for approved_period in approved['timetable'][approved_day]:
                    if (approved_day == day and approved_period == period and
                        approved['timetable'][approved_day][approved_period].get('teacher_id') == teacher_id):
                        return False, f"Teacher clash with approved timetable (Dept: {approved['department_id']})"
        
        # 3. Classroom clash - check within current assignments
        for existing in existing_assignments:
            if (existing[0] == day and existing[1] == period and 
                existing[4] == classroom_id and existing != assignment):
                return False, "Classroom clash within current timetable"
        
        # 4. Classroom clash - check against approved timetables
        for approved in approved_timetables:
            for approved_day in approved['timetable']:
                for approved_period in approved['timetable'][approved_day]:
                    if (approved_day == day and approved_period == period and
                        approved['timetable'][approved_day][approved_period].get('classroom_id') == classroom_id):
                        return False, f"Classroom clash with approved timetable (Dept: {approved['department_id']})"
        
        # 5. No more than 2 consecutive periods for teacher
        teacher_periods_today = [a for a in existing_assignments 
                               if a[0] == day and a[2] == teacher_id]
        teacher_periods_today.append(assignment)
        teacher_periods_today.sort(key=lambda x: x[1])
        
        consecutive_count = 1
        for i in range(1, len(teacher_periods_today)):
            if teacher_periods_today[i][1] == teacher_periods_today[i-1][1] + 1:
                consecutive_count += 1
                if consecutive_count > 2:
                    return False, "More than 2 consecutive periods for teacher"
            else:
                consecutive_count = 1
        
        return True, "Valid"
    
    def check_soft_constraints(self, assignment, existing_assignments):
        """Check soft constraints and return warnings"""
        warnings = []
        day, period, teacher_id, course_id, classroom_id, section = assignment
        
        # Get course type
        course = self.conn.execute(
            'SELECT course_type FROM courses WHERE id = ?', (course_id,)
        ).fetchone()
        
        if not course:
            return warnings
        
        course_type = course['course_type']
        
        # 1. Theory in morning (periods 1-4), practical in afternoon (periods 5-8)
        morning_periods = list(range(1, 5))  # Assuming 8 periods total
        afternoon_periods = list(range(5, 9))
        
        if course_type == 'theory' and period not in morning_periods:
            warnings.append("Theory class scheduled in afternoon")
        elif course_type == 'practical' and period not in afternoon_periods:
            warnings.append("Practical class scheduled in morning")
        
        # 2. Maximum 2 same classes per day
        same_course_today = [a for a in existing_assignments 
                           if a[0] == day and a[3] == course_id]
        if len(same_course_today) >= 2:
            warnings.append("More than 2 classes of same course in a day")
        
        # 3. 1 break per period for teacher (this is more complex, simplified here)
        teacher_periods_today = [a for a in existing_assignments 
                               if a[0] == day and a[2] == teacher_id]
        if len(teacher_periods_today) >= self.periods_per_day - 1:
            warnings.append("Teacher has very few breaks")
        
        return warnings
    
    def generate_timetable_variants(self, department_ids, year, semester, constraints_config):
        """Generate multiple timetable variants"""
        try:
            self.load_general_data()
            data = self.get_department_data(department_ids, year, semester)
            approved_timetables = self.get_approved_timetables()
            
            variants = []
            
            # Generate 3 different variants using different heuristics
            for variant_num in range(3):
                logger.info(f"Generating variant {variant_num + 1}")
                
                timetable = self.generate_single_timetable(
                    data, approved_timetables, constraints_config, variant_num
                )
                
                if timetable:
                    variants.append({
                        'variant': variant_num + 1,
                        'timetable': timetable,
                        'departments': data['departments']
                    })
                else:
                    logger.warning(f"Could not generate variant {variant_num + 1}")
            
            return variants
            
        except Exception as e:
            logger.error(f"Error generating timetables: {str(e)}")
            raise
    
    def generate_single_timetable(self, data, approved_timetables, constraints_config, variant_num):
        """Generate a single timetable using backtracking"""
        
        # Initialize timetable structure
        timetable = {}
        for day in self.working_days:
            timetable[day] = {}
            for slot in self.time_slots:
                if slot['slot_type'] == 'period':
                    timetable[day][slot['slot_number']] = None
        
        # Prepare assignments list
        assignments = []
        
        # For each department and section, create required assignments
        for dept in data['departments']:
            sections = self.get_department_sections(dept)
            
            for section in sections:
                # Get courses for this department section
                dept_courses = [c for c in data['courses'] 
                              if c['department_id'] == dept['id'] and 
                              (c['section'] == section or c['section'] is None)]
                
                # Get teachers for this department section
                dept_teachers = [t for t in data['teachers'] 
                               if t['department_id'] == dept['id'] and 
                               (t['section'] == section or t['section'] is None)]
                
                # Create assignments for each course
                for course in dept_courses:
                    # Determine number of periods needed per week
                    periods_needed = self.calculate_periods_needed(course)
                    
                    # Find suitable teachers for this course
                    suitable_teachers = self.find_suitable_teachers(course, dept_teachers)
                    
                    # Find suitable classrooms
                    suitable_classrooms = self.find_suitable_classrooms(course, data['classrooms'])
                    
                    # Create assignments
                    for _ in range(periods_needed):
                        for teacher in suitable_teachers:
                            for classroom in suitable_classrooms:
                                assignments.append({
                                    'course': course,
                                    'teacher': teacher,
                                    'classroom': classroom,
                                    'section': section,
                                    'department': dept,
                                    'assigned': False
                                })
        
        # Apply different heuristics based on variant
        if variant_num == 0:
            # Variant 1: Prioritize high-credit courses
            assignments.sort(key=lambda x: x['course']['credits'], reverse=True)
        elif variant_num == 1:
            # Variant 2: Prioritize theory courses in morning
            assignments.sort(key=lambda x: (x['course']['course_type'] != 'theory', x['course']['credits']), reverse=True)
        else:
            # Variant 3: Balance teacher workload
            assignments.sort(key=lambda x: x['teacher']['id'])
        
        # Backtracking algorithm
        assigned_slots = []
        
        for assignment in assignments:
            if assignment['assigned']:
                continue
                
            placed = False
            
            # Try to place in each time slot
            for day in self.working_days:
                for slot in self.time_slots:
                    if slot['slot_type'] != 'period':
                        continue
                        
                    period = slot['slot_number']
                    
                    if timetable[day][period] is not None:
                        continue
                    
                    # Create assignment tuple
                    slot_assignment = (
                        day, period, 
                        assignment['teacher']['id'],
                        assignment['course']['id'],
                        assignment['classroom']['id'],
                        assignment['section']
                    )
                    
                    # Check constraints
                    valid, message = self.check_hard_constraints(
                        slot_assignment, assigned_slots, approved_timetables
                    )
                    
                    if valid:
                        # Check soft constraints for warnings
                        warnings = self.check_soft_constraints(slot_assignment, assigned_slots)
                        
                        # Place the assignment
                        timetable[day][period] = {
                            'course_id': assignment['course']['id'],
                            'course_name': assignment['course']['short_name'],
                            'course_type': assignment['course']['course_type'],
                            'teacher_id': assignment['teacher']['id'],
                            'teacher_name': assignment['teacher']['display_name'],
                            'classroom_id': assignment['classroom']['id'],
                            'classroom_number': assignment['classroom']['number'],
                            'section': assignment['section'],
                            'department_id': assignment['department']['id'],
                            'warnings': warnings
                        }
                        
                        assigned_slots.append(slot_assignment)
                        assignment['assigned'] = True
                        placed = True
                        break
                
                if placed:
                    break
            
            if not placed:
                logger.warning(f"Could not place assignment for course {assignment['course']['short_name']}")
        
        return timetable
    
    def get_department_sections(self, department):
        """Get section names for a department"""
        from utils import generate_section_names
        return generate_section_names(department['code'], department['sections'])
    
    def calculate_periods_needed(self, course):
        """Calculate number of periods needed per week for a course"""
        base_periods = course['credits']
        
        # Blended courses need additional lab periods
        if course['course_type'] == 'blended':
            base_periods += 2  # Add 2 lab periods
        
        return base_periods
    
    def find_suitable_teachers(self, course, dept_teachers):
        """Find teachers who can teach this course"""
        # Get teacher-course mappings
        suitable_teachers = []
        
        for teacher in dept_teachers:
            # Check if teacher is assigned to this course
            teacher_courses = self.conn.execute(
                'SELECT course_id FROM teacher_courses WHERE teacher_id = ?',
                (teacher['id'],)
            ).fetchall()
            
            course_ids = [tc['course_id'] for tc in teacher_courses]
            
            if course['id'] in course_ids:
                suitable_teachers.append(teacher)
        
        return suitable_teachers if suitable_teachers else dept_teachers[:1]  # Fallback
    
    def find_suitable_classrooms(self, course, classrooms):
        """Find suitable classrooms for a course"""
        course_type = course['course_type']
        
        if course_type == 'practical' or course_type == 'blended':
            suitable = [c for c in classrooms if c['classroom_type'] == 'practical']
        else:
            suitable = [c for c in classrooms if c['classroom_type'] == 'theory']
        
        return suitable if suitable else classrooms[:1]  # Fallback
    
    def validate_data(self, department_ids, year, semester):
        """Validate data before generating timetable"""
        errors = []
        
        # Check if general data is configured
        general_data = self.conn.execute(
            'SELECT COUNT(*) as count FROM general_data'
        ).fetchone()
        
        if general_data['count'] == 0:
            errors.append("General data (working days, time slots) not configured")
        
        # Check if departments exist
        for dept_id in department_ids:
            dept = self.conn.execute(
                'SELECT * FROM departments WHERE id = ? AND year = ? AND semester = ?',
                (dept_id, year, semester)
            ).fetchone()
            
            if not dept:
                errors.append(f"Department with ID {dept_id} not found for year {year}, semester {semester}")
                continue
            
            # Check if department has courses
            courses_count = self.conn.execute(
                'SELECT COUNT(*) as count FROM department_courses WHERE department_id = ?',
                (dept_id,)
            ).fetchone()
            
            if courses_count['count'] == 0:
                errors.append(f"No courses assigned to department {dept['name']}")
            
            # Check if department has teachers
            teachers_count = self.conn.execute(
                'SELECT COUNT(*) as count FROM department_teachers WHERE department_id = ?',
                (dept_id,)
            ).fetchone()
            
            if teachers_count['count'] == 0:
                errors.append(f"No teachers assigned to department {dept['name']}")
        
        # Check if classrooms exist
        classrooms_count = self.conn.execute(
            'SELECT COUNT(*) as count FROM classrooms'
        ).fetchone()
        
        if classrooms_count['count'] == 0:
            errors.append("No classrooms configured")
        
        return errors

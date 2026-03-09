import logging
import os
from datetime import datetime

def setup_logging():
    """Setup logging configuration"""
    # Create logs directory if it doesn't exist
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/stacs.log'),
            logging.StreamHandler()
        ]
    )
    
    logger = logging.getLogger(__name__)
    logger.info("Logging system initialized")

def log_action(action, user_id, details=None):
    """Log user actions for audit trail"""
    logger = logging.getLogger(__name__)
    log_message = f"User {user_id} performed action: {action}"
    if details:
        log_message += f" - Details: {details}"
    logger.info(log_message)

def validate_time_format(time_str):
    """Validate time format (HH:MM)"""
    try:
        datetime.strptime(time_str, '%H:%M')
        return True
    except ValueError:
        return False

def generate_section_names(department_code, num_sections):
    """Generate section names based on number of sections"""
    if num_sections == 1:
        return [department_code]
    else:
        sections = []
        for i in range(num_sections):
            section_letter = chr(65 + i)  # A, B, C, etc.
            sections.append(f"{department_code}-{section_letter}")
        return sections

def format_timetable_for_display(timetable_data):
    """Format timetable data for display in templates"""
    # This will be implemented based on the timetable structure
    pass

def check_time_overlap(start1, end1, start2, end2):
    """Check if two time periods overlap"""
    return start1 < end2 and start2 < end1

def get_working_days_list(num_days):
    """Get list of working days"""
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    if num_days == 6:
        days.append('Saturday')
    return days[:num_days]

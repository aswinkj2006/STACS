"""
Excel Handler - Proper Excel operations for STACS
Handles Excel import/export using openpyxl
"""

import csv
import json
import io
from typing import List, Dict, Any

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.utils.dataframe import dataframe_to_rows
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

class ExcelHandler:
    """Lightweight Excel operations without pandas dependency"""
    
    @staticmethod
    def dict_to_csv_string(data: List[Dict], filename: str = None) -> str:
        """Convert list of dictionaries to CSV string"""
        if not data:
            return ""
        
        output = io.StringIO()
        fieldnames = data[0].keys()
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        
        writer.writeheader()
        writer.writerows(data)
        
        return output.getvalue()
    
    @staticmethod
    def csv_string_to_dict(csv_content: str) -> List[Dict]:
        """Convert CSV string to list of dictionaries"""
        input_stream = io.StringIO(csv_content)
        reader = csv.DictReader(input_stream)
        return [row for row in reader]
    
    @staticmethod
    def create_excel_template(template_type: str) -> bytes:
        """Create proper Excel template using openpyxl"""
        if not OPENPYXL_AVAILABLE:
            raise ImportError("openpyxl is required for Excel operations")
        
        wb = Workbook()
        ws = wb.active
        
        templates = {
            'courses': {
                'headers': ['course_id', 'full_name', 'short_name', 'course_type', 'credits', 'year', 'semester', 'parent_subjects'],
                'sample': ['CS102L', 'Data Structures Lab', 'DS Lab', 'practical', 2, 1, 2, 'CS102']
            },
            'teachers': {
                'headers': ['name', 'gender', 'profession', 'courses'],
                'sample': ['John Doe', 'male', 'M.Tech', 'CS101,CS102']
            },
            'departments': {
                'headers': ['name', 'code', 'head_name', 'sections', 'year_1_courses', 'year_2_courses', 'year_3_courses', 'year_4_courses', 'section_teachers'],
                'sample': ['Computer Science', 'CS', 'Dr. Jane Smith', 2, 'CS101,CS102,MA101', 'CS201,CS202,MA201', 'CS301,CS302,CS303', 'CS401,CS402,CS403', 'T001,T002,T003']
            },
            'classrooms': {
                'headers': ['number', 'classroom_type', 'status', 'assigned_department', 'assigned_section', 'assigned_courses', 'capacity', 'facilities'],
                'sample': ['T101', 'theory', 'available', 'CSE', 'I-CSE-A', '', 60, 'Projector, AC, Whiteboard']
            }
        }
        
        template_data = templates.get(template_type, {'headers': [], 'sample': []})
        
        # Add headers
        ws.append(template_data['headers'])
        # Add sample row
        ws.append(template_data['sample'])
        
        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output.getvalue()
    
    @staticmethod
    def process_uploaded_file(file_content: bytes, filename: str) -> List[Dict]:
        """Process uploaded Excel or CSV file and return data"""
        try:
            if filename.endswith(('.xlsx', '.xls')) and OPENPYXL_AVAILABLE:
                # Process Excel file
                wb = load_workbook(io.BytesIO(file_content))
                ws = wb.active
                
                # Get headers from first row
                headers = [cell.value for cell in ws[1]]
                
                # Get data rows
                data = []
                for row in ws.iter_rows(min_row=2, values_only=True):
                    if any(cell is not None for cell in row):  # Skip empty rows
                        row_data = {headers[i]: row[i] for i in range(len(headers)) if i < len(row)}
                        data.append(row_data)
                
                return data
            else:
                # Process CSV file
                content = file_content.decode('utf-8')
                return ExcelHandler.csv_string_to_dict(content)
        except Exception as e:
            raise ValueError(f"Error processing file: {str(e)}")

# Pandas compatibility layer
def read_csv_from_string(csv_content: str) -> List[Dict]:
    """Pandas-like function using our ExcelHandler"""
    return ExcelHandler.csv_string_to_dict(csv_content)

def to_csv_string(data: List[Dict]) -> str:
    """Pandas-like function using our ExcelHandler"""
    return ExcelHandler.dict_to_csv_string(data)

# If pandas is available, use it; otherwise use our handler
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
    print("✅ Pandas available - using pandas for Excel operations")
except ImportError:
    PANDAS_AVAILABLE = False
    print("⚠️  Pandas not available - using lightweight CSV handler")

def safe_read_excel(file_path_or_buffer, **kwargs):
    """Safe Excel reading with fallback"""
    if PANDAS_AVAILABLE:
        return pd.read_excel(file_path_or_buffer, **kwargs)
    else:
        # Fallback to CSV if it's a CSV file
        if hasattr(file_path_or_buffer, 'read'):
            content = file_path_or_buffer.read().decode('utf-8')
            return ExcelHandler.csv_string_to_dict(content)
        else:
            raise NotImplementedError("Excel files require pandas. Please install pandas or use CSV files.")

def safe_to_excel(data, file_path_or_buffer, **kwargs):
    """Safe Excel writing with fallback"""
    if PANDAS_AVAILABLE:
        df = pd.DataFrame(data)
        return df.to_excel(file_path_or_buffer, **kwargs)
    else:
        # Fallback to CSV
        csv_content = ExcelHandler.dict_to_csv_string(data)
        if hasattr(file_path_or_buffer, 'write'):
            file_path_or_buffer.write(csv_content.encode('utf-8'))
        else:
            with open(file_path_or_buffer.replace('.xlsx', '.csv'), 'w', newline='', encoding='utf-8') as f:
                f.write(csv_content)
        return csv_content

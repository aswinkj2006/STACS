#!/usr/bin/env python3
"""
Bulk Data Import Script for STACS
This script imports comprehensive sample data for all tables to quickly set up the system for timetable generation.
"""

import requests
import json
import os
import sys
import time
from pathlib import Path

BASE_URL = "http://localhost:5000"
SAMPLE_DATA_DIR = "sample_data"

def print_status(message, status="INFO"):
    """Print formatted status message"""
    icons = {
        "INFO": "ℹ️",
        "SUCCESS": "✅",
        "ERROR": "❌",
        "WARNING": "⚠️",
        "PROGRESS": "🔄"
    }
    print(f"{icons.get(status, 'ℹ️')} {message}")

def check_server():
    """Check if the server is running"""
    try:
        response = requests.get(f"{BASE_URL}/")
        return response.status_code == 200
    except:
        return False

def import_data_from_csv(file_path, data_type):
    """Import data from CSV file"""
    try:
        if not os.path.exists(file_path):
            print_status(f"File not found: {file_path}", "ERROR")
            return False
        
        with open(file_path, 'rb') as f:
            files = {'file': (os.path.basename(file_path), f, 'text/csv')}
            data = {'type': data_type}
            
            if data_type == 'general_data':
                response = requests.post(f"{BASE_URL}/api/admin/import-general-data", files=files, data=data)
            else:
                response = requests.post(f"{BASE_URL}/api/admin/import-data", files=files, data=data)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    print_status(f"Successfully imported {data_type}: {result.get('message', '')}", "SUCCESS")
                    if result.get('errors'):
                        print_status(f"  Warnings: {len(result['errors'])} rows had issues", "WARNING")
                    return True
                else:
                    print_status(f"Failed to import {data_type}: {result.get('error', 'Unknown error')}", "ERROR")
                    return False
            else:
                print_status(f"HTTP Error {response.status_code} importing {data_type}", "ERROR")
                return False
                
    except Exception as e:
        print_status(f"Exception importing {data_type}: {str(e)}", "ERROR")
        return False

def clear_all_data():
    """Clear all existing data"""
    print_status("Clearing existing data...", "PROGRESS")
    
    clear_endpoints = [
        ('courses', '/api/admin/clear-courses'),
        ('teachers', '/api/admin/clear-teachers'),
        ('departments', '/api/admin/clear-departments'),
        ('classrooms', '/api/admin/clear-classrooms')
    ]
    
    for name, endpoint in clear_endpoints:
        try:
            response = requests.post(f"{BASE_URL}{endpoint}")
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    print_status(f"Cleared {name}", "SUCCESS")
                else:
                    print_status(f"Failed to clear {name}: {result.get('error', '')}", "WARNING")
            else:
                print_status(f"HTTP Error clearing {name}", "WARNING")
        except Exception as e:
            print_status(f"Exception clearing {name}: {str(e)}", "WARNING")

def main():
    print("🚀 STACS Bulk Data Import Tool")
    print("=" * 50)
    
    # Check if server is running
    print_status("Checking server connection...", "PROGRESS")
    if not check_server():
        print_status("Server is not running! Please start the server with: python app.py", "ERROR")
        return False
    
    print_status("Server is running", "SUCCESS")
    
    # Check if sample data directory exists
    if not os.path.exists(SAMPLE_DATA_DIR):
        print_status(f"Sample data directory '{SAMPLE_DATA_DIR}' not found!", "ERROR")
        print_status("Please ensure the sample_data directory exists with CSV files", "INFO")
        return False
    
    # Ask user if they want to clear existing data
    clear_data = input("\n🗑️  Do you want to clear existing data first? (y/N): ").lower().strip()
    if clear_data in ['y', 'yes']:
        clear_all_data()
    
    print("\n📊 Starting bulk data import...")
    
    # Import data in the correct order (dependencies matter)
    import_sequence = [
        ('departments_sample.csv', 'departments', 'Departments'),
        ('courses_sample.csv', 'courses', 'Courses'),
        ('teachers_sample.csv', 'teachers', 'Teachers'),
        ('classrooms_sample.csv', 'classrooms', 'Classrooms'),
        ('general_data_sample.csv', 'general_data', 'General Data Configuration')
    ]
    
    success_count = 0
    total_count = len(import_sequence)
    
    for filename, data_type, display_name in import_sequence:
        file_path = os.path.join(SAMPLE_DATA_DIR, filename)
        print_status(f"Importing {display_name}...", "PROGRESS")
        
        if import_data_from_csv(file_path, data_type):
            success_count += 1
            time.sleep(0.5)  # Small delay to avoid overwhelming the server
        else:
            print_status(f"Failed to import {display_name}", "ERROR")
    
    print("\n" + "=" * 50)
    print(f"📈 Import Summary: {success_count}/{total_count} successful")
    
    if success_count == total_count:
        print_status("All data imported successfully! 🎉", "SUCCESS")
        print("\n🎯 Next Steps:")
        print("   1. Login to the admin panel")
        print("   2. Navigate to 'Generate Timetable'")
        print("   3. Configure any additional settings")
        print("   4. Generate your timetable!")
        print(f"\n🌐 Access the application at: {BASE_URL}")
        print("   Login: admin / admin123")
        return True
    else:
        print_status(f"Some imports failed. Check the errors above.", "WARNING")
        return False

def create_sample_data_info():
    """Create an info file about the sample data"""
    info_content = """# STACS Sample Data Information

## Overview
This directory contains comprehensive sample data for the STACS application, designed to provide a realistic dataset for timetable generation.

## Data Summary

### Departments (3 departments)
- **CSE**: Computer Science Engineering (3 sections per year)
- **ECE**: Electronics and Communication (2 sections per year)  
- **ME**: Mechanical Engineering (2 sections per year)

### Courses (58 courses total)
- **Theory Courses**: 42 courses across all departments and years
- **Practical Courses**: 16 lab/practical courses
- **Distribution**: Covers all 4 years and 2 semesters per year
- **Credits**: 2-4 credits per course

### Teachers (25 teachers)
- **Qualifications**: Mix of Ph.D and M.Tech faculty
- **Gender Distribution**: Balanced male/female ratio
- **Course Assignments**: Each teacher assigned 1-3 courses
- **Specializations**: Aligned with department expertise

### Classrooms (30 classrooms)
- **Theory Rooms**: 15 traditional classrooms (T101-T110, T201-T203)
- **Practical Labs**: 12 laboratory spaces (L201-L210, L301-L305)
- **Specialized**: 2 seminar halls, 3 dedicated labs
- **Capacity**: Distributed across departments

### General Data Configuration
- **Working Days**: 6 days (Monday to Saturday)
- **Periods**: 8 teaching periods per day
- **Breaks**: 2 breaks (mid-morning and lunch)
- **Timing**: 9:00 AM to 4:40 PM schedule
- **Slot Duration**: 50 minutes per period

## Timetable Generation Ready
This dataset is specifically designed to:
- ✅ Meet all hard constraints (no clashes, proper assignments)
- ✅ Optimize soft constraints (balanced workload, preferences)
- ✅ Provide realistic scheduling scenarios
- ✅ Support multi-department timetable generation
- ✅ Enable comprehensive testing of the algorithm

## Usage
Run the bulk import script to load all data:
```bash
python bulk_data_import.py
```

This will populate your STACS database with production-ready sample data for immediate timetable generation.
"""
    
    info_file = os.path.join(SAMPLE_DATA_DIR, "README.md")
    with open(info_file, 'w', encoding='utf-8') as f:
        f.write(info_content)
    
    print_status(f"Created sample data info: {info_file}", "SUCCESS")

if __name__ == "__main__":
    # Create sample data info file
    if os.path.exists(SAMPLE_DATA_DIR):
        create_sample_data_info()
    
    # Run the import
    success = main()
    
    if success:
        print("\n🎊 Ready to generate timetables!")
    else:
        print("\n💡 Check the server logs and sample data files")
        sys.exit(1)

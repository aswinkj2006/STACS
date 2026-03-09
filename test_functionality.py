#!/usr/bin/env python3
"""
Test script to verify STACS functionality
Tests all the major features we've implemented
"""

import requests
import json
import sys
import time
from datetime import datetime

BASE_URL = "http://localhost:5000"

def test_api_endpoint(endpoint, method="GET", data=None, files=None):
    """Test an API endpoint"""
    try:
        url = f"{BASE_URL}{endpoint}"
        
        if method == "GET":
            response = requests.get(url)
        elif method == "POST":
            if files:
                response = requests.post(url, files=files, data=data)
            else:
                response = requests.post(url, json=data)
        elif method == "PUT":
            response = requests.put(url, json=data)
        elif method == "DELETE":
            response = requests.delete(url)
        
        return response.status_code, response.json() if response.content else {}
    except Exception as e:
        return 500, {"error": str(e)}

def print_test_result(test_name, success, message=""):
    """Print formatted test result"""
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status} {test_name}")
    if message:
        print(f"    {message}")

def main():
    print("🧪 STACS Functionality Test Suite")
    print("=" * 50)
    
    # Test 1: Check if server is running
    print("\n📡 Testing Server Connection...")
    try:
        response = requests.get(f"{BASE_URL}/")
        server_running = response.status_code == 200
        print_test_result("Server Connection", server_running, f"Status: {response.status_code}")
    except:
        print_test_result("Server Connection", False, "Server not running")
        print("\n❗ Please start the server with: python app.py")
        return
    
    # Test 2: Dashboard Stats API
    print("\n📊 Testing Dashboard API...")
    status, data = test_api_endpoint("/api/admin/dashboard-stats")
    success = status == 200 and 'courses' in data
    print_test_result("Dashboard Stats API", success, f"Status: {status}")
    
    # Test 3: Courses API
    print("\n📚 Testing Courses API...")
    
    # Get courses
    status, data = test_api_endpoint("/api/admin/courses")
    success = status == 200 and 'courses' in data
    print_test_result("Get Courses", success, f"Found {len(data.get('courses', []))} courses")
    
    # Add a test course
    test_course = {
        "course_id": "TEST101",
        "full_name": "Test Course",
        "short_name": "Test",
        "course_type": "theory",
        "credits": 3,
        "year": 1,
        "semester": 1
    }
    status, data = test_api_endpoint("/api/admin/courses", "POST", test_course)
    success = status == 200 and data.get('success', False)
    print_test_result("Add Course", success, data.get('message', ''))
    
    # Test 4: Teachers API
    print("\n👨‍🏫 Testing Teachers API...")
    
    # Get teachers
    status, data = test_api_endpoint("/api/admin/teachers")
    success = status == 200 and 'teachers' in data
    print_test_result("Get Teachers", success, f"Found {len(data.get('teachers', []))} teachers")
    
    # Add a test teacher
    test_teacher = {
        "name": "Test Teacher",
        "gender": "male",
        "profession": "M.Tech",
        "courses": []
    }
    status, data = test_api_endpoint("/api/admin/teachers", "POST", test_teacher)
    success = status == 200 and data.get('success', False)
    print_test_result("Add Teacher", success, data.get('message', ''))
    
    # Test 5: Departments API
    print("\n🏢 Testing Departments API...")
    
    # Get departments
    status, data = test_api_endpoint("/api/admin/departments")
    success = status == 200 and 'departments' in data
    print_test_result("Get Departments", success, f"Found {len(data.get('departments', []))} departments")
    
    # Test 6: Classrooms API
    print("\n🚪 Testing Classrooms API...")
    
    # Get classrooms
    status, data = test_api_endpoint("/api/admin/classrooms")
    success = status == 200 and 'classrooms' in data
    print_test_result("Get Classrooms", success, f"Found {len(data.get('classrooms', []))} classrooms")
    
    # Add a test classroom
    test_classroom = {
        "number": "TEST101",
        "classroom_type": "theory",
        "status": "available"
    }
    status, data = test_api_endpoint("/api/admin/classrooms", "POST", test_classroom)
    success = status == 200 and data.get('success', False)
    print_test_result("Add Classroom", success, data.get('message', ''))
    
    # Test 7: General Data API
    print("\n⚙️ Testing General Data API...")
    
    # Get general data
    status, data = test_api_endpoint("/api/admin/general-data")
    success = status == 200
    print_test_result("Get General Data", success, f"Status: {status}")
    
    # Test 8: Template Download
    print("\n📥 Testing Template Downloads...")
    
    templates = ['courses', 'teachers', 'departments', 'classrooms']
    for template in templates:
        try:
            response = requests.get(f"{BASE_URL}/api/admin/download-template/{template}")
            success = response.status_code == 200 and response.headers.get('content-type', '').startswith('application/')
            print_test_result(f"Download {template.title()} Template", success, f"Status: {response.status_code}")
        except Exception as e:
            print_test_result(f"Download {template.title()} Template", False, str(e))
    
    # Test 9: Delete All Operations
    print("\n🗑️ Testing Delete All Operations...")
    
    delete_endpoints = [
        ('/api/admin/clear-courses', 'Clear Courses'),
        ('/api/admin/clear-teachers', 'Clear Teachers'),
        ('/api/admin/clear-departments', 'Clear Departments'),
        ('/api/admin/clear-classrooms', 'Clear Classrooms')
    ]
    
    for endpoint, name in delete_endpoints:
        status, data = test_api_endpoint(endpoint, "POST")
        success = status == 200 and data.get('success', False)
        print_test_result(name, success, data.get('message', ''))
    
    print("\n" + "=" * 50)
    print("🎉 Test Suite Complete!")
    print("\n💡 Tips:")
    print("   - If any tests failed, check the server logs")
    print("   - Make sure the database is properly initialized")
    print("   - Verify all dependencies are installed")
    print(f"   - Access the application at: {BASE_URL}")

if __name__ == "__main__":
    main()

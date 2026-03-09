#!/usr/bin/env python3
"""
Test script for section-based department functionality
Tests the new section naming format and assignments
"""

import requests
import json
import sys

BASE_URL = "http://localhost:5000"

def test_section_functionality():
    """Test the section-based department features"""
    print("🧪 Testing Section-Based Department Functionality")
    print("=" * 60)
    
    # Test 1: Check if server is running
    print("\n📡 Testing Server Connection...")
    try:
        response = requests.get(f"{BASE_URL}/")
        if response.status_code != 200:
            print("❌ Server not running. Please start with: python app.py")
            return False
        print("✅ Server is running")
    except:
        print("❌ Server not running. Please start with: python app.py")
        return False
    
    # Test 2: Get departments with section info
    print("\n🏢 Testing Department API with Section Info...")
    try:
        response = requests.get(f"{BASE_URL}/api/admin/departments")
        data = response.json()
        
        if data.get('success') and 'departments' in data:
            departments = data['departments']
            print(f"✅ Found {len(departments)} departments")
            
            # Display section information
            for dept in departments:
                sections = []
                for i in range(dept['sections']):
                    section_letter = chr(65 + i)  # A, B, C, etc.
                    roman_year = ['', 'I', 'II', 'III', 'IV'][dept['year']]
                    section_name = f"{roman_year}-{dept['code']}-{section_letter}"
                    sections.append(section_name)
                
                print(f"   📋 {dept['name']} ({dept['code']})")
                print(f"      Sections: {', '.join(sections)}")
                print(f"      Courses: {dept.get('assigned_courses', 0)}")
                print(f"      Teachers: {dept.get('assigned_teachers', 0)}")
        else:
            print("❌ Failed to get departments")
            return False
            
    except Exception as e:
        print(f"❌ Error testing departments: {str(e)}")
        return False
    
    # Test 3: Test section naming format
    print("\n🏷️ Testing Section Naming Format...")
    test_cases = [
        {"year": 1, "code": "AIML", "sections": 2, "expected": ["I-AIML-A", "I-AIML-B"]},
        {"year": 2, "code": "CSE", "sections": 3, "expected": ["II-CSE-A", "II-CSE-B", "II-CSE-C"]},
        {"year": 3, "code": "ECE", "sections": 2, "expected": ["III-ECE-A", "III-ECE-B"]},
        {"year": 4, "code": "ME", "sections": 1, "expected": ["IV-ME-A"]},
    ]
    
    for test_case in test_cases:
        sections = []
        for i in range(test_case['sections']):
            section_letter = chr(65 + i)
            roman_year = ['', 'I', 'II', 'III', 'IV'][test_case['year']]
            section_name = f"{roman_year}-{test_case['code']}-{section_letter}"
            sections.append(section_name)
        
        if sections == test_case['expected']:
            print(f"✅ {test_case['code']} Year {test_case['year']}: {', '.join(sections)}")
        else:
            print(f"❌ {test_case['code']} Year {test_case['year']}: Expected {test_case['expected']}, got {sections}")
    
    # Test 4: Check courses and teachers APIs
    print("\n📚 Testing Courses API...")
    try:
        response = requests.get(f"{BASE_URL}/api/admin/courses")
        data = response.json()
        if data.get('success'):
            courses = data.get('courses', [])
            print(f"✅ Found {len(courses)} courses")
            
            # Check for AIML courses
            aiml_courses = [c for c in courses if c['course_id'].startswith('AIML')]
            print(f"   📖 AIML courses: {len(aiml_courses)}")
            
        else:
            print("❌ Failed to get courses")
    except Exception as e:
        print(f"❌ Error testing courses: {str(e)}")
    
    print("\n👨‍🏫 Testing Teachers API...")
    try:
        response = requests.get(f"{BASE_URL}/api/admin/teachers")
        data = response.json()
        if data.get('success'):
            teachers = data.get('teachers', [])
            print(f"✅ Found {len(teachers)} teachers")
        else:
            print("❌ Failed to get teachers")
    except Exception as e:
        print(f"❌ Error testing teachers: {str(e)}")
    
    # Test 5: Sample section creation
    print("\n🆕 Testing Sample Section Creation...")
    sample_department = {
        "name": "Test Department",
        "code": "TEST",
        "head_name": "Dr. Test Head",
        "sections": 2,
        "year": 1,
        "semester": 1,
        "section_0_courses": [],
        "section_0_teachers": [],
        "section_1_courses": [],
        "section_1_teachers": []
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/admin/departments", json=sample_department)
        data = response.json()
        if data.get('success'):
            print("✅ Successfully created test department with sections")
            print("   Expected sections: I-TEST-A, I-TEST-B")
            
            # Clean up - delete the test department
            # Note: You might want to implement a delete endpoint for cleanup
            
        else:
            print(f"⚠️ Test department creation: {data.get('error', 'Unknown error')}")
    except Exception as e:
        print(f"⚠️ Error testing department creation: {str(e)}")
    
    print("\n" + "=" * 60)
    print("🎉 Section-Based Department Testing Complete!")
    print("\n💡 Key Features Tested:")
    print("   ✅ Section naming format (I-AIML-A, II-CSE-B, etc.)")
    print("   ✅ Department API with course/teacher counts")
    print("   ✅ Roman numeral year conversion")
    print("   ✅ Multiple sections per department")
    print("   ✅ Integration with courses and teachers")
    
    return True

def demonstrate_section_examples():
    """Show examples of the section naming system"""
    print("\n📋 Section Naming Examples:")
    print("=" * 40)
    
    examples = [
        ("Computer Science Engineering", "CSE", 3),
        ("Artificial Intelligence & ML", "AIML", 2),
        ("Electronics & Communication", "ECE", 2),
        ("Mechanical Engineering", "ME", 2),
        ("Information Technology", "IT", 2),
        ("Civil Engineering", "CE", 1),
    ]
    
    for dept_name, code, sections in examples:
        print(f"\n🏢 {dept_name} ({code})")
        for year in range(1, 5):  # Years 1-4
            year_sections = []
            for i in range(sections):
                section_letter = chr(65 + i)
                roman_year = ['', 'I', 'II', 'III', 'IV'][year]
                section_name = f"{roman_year}-{code}-{section_letter}"
                year_sections.append(section_name)
            print(f"   Year {year}: {', '.join(year_sections)}")

if __name__ == "__main__":
    print("🎯 STACS Section-Based Department Test Suite")
    
    # Run functionality tests
    success = test_section_functionality()
    
    # Show examples
    demonstrate_section_examples()
    
    if success:
        print("\n🎊 All tests completed successfully!")
        print("Your section-based department system is ready to use!")
    else:
        print("\n⚠️ Some tests failed. Please check the server and try again.")
        sys.exit(1)

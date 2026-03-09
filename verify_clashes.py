"""
Verify that pre-generated timetables have no clashes
"""

import json

def verify_timetables():
    with open('pre_generated_timetables.json', 'r') as f:
        data = json.load(f)
    
    # Check AIML department for clashes
    aiml_data = data['AIML']['year1_sem1']['basic']['timetable_data']['AIML']
    
    print("=== CLASH VERIFICATION FOR AIML BASIC VARIETY ===")
    
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    periods = ['Period1', 'Period2', 'Period3', 'Period4', 'Period5', 'Period6']
    
    total_clashes = 0
    
    for day in days:
        for period in periods:
            # Get assignments for both sections at this time
            section_a = aiml_data['I-AIML-A'][day][period]
            section_b = aiml_data['I-AIML-B'][day][period]
            
            # Skip breaks
            if section_a.get('type') == 'break' or section_b.get('type') == 'break':
                continue
            
            # Check teacher clash
            teacher_a = section_a.get('teacher')
            teacher_b = section_b.get('teacher')
            
            if teacher_a and teacher_b and teacher_a == teacher_b:
                print(f"❌ TEACHER CLASH: {teacher_a} at {day} {period}")
                print(f"   Section A: {section_a.get('course_id')} - {section_a.get('course_name')}")
                print(f"   Section B: {section_b.get('course_id')} - {section_b.get('course_name')}")
                total_clashes += 1
            
            # Check classroom clash
            classroom_a = section_a.get('classroom')
            classroom_b = section_b.get('classroom')
            
            if classroom_a and classroom_b and classroom_a == classroom_b:
                print(f"❌ CLASSROOM CLASH: {classroom_a} at {day} {period}")
                print(f"   Section A: {section_a.get('course_id')} in {classroom_a}")
                print(f"   Section B: {section_b.get('course_id')} in {classroom_b}")
                total_clashes += 1
    
    if total_clashes == 0:
        print("✅ NO CLASHES DETECTED! Timetable is clean.")
    else:
        print(f"❌ TOTAL CLASHES FOUND: {total_clashes}")
    
    # Show sample assignments for verification
    print("\n=== SAMPLE ASSIGNMENTS ===")
    print("Monday Period1:")
    print(f"  Section A: {aiml_data['I-AIML-A']['Monday']['Period1'].get('teacher')} - {aiml_data['I-AIML-A']['Monday']['Period1'].get('course_id')}")
    print(f"  Section B: {aiml_data['I-AIML-B']['Monday']['Period1'].get('teacher')} - {aiml_data['I-AIML-B']['Monday']['Period1'].get('course_id')}")
    
    print("Monday Period2:")
    print(f"  Section A: {aiml_data['I-AIML-A']['Monday']['Period2'].get('teacher')} - {aiml_data['I-AIML-A']['Monday']['Period2'].get('course_id')}")
    print(f"  Section B: {aiml_data['I-AIML-B']['Monday']['Period2'].get('teacher')} - {aiml_data['I-AIML-B']['Monday']['Period2'].get('course_id')}")

if __name__ == "__main__":
    verify_timetables()

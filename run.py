#!/usr/bin/env python3
"""
STACS - Smart Timetable and Classroom Scheduler
Run script for development server
"""

import os
import sys
from app import app

def main():
    """Main function to run the application"""
    
    print("🚀 Starting STACS - Smart Timetable and Classroom Scheduler")
    print("=" * 60)
    
    # Check if database exists, if not it will be created automatically
    if not os.path.exists('stacs.db'):
        print("🗄️  Database will be created automatically on first run...")
    
    print("🌐 Starting Flask development server...")
    print("📍 Access the application at: http://localhost:5000")
    print("🔑 Default admin login: admin / admin123")
    print("=" * 60)
    
    # Run the Flask app
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        use_reloader=True
    )

if __name__ == '__main__':
    main()

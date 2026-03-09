import sqlite3
import os

# Remove existing database
if os.path.exists('stacs.db'):
    os.remove('stacs.db')

# Create new database
conn = sqlite3.connect('stacs.db')
conn.execute('CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)')
conn.execute('INSERT INTO test (name) VALUES (?)', ('Test Data',))
conn.commit()

# Verify data
result = conn.execute('SELECT * FROM test').fetchone()
print(f"Test result: {result}")

conn.close()
print("Database test successful!")

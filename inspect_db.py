#!/usr/bin/env python
"""
Database inspection script - Shows what's stored in users and tasks tables
Run: python inspect_db.py
"""

import os
from sqlalchemy import text, inspect
from database import SessionLocal, engine

print("=" * 80)
print("DATABASE INSPECTION - Task Manager")
print("=" * 80)

# Get connection info
db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/taskdb")
print(f"\nConnected to: {db_url.split('@')[1]}\n")

session = SessionLocal()

try:
    # 1) Show table structure
    print("\n" + "=" * 80)
    print("1. USERS TABLE STRUCTURE")
    print("=" * 80)
    
    inspector = inspect(engine)
    users_columns = inspector.get_columns('users')
    
    print("\nColumns in 'users' table:")
    for col in users_columns:
        col_type = str(col['type'])
        nullable = "NULL" if col['nullable'] else "NOT NULL"
        print(f"  - {col['name']:20} {col_type:15} {nullable}")
    
    # 2) Show all users
    print("\n" + "=" * 80)
    print("2. USERS DATA (what's actually stored)")
    print("=" * 80)
    
    result = session.execute(text("SELECT id, email, hashed_password FROM users ORDER BY id"))
    rows = result.fetchall()
    
    if rows:
        print(f"\nTotal users: {len(rows)}\n")
        for row in rows:
            user_id, email, hashed_pwd = row
            print(f"ID: {user_id}")
            print(f"Email: {email}")
            print(f"Hashed Password (stored in DB):")
            print(f"  {hashed_pwd[:50]}...")  # Show first 50 chars
            print(f"  (Full length: {len(hashed_pwd)} characters)")
            print()
    else:
        print("\nNo users found in database.")
    
    # 3) Show tasks table structure
    print("\n" + "=" * 80)
    print("3. TASKS TABLE STRUCTURE")
    print("=" * 80)
    
    tasks_columns = inspector.get_columns('tasks')
    
    print("\nColumns in 'tasks' table:")
    for col in tasks_columns:
        col_type = str(col['type'])
        nullable = "NULL" if col['nullable'] else "NOT NULL"
        print(f"  - {col['name']:20} {col_type:15} {nullable}")
    
    # 4) Show all tasks
    print("\n" + "=" * 80)
    print("4. TASKS DATA (what's stored)")
    print("=" * 80)
    
    result = session.execute(text("SELECT id, title, description, status, user_id FROM tasks ORDER BY id"))
    rows = result.fetchall()
    
    if rows:
        print(f"\nTotal tasks: {len(rows)}\n")
        for row in rows:
            task_id, title, desc, status, user_id = row
            print(f"ID: {task_id}")
            print(f"Title: {title}")
            print(f"Description: {desc}")
            print(f"Status: {status}")
            print(f"User ID: {user_id}")
            print()
    else:
        print("\nNo tasks found in database.")
    
    # 5) Show password details
    print("\n" + "=" * 80)
    print("5. PASSWORD HASH EXPLANATION")
    print("=" * 80)
    
    if rows:
        first_user = session.execute(text("SELECT email, hashed_password FROM users LIMIT 1")).fetchone()
        if first_user:
            email, hashed = first_user
            print(f"\nExample from user: {email}")
            print(f"Plain password sent by user: 'Test1234' (never stored)")
            print(f"Hashed password stored in DB:")
            print(f"  {hashed}")
            print(f"\nHash details:")
            print(f"  - Algorithm: pbkdf2_sha256")
            print(f"  - Length: {len(hashed)} characters")
            print(f"  - Cannot be reversed (one-way hash)")
            print(f"  - When user logs in again:")
            print(f"    1. User sends plain 'Test1234'")
            print(f"    2. System hashes it using same algorithm")
            print(f"    3. Compares new hash with stored hash")
            print(f"    4. If they match -> password is correct")
            print(f"    5. If different -> password is wrong")
    
    print("\n" + "=" * 80)
    print("END OF INSPECTION")
    print("=" * 80 + "\n")

except Exception as e:
    print(f"\nError connecting to database: {e}")
    print("\nMake sure:")
    print("  1. PostgreSQL is running")
    print("  2. Database 'taskdb' exists")
    print("  3. Connection string is correct in database.py")

finally:
    session.close()

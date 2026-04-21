# How to Check Your Database Directly

## Method 1: Run Python Script (Easy)

```bash
cd c:\Users\vimal\Desktop\Bootcamp\task_manager
c:/Users/vimal/Desktop/Bootcamp/.venv/Scripts/python.exe inspect_db.py
```

This shows:

- Table structure (what columns exist)
- All users stored (id, email, hashed password)
- All tasks stored
- Password hash explanation

## Method 2: Use psql Command Line (Advanced)

### Step 1: Connect to PostgreSQL

```bash
psql -U postgres -h localhost -d taskdb
```

Enter password: `postgres`

### Step 2: Inside psql, run these commands

#### See all users

```sql
SELECT * FROM users;
SELECT id, email, hashed_password FROM users;
```

#### See all tasks

```sql
SELECT * FROM tasks;
SELECT id, title, description, status, user_id FROM tasks;
```

#### See table structure

```sql
\d users
\d tasks
```

#### Count records

```sql
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM tasks;
```

#### Find a specific user

```sql
SELECT * FROM users WHERE email = 'user2@example.com';
```

#### Exit psql

```sql
\q
```

## Method 3: Use DBeaver or pgAdmin (GUI Client)

These are graphical tools that make it easier to browse databases:

- **DBeaver**: https://dbeaver.io/download/
- **pgAdmin**: https://www.pgadmin.org/download/

Connect with:

- Host: localhost
- Port: 5432
- User: postgres
- Password: postgres
- Database: taskdb

## What You'll See

### Users Table:

```
id  | email                | hashed_password
----|----------------------|--------------------------------
1   | user2@example.com    | $pbkdf2-sha256$29000$w5jTO...
2   | user@example.com     | $pbkdf2-sha256$29000$tJaSc...
3   | vimal007.x@gmail.com | $pbkdf2-sha256$29000$sBbi/H...
```

### Tasks Table:

```
id | title | description | status   | user_id
---|-------|-------------|----------|--------
   |       |             |          |
(Currently empty - create some via API)
```

## Understanding the Password Hash

- **Format**: `$pbkdf2-sha256$29000$[salt]$[hash]`
- **Algorithm**: pbkdf2-sha256 (Password-Based Key Derivation Function 2)
- **Iterations**: 29000 (makes it slow, prevents fast brute-force)
- **Salt**: Random unique value to prevent rainbow tables
- **Hash**: One-way function - cannot be reversed to get original password

Example flow:

1. User enters: `Test1234`
2. System applies pbkdf2-sha256 with salt
3. Result stored: `$pbkdf2-sha256$29000$...`
4. Next login, user enters `Test1234` again
5. System hashes it same way
6. Compares new hash with stored hash
7. If match → login successful
8. Plain password is NEVER stored

## Key Points

✔ Plain passwords are NEVER stored in database
✔ Hashed passwords CANNOT be reversed
✔ Each user gets a unique salt in their hash
✔ Even if two users have same password, hashes look different
✔ Password verification is done via hash comparison

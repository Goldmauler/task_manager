# Task Manager API - Clear Code Documentation

## 1) What this project does

This FastAPI project provides:

- User signup
- User login (two endpoints: form-based token and JSON login)
- JWT-based authentication
- Task CRUD operations for the logged-in user only

Main idea:

- User registers with email + password
- Password is hashed before storing in database
- User logs in and receives JWT access token
- Protected endpoints read token, find the user, and allow only that user's task operations

## 2) Project files and responsibilities

- main.py: API routes, dependency wiring, auth checks, task logic
- auth.py: password hashing/verification and JWT generation/validation
- database.py: database engine, session factory, SQLAlchemy Base
- models.py: users/tasks table structure
- schemas.py: request/response validation models

## 3) End-to-end data flow

### Signup flow (store to DB)

1. Client sends POST /signup with JSON body (email, password)
2. FastAPI validates with UserCreate schema
3. API checks if email already exists in users table
4. API hashes plain password using auth.hash_password
5. API creates models.User object with email + hashed_password
6. API stores row using db.add + db.commit
7. API fetches latest DB state using db.refresh and returns safe response (id, email)

### Login flow (cross verification)

1. Client sends credentials to /login (JSON) or /token (OAuth2 form)
2. API fetches user row by email
3. API verifies plain password against stored hash using auth.verify_password
4. If valid, API generates JWT with subject = user email
5. API returns access_token and token_type

### Protected route verification flow

1. Client sends Bearer token to protected endpoint
2. get_current_user decodes JWT and extracts subject (email)
3. API fetches user from DB using extracted email
4. If token invalid or user missing, API returns 401
5. If valid, endpoint continues with the resolved current user

### Task ownership cross verification

For /tasks/{task_id}, update, and delete:

1. API queries task by both task_id and current_user.id
2. If no row matches both conditions, returns 404
3. This prevents one user from reading/updating/deleting another user's tasks

## 4) Line-by-line explanation

## main.py

Lines 1-7:

- Import FastAPI helpers, OAuth helpers, SQLAlchemy Session, local modules, and DB session/engine.

Line 8:

- Creates DB tables from SQLAlchemy models if they do not exist.

Line 9:

- Creates FastAPI app object shown in Swagger.

Line 10:

- Configures OAuth2 token reader. It tells docs/auth flow that token endpoint is /token.

Lines 11-16 (get_db):

- Opens DB session per request (SessionLocal)
- Yields session to route
- Always closes session in finally block

Lines 17-21 (authenticate_user):

- Reads user row by email
- Verifies password by comparing plain input against stored hash
- Returns user if valid, otherwise None

Lines 22-37 (get_current_user):

- Reads bearer token from request using oauth2_scheme
- Prepares 401 exception for invalid auth
- Decodes token and extracts subject email
- Fetches user by that email from DB
- Raises 401 if token invalid or user missing
- Returns user object when valid

Lines 38-43 (get_user_task):

- Returns task only when both conditions match:
  - task id equals route id
  - task user_id equals current user id

Lines 44-46 (/health):

- Basic uptime check endpoint.

Lines 47-57 (/signup):

- Validates request body as UserCreate
- Checks duplicate email
- Hashes password
- Creates new User object
- Stores user in DB (add, commit)
- Refreshes object and returns created user data

Lines 58-67 (/token):

- OAuth2 form-based login endpoint (username field carries email)
- Calls authenticate_user
- Returns 400 if invalid credentials
- Creates JWT token and returns it

Lines 70-76 (/login):

- JSON-based login endpoint for Swagger-friendly testing
- Reads email/password from JSON (UserLogin)
- Calls authenticate_user
- Returns JWT token if valid

Lines 79-81 (/me):

- Protected endpoint
- Depends on get_current_user
- Returns current user profile

Lines 82-97 (POST /tasks):

- Protected endpoint
- Creates task with current_user.id as owner
- Stores in DB and returns created task

Lines 98-103 (GET /tasks):

- Protected endpoint
- Returns all tasks filtered by current user id

Lines 104-113 (GET /tasks/{task_id}):

- Protected endpoint
- Uses get_user_task to enforce ownership
- Returns 404 if task not found for this user

Lines 114-130 (PUT /tasks/{task_id}):

- Protected endpoint
- Loads task only if owned by current user
- Applies only provided fields using model_dump(exclude_unset=True)
- Commits and returns updated row

Lines 131-141 (DELETE /tasks/{task_id}):

- Protected endpoint
- Loads task only if owned by current user
- Deletes and commits

Note about lines 142-158:

- These are recap comments and do not affect runtime behavior.

## auth.py

Lines 1-5:

- Imports env access, datetime utilities, JWT library, and passlib context.

Lines 7-9:

- Loads security configuration from environment (with defaults).

Line 11:

- Creates password hashing context using pbkdf2_sha256.

Lines 14-15 (hash_password):

- Hashes plain password before storage.

Lines 18-19 (verify_password):

- Verifies plain password against stored hash.

Lines 22-25 (create_access_token):

- Computes expiry time
- Builds JWT payload with:
  - sub: subject (email)
  - exp: expiration timestamp
- Encodes JWT using SECRET_KEY and ALGORITHM

Lines 28-33 (get_subject_from_token):

- Decodes token
- Returns subject email from payload
- Returns None on decode/signature/expiry error

## database.py

Line 1:

- Imports environment helper.

Lines 3-4:

- Imports SQLAlchemy engine/base/session helpers.

Line 8:

- Reads DATABASE_URL. Defaults to local PostgreSQL URL.

Line 10:

- Creates DB engine with pool_pre_ping to keep connections healthy.

Line 11:

- Creates session factory used by routes.

Line 13:

- Creates SQLAlchemy declarative Base for ORM models.

## models.py

Lines 1-4:

- Imports SQLAlchemy column/relationship helpers and Base.

Lines 7-13 (User model):

- **tablename** = users
- id: PK integer
- email: unique/non-null login identity
- hashed_password: non-null stored hash
- tasks relationship links one user to many tasks

Lines 16-25 (Task model):

- **tablename** = tasks
- id: PK integer
- title: non-null task title
- description: optional text
- status: non-null with default pending
- user_id: FK to users.id, non-null
- owner relationship links each task back to user

## schemas.py

Line 1:

- Imports Pydantic BaseModel and EmailStr validator.

Lines 4-6 (UserCreate):

- Request model for signup.

Lines 9-11 (UserLogin):

- Request model for JSON login.

Lines 14-16 (Token):

- Response model for token endpoints.

Lines 19-24 (UserOut):

- Safe user response model
- from_attributes=True allows ORM object serialization

Lines 27-30 (TaskBase):

- Shared task fields.

Lines 33-34 (TaskCreate):

- Inherits TaskBase for create requests.

Lines 37-40 (TaskUpdate):

- Optional fields for partial updates.

Lines 43-48 (TaskOut):

- Task response with id and user_id
- from_attributes=True for ORM serialization

## 5) How data is stored in DB exactly

### User signup write path

- Route: POST /signup
- Code path:
  - main.py line 53 creates User(email, hashed_password)
  - main.py line 54 stages object in current transaction
  - main.py line 55 commits transaction (INSERT into users)
  - main.py line 56 refreshes object from DB
- Result in users table:
  - id auto-generated
  - email from request
  - hashed_password generated by passlib

### Task create write path

- Route: POST /tasks
- Code path:
  - main.py lines 88-93 build Task with user_id=current_user.id
  - main.py line 94 add
  - main.py line 95 commit (INSERT into tasks)
  - main.py line 96 refresh

## 6) How data is retrieved from DB exactly

### Read user by email

- authenticate_user: main.py line 18
- Query: users where email == input email
- Method: first() returns one row or None

### Read current user from token

- get_current_user:
  - token decoded in auth.py lines 28-31
  - email used in main.py line 34 query
  - first() returns user row for authenticated request

### Read tasks for current user

- list_tasks: main.py line 103
- Query condition: tasks.user_id == current_user.id
- Method: all() returns all matching rows

### Read one task with ownership check

- get_user_task: main.py lines 40-42
- Query conditions combined:
  - tasks.id == task_id
  - tasks.user_id == current_user.id
- Prevents cross-user data access

## 7) How cross verification works

### Credential cross verification

- Input password is never compared as plain text in DB
- Stored hashed_password is checked using verify_password
- Matching algorithm re-hashes input and verifies securely

### Token cross verification

- JWT signature verified using SECRET_KEY and ALGORITHM
- Token subject (email) must exist in DB
- If token is valid but user deleted, access is denied (401)

### Ownership cross verification

- Every task-specific route combines task id with user id
- If either does not match, treated as not found
- This blocks horizontal privilege escalation

## 8) Swagger testing sequence

1. POST /signup with new email and password
2. POST /login with same credentials
3. Copy access_token
4. Click Authorize in Swagger and paste token as Bearer token
5. Test GET /me
6. Test POST /tasks and GET /tasks

## 9) Suggested security improvements (next step)

- Add minimum password rules in schemas.py (length and complexity)
- Move SECRET_KEY to environment only (no insecure default in production)
- Add rate limit on login endpoint
- Add database migration tool (Alembic) instead of create_all in startup

# FastAPI CRUD with Database - Detailed Line-by-Line Guide

This document explains exactly how CRUD works in this project, how FastAPI connects to PostgreSQL through SQLAlchemy, and why each line exists.

Files covered:

- main.py
- database.py
- models.py
- schemas.py
- auth.py

---

## 1) Big Picture: Request to Database and Back

For every API request, the flow is:

1. FastAPI receives HTTP request.
2. FastAPI validates input using Pydantic schemas.
3. FastAPI resolves dependencies (database session, current user, token parsing).
4. Route function executes SQLAlchemy ORM query/insert/update/delete.
5. SQLAlchemy sends SQL to PostgreSQL.
6. Route returns ORM object.
7. FastAPI serializes output using response_model schema.

The most important design rule in this project:

- A task always belongs to one user.
- Every task read/update/delete query includes both task id and current user id.

That single rule prevents one user from accessing another user's tasks.

---

## 2) database.py (DB Engine, Session, Base)

Code:

```python
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/taskdb")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
```

Line-by-line:

1. `import os`

- Why: reads environment variables.
- Necessity: DB URL should be configurable by environment (dev/staging/prod).

2. `from sqlalchemy import create_engine`

- Why: `engine` is SQLAlchemy's core connection manager.
- Necessity: without engine, no DB connection.

3. `from sqlalchemy.orm import declarative_base, sessionmaker`

- `declarative_base`: base class for ORM models (`User`, `Task`).
- `sessionmaker`: factory to create per-request sessions.

4. `DATABASE_URL = os.getenv(...)`

- `os.getenv(key, default)` means:
  - Use environment value if present.
  - Else fallback to local default.
- Necessity: keeps code portable.

5. `engine = create_engine(DATABASE_URL, pool_pre_ping=True)`

- `create_engine`: builds engine from URL.
- `pool_pre_ping=True`: checks stale pooled connections before use.
- Necessity: prevents broken idle connections from crashing first query.

6. `SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)`

- `autocommit=False`: manual commits only (safe transaction control).
- `autoflush=False`: do not auto-push pending changes before every query.
- `bind=engine`: sessions use this engine.
- Necessity: controlled transaction boundaries and predictable behavior.

7. `Base = declarative_base()`

- Why: models inherit from `Base` so SQLAlchemy can collect table metadata.
- Necessity: `Base.metadata.create_all(...)` uses this metadata.

---

## 3) models.py (Table Structure)

Code:

```python
from sqlalchemy import Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    tasks = relationship("Task", back_populates="owner", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="pending")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    owner = relationship("User", back_populates="tasks")
```

Line-by-line and necessity:

1. SQLAlchemy column imports define SQL column types and constraints.
2. `relationship` defines ORM-level links between tables.
3. `from database import Base` ties model classes to shared metadata.

User model: 4. `class User(Base):` ORM class mapped to SQL table. 5. `__tablename__ = "users"` exact DB table name. 6. `id = Column(Integer, primary_key=True, index=True)`

- Primary key unique id.
- Indexed for faster lookup.

7. `email = Column(String, unique=True, index=True, nullable=False)`

- Login identity.
- `unique=True` avoids duplicate accounts.
- `nullable=False` enforces mandatory email.

8. `hashed_password = Column(String, nullable=False)`

- Stores hash, never plain password.

9. `tasks = relationship(...)`

- One user -> many tasks.
- `back_populates="owner"` two-way sync with `Task.owner`.
- `cascade="all, delete-orphan"`: deleting user deletes owned tasks.

Task model: 10. `class Task(Base):` mapped task table class. 11. `__tablename__ = "tasks"` table name. 12. `id`: primary key. 13. `title`: required task title. 14. `description`: optional longer text. 15. `status`: required, default `pending`. 16. `user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)`

- Foreign key links each task to one user.
- Non-null means every task must have an owner.

17. `owner = relationship("User", back_populates="tasks")`

- reverse direction of relation.

---

## 4) schemas.py (Validation and API Contracts)

Code:

```python
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str


class UserOut(BaseModel):
    id: int
    email: EmailStr

    class Config:
        from_attributes = True


class TaskBase(BaseModel):
    title: str
    description: str | None = None
    status: str = "pending"


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: str | None = None


class TaskOut(TaskBase):
    id: int
    user_id: int

    class Config:
        from_attributes = True
```

How this works:

1. Pydantic models validate incoming body and shape outgoing responses.
2. `EmailStr` ensures properly formatted email.
3. `UserCreate` is signup input.
4. `UserLogin` is JSON login input.
5. `Token` is token response contract.
6. `UserOut` excludes sensitive `hashed_password`.
7. `from_attributes = True` allows converting ORM object -> API response.
8. `TaskBase` shared fields reduce duplication.
9. `TaskCreate(TaskBase)` inherits all required create fields.
10. `TaskUpdate` has optional fields so partial update is possible.
11. `TaskOut` includes DB-generated id and owner user id.

Necessity:

- Without schemas, request validation and response consistency become weak.
- Security: response schema blocks accidental password leakage.

---

## 5) auth.py (Password and JWT)

Code:

```python
import os
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

SECRET_KEY = os.getenv("SECRET_KEY", "change-this-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_subject_from_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None
```

Line-by-line purpose:

1. Security settings loaded from environment.
2. `CryptContext` centralizes hashing algorithm.
3. `hash_password` produces one-way hash.
4. `verify_password` validates login input against stored hash.
5. `create_access_token`:

- creates UTC expiration
- builds payload
- signs token with secret and algorithm

6. `get_subject_from_token`:

- validates signature and expiration
- extracts `sub` claim (email)
- returns `None` for invalid/expired token

Necessity:

- Password hashing prevents credential exposure if DB leaks.
- JWT makes stateless authentication possible.

---

## 6) main.py Deep Explanation (Core CRUD + DB Wiring)

Current code also contains a broken/incomplete `update_task` block and a commented correct version. This section explains intended CRUD behavior and the active parts.

### 6.1 Imports and app setup

```python
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
import auth
import models
import schemas
from database import SessionLocal, engine
models.Base.metadata.create_all(bind=engine)
app = FastAPI(title="Task Manager Auth API")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")
```

Word-by-word details of key lines:

- `Depends`:
  - FastAPI dependency injection marker.
  - Tells FastAPI to execute another callable and pass result.

- `HTTPException`:
  - Structured error with status code + message.

- `status`:
  - Named constants like `status.HTTP_201_CREATED`.

- `Session`:
  - SQLAlchemy ORM session type annotation.

- `models.Base.metadata.create_all(bind=engine)`:
  - `models.Base.metadata`: all table definitions from models.
  - `create_all`: create missing tables.
  - `bind=engine`: execute against configured database.

- `app = FastAPI(...)`:
  - Creates ASGI application object.
  - `title` appears in OpenAPI docs.

- `oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")`:
  - Reads bearer token from Authorization header.
  - `tokenUrl` tells Swagger where token is issued.

### 6.2 Database dependency

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

Line-by-line:

1. `def get_db():` dependency function.
2. `db = SessionLocal()` opens one DB session.
3. `try:` ensures cleanup safety.
4. `yield db` gives session to route handler.
5. `finally:` runs whether request succeeds or fails.
6. `db.close()` returns connection to pool.

Necessity:

- Prevents connection leak.
- Makes each request use a clean scoped session.

### 6.3 Shared auth helper

```python
def authenticate_user(email: str, password: str, db: Session) -> models.User | None:
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user or not auth.verify_password(password, user.hashed_password):
        return None
    return user
```

Line-by-line:

1. function takes email/password and DB session.
2. query user by email.
3. verify both conditions:

- user exists
- password is correct for stored hash

4. return `None` if invalid.
5. return `user` object if valid.

Why needed:

- avoids duplicate login logic in `/token` and `/login`.

### 6.4 Current user dependency

```python
def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> models.User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    email = auth.get_subject_from_token(token)
    if not email:
        raise credentials_exception
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        raise credentials_exception
    return user
```

How each piece works:

1. `token: str = Depends(oauth2_scheme)`:

- extract bearer token from header.

2. `db: Session = Depends(get_db)`:

- inject request DB session.

3. prebuild reusable 401 exception.
4. decode token and read email subject.
5. no email means invalid token -> raise 401.
6. query DB for that email.
7. missing user also -> 401.
8. return full user object for route use.

Necessity:

- central place for authentication enforcement.
- any protected route can depend on this function.

### 6.5 User-owned task loader

```python
def get_user_task(task_id: int, user_id: int, db: Session) -> models.Task | None:
    return (
        db.query(models.Task)
        .filter(models.Task.id == task_id, models.Task.user_id == user_id)
        .first()
    )
```

Line-by-line:

1. accept task id, user id, DB session.
2. query tasks table.
3. filter by BOTH id and owner id.
4. return first match or None.

Necessity:

- this is the ownership guard that enforces per-user isolation.

---

## 7) CRUD Endpoints with DB Operations

### 7.1 Create User (Signup)

```python
@app.post("/signup", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
def signup(user: schemas.UserCreate, db: Session = Depends(get_db)) -> schemas.UserOut:
    existing_user = db.query(models.User).filter(models.User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = models.User(email=user.email, hashed_password=auth.hash_password(user.password))
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user
```

DB actions:

1. SELECT user by email.
2. if exists -> reject.
3. build ORM user object with hashed password.
4. `db.add` stage INSERT.
5. `db.commit` write transaction to DB.
6. `db.refresh` reload generated columns (like id).
7. return safe response schema (`UserOut`).

Why `commit` then `refresh`:

- Commit persists row.
- Refresh synchronizes ORM object with DB state.

### 7.2 Read Current User

```python
@app.get("/me", response_model=schemas.UserOut)
def read_current_user(current_user: models.User = Depends(get_current_user)) -> schemas.UserOut:
    return current_user
```

DB behavior:

- DB read already happened inside `get_current_user`.
- endpoint simply returns resolved user.

### 7.3 Create Task

```python
@app.post("/tasks", response_model=schemas.TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    task: schemas.TaskCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
) -> schemas.TaskOut:
    new_task = models.Task(
        title=task.title,
        description=task.description,
        status=task.status,
        user_id=current_user.id,
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task
```

DB actions:

1. receive validated task body.
2. create task object and inject owner id from token user.
3. stage insert.
4. commit transaction.
5. refresh to get id.
6. return task.

Necessity of `user_id=current_user.id`:

- prevents client from forging owner id.

### 7.4 Read All Tasks for Logged-In User

```python
@app.get("/tasks", response_model=list[schemas.TaskOut])
def list_tasks(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
) -> list[schemas.TaskOut]:
    return db.query(models.Task).filter(models.Task.user_id == current_user.id).all()
```

DB action:

- SELECT tasks WHERE user_id = current user.

Why this filter is mandatory:

- without it, all users' tasks could leak.

### 7.5 Read Single Task by ID

```python
@app.get("/tasks/{task_id}", response_model=schemas.TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
) -> schemas.TaskOut:
    task = get_user_task(task_id, current_user.id, db)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task
```

DB action:

- SELECT with both task id and user id via helper.

Why 404 and not 403:

- common pattern to avoid revealing existence of another user's record.

### 7.6 Update Task (Intended Logic)

In current file, active `update_task` function is syntactically broken/incomplete, but a correct version is commented below it.

Intended update logic:

```python
# @app.put("/tasks/{task_id}", response_model=schemas.TaskOut)
# def update_task(
#     task_id: int,
#     task_data: schemas.TaskUpdate,
#     db: Session = Depends(get_db),
#     current_user: models.User = Depends(get_current_user),
# ) -> schemas.TaskOut:
#     task = get_user_task(task_id, current_user.id, db)
#     if not task:
#         raise HTTPException(status_code=404, detail="Task not found")
#
#     updates = task_data.model_dump(exclude_unset=True)
#     for field, value in updates.items():
#         setattr(task, field, value)
#     db.commit()
#     db.refresh(task)
#     return task
```

How it works:

1. load task only if owned by current user.
2. if not found -> 404.
3. `model_dump(exclude_unset=True)` picks only provided fields.
4. loop applies partial changes.
5. commit writes UPDATE SQL.
6. refresh returns latest object.

Necessity of `exclude_unset=True`:

- avoids replacing omitted fields with null/default by mistake.

### 7.7 Delete Task

```python
@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
) -> None:
    task = get_user_task(task_id, current_user.id, db)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
```

DB actions:

1. ownership-checked lookup.
2. if none -> 404.
3. mark object for deletion.
4. commit executes DELETE.
5. return 204 (no body).

---

## 8) Transaction and Session Lifecycle Details

For a write endpoint (create/update/delete):

1. session opened by `get_db`.
2. ORM objects added/modified/deleted in session identity map.
3. `commit()` ends transaction and persists SQL operations.
4. `refresh()` optionally re-reads row values.
5. session closed in `finally`.

For read endpoint:

1. session opened.
2. query executed.
3. Python objects returned.
4. session closed.

If exception happens before commit:

- transaction is not committed.
- changes are not persisted.

---

## 9) Why FastAPI Dependencies Are Critical Here

Dependency graph example for protected task route:

1. route needs `current_user`.
2. `current_user` depends on `oauth2_scheme` and `get_db`.
3. route also separately asks for `db`.
4. FastAPI resolves and caches dependencies per request.

Benefits:

- less duplicated code.
- standardized auth checks.
- centralized DB session lifecycle.

---

## 10) Common Pitfalls and Why This Code Avoids Them

1. Storing plain passwords.

- avoided via hashing in signup.

2. Trusting user-sent owner id.

- avoided by using token-derived `current_user.id`.

3. Task enumeration across users.

- avoided by filtering on both task id and user id.

4. Session leaks.

- avoided by `try/finally` close in `get_db`.

5. Returning secret fields.

- avoided by response models (`UserOut`, `TaskOut`).

---

## 11) Practical Mapping of CRUD to SQL

Create task roughly maps to:

- `INSERT INTO tasks (title, description, status, user_id) VALUES (...)`

Read tasks maps to:

- `SELECT * FROM tasks WHERE user_id = :current_user_id`

Read one task maps to:

- `SELECT * FROM tasks WHERE id = :task_id AND user_id = :current_user_id LIMIT 1`

Update task maps to:

- `UPDATE tasks SET ... WHERE id = :task_id AND user_id = :current_user_id`

Delete task maps to:

- `DELETE FROM tasks WHERE id = :task_id AND user_id = :current_user_id`

SQLAlchemy builds these SQL statements from ORM expressions.

---

## 12) Word-by-Word Breakdown of One Critical Signature

Example:

```python
def create_task(
    task: schemas.TaskCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
) -> schemas.TaskOut:
```

Each token purpose:

- `def`: defines function.
- `create_task`: function name used by route handler.
- `task`: parameter variable containing request body.
- `:` after `task`: type annotation separator.
- `schemas.TaskCreate`: expected validated input type.
- `db`: DB session parameter.
- `Session`: SQLAlchemy session type.
- `=` with `Depends(get_db)`: tell FastAPI to inject DB session.
- `current_user`: authenticated user object.
- `models.User`: expected ORM type.
- `Depends(get_current_user)`: enforce authentication and inject user.
- `-> schemas.TaskOut`: expected return/response shape.

Why this style matters:

- Better editor/type support.
- Self-documenting API contracts.
- Explicit dependency wiring.

---

## 13) Important Note About Your Current main.py

Your file currently has an incomplete active `update_task` declaration with typing/spelling issues, and the working implementation is commented out.

Effect:

- app startup can fail due to syntax error before routes load.

If you want, I can fix that section next and keep behavior exactly aligned with the documented intended CRUD update flow.

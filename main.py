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
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
def authenticate_user(email: str, password: str, db: Session) -> models.User | None:
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user or not auth.verify_password(password, user.hashed_password):
        return None
    return user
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
def get_user_task(task_id: int, user_id: int, db: Session) -> models.Task | None:
    return (
        db.query(models.Task)
        .filter(models.Task.id == task_id, models.Task.user_id == user_id)
        .first()
    )
@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}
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
@app.post("/token", response_model=schemas.Token)
def token_login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> schemas.Token:
    db_user = authenticate_user(form_data.username, form_data.password, db)
    if not db_user:
        raise HTTPException(status_code=400, detail="Invalid credentials")
    token = auth.create_access_token(db_user.email)
    return {"access_token": token, "token_type": "bearer"}


@app.post("/login", response_model=schemas.Token)
def login(user: schemas.UserLogin, db: Session = Depends(get_db)) -> schemas.Token:
    db_user = authenticate_user(user.email, user.password, db)
    if not db_user:
        raise HTTPException(status_code=400, detail="Invalid credentials")
    token = auth.create_access_token(db_user.email)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/me", response_model=schemas.UserOut)
def read_current_user(current_user: models.User = Depends(get_current_user)) -> schemas.UserOut:
    return current_user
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
@app.get("/tasks", response_model=list[schemas.TaskOut])
def list_tasks(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
) -> list[schemas.TaskOut]:
    return db.query(models.Task).filter(models.Task.user_id == current_user.id).all()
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
@app.put("/tasks/{task_id}",response_model=schemas.TaskOut)
def update_task(
    task_id:int,
    task_data:schemas.TaskUpdate,
    db.seesion =Depends(get_db),
    current_user:models.User = Depends(get_curren
)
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

#     updates = task_data.model_dump(exclude_unset=True)
#     for field, value in updates.items():
#         setattr(task, field, value)
#     db.commit()
#     db.refresh(task)
#     return task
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
# ------------------------------------------------------------
# File recap (memory notes)
# This is the FastAPI entry point where routes and dependencies are wired.
# Request flow summary:
# 1) App starts -> creates tables from models via Base.metadata.create_all.
# 2) /signup -> validates input -> checks existing user -> hashes password
#    -> stores user in DB.
# 3) /token -> verifies credentials -> returns JWT bearer token.
# 4) /me -> reads bearer token -> finds user from token subject -> returns
#    current logged-in user.
# 5) /tasks CRUD -> requires JWT and always filters by current user id.
# Key helpers:
# - get_db: opens/closes DB session per request
# - authenticate_user: reusable email/password check
# - get_current_user: shared protection logic for secured routes
# - get_user_task: ensures users can only access their own tasks
# ------------------------------------------------------------

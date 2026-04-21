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


# ------------------------------------------------------------
# File recap (memory notes)
# This file defines request/response validation models for FastAPI.
# - UserCreate: input for signup (email + password)
# - Token: output for login/token endpoint (JWT + token type)
# - UserOut: safe user response (id + email, no password)
# - TaskCreate/TaskUpdate/TaskOut: task CRUD request-response models
# Flow: incoming JSON/form data is validated by these schemas before route
# logic runs, and response_model ensures consistent API output.
# ------------------------------------------------------------

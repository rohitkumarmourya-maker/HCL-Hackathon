
import os

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from repository_routes import router as repository_router
from chat_routes import router as chat_router
from evaluation_routes import router as evaluation_router
from pydantic import BaseModel, EmailStr, Field

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import Base, engine, get_db
from models import User

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)


# Automatically create database tables
Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="CodeSense API",
    description="Multimodal Agentic RAG Software Engineering Assistant",
    version="1.0.0"
)


# Allow frontend and backend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        os.getenv("FRONTEND_URL", "http://localhost:3000")
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Registration input validation
class RegisterRequest(BaseModel):

    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


# Login input validation
class LoginRequest(BaseModel):

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


# Check whether the backend is running
@app.get("/")
def home():

    return {"message": "CodeSense backend is running"}


# Register a new user
@app.post("/api/auth/register", status_code=201)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
):

    email = data.email.lower().strip()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    if len(data.name.strip()) < 2:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid name"
        )

    user = User(
        name=data.name.strip(),
        email=email,
        hashed_password=hash_password(data.password)
    )

    db.add(user)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    return {"message": "Registration successful"}


# Login and generate JWT
@app.post("/api/auth/login")
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.email == data.email.lower().strip()
    ).first()

    if not user or not verify_password(
        data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }


# Protected API to verify logged-in user
@app.get("/api/auth/me")
def get_profile(
    current_user: User = Depends(get_current_user)
):

    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email
    }


app.include_router(repository_router)
app.include_router(chat_router)
app.include_router(evaluation_router)
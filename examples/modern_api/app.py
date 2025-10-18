#!/usr/bin/env python3
"""
Modern Python 3 FastAPI application for user management.
Uses type hints, async/await, and modern Python features.
"""

from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr


class User(BaseModel):
    """User model with validation."""
    id: int
    name: str
    email: EmailStr


class UserCreate(BaseModel):
    """Model for creating a user."""
    name: str
    email: EmailStr


class UserUpdate(BaseModel):
    """Model for updating a user."""
    name: Optional[str] = None
    email: Optional[EmailStr] = None


class UserDatabase:
    """Simple in-memory user database."""

    def __init__(self):
        self.users: dict[int, User] = {
            1: User(id=1, name="Alice Smith", email="alice@example.com"),
            2: User(id=2, name="Bob Jones", email="bob@example.com"),
        }
        self.next_id = 3

    def get_all_users(self) -> List[User]:
        """Returns all users."""
        return list(self.users.values())

    def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        return self.users.get(user_id)

    def create_user(self, user_data: UserCreate) -> User:
        """Create a new user."""
        user = User(
            id=self.next_id,
            name=user_data.name,
            email=user_data.email
        )
        self.users[self.next_id] = user
        self.next_id += 1
        return user

    def update_user(self, user_id: int, user_data: UserUpdate) -> Optional[User]:
        """Update existing user."""
        if user_id not in self.users:
            return None

        user = self.users[user_id]
        if user_data.name is not None:
            user.name = user_data.name
        if user_data.email is not None:
            user.email = user_data.email

        return user

    def delete_user(self, user_id: int) -> bool:
        """Delete user by ID."""
        if user_id in self.users:
            del self.users[user_id]
            return True
        return False


# Initialize FastAPI app and database
app = FastAPI(title="User API", version="2.0.0")
db = UserDatabase()


@app.get("/users", response_model=dict[str, List[User]])
async def get_users():
    """Get all users."""
    return {"users": db.get_all_users()}


@app.get("/users/{user_id}", response_model=User)
async def get_user(user_id: int):
    """Get a specific user by ID."""
    user = db.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/users", response_model=User, status_code=201)
async def create_user(user_data: UserCreate):
    """Create a new user."""
    return db.create_user(user_data)


@app.put("/users/{user_id}", response_model=User)
async def update_user(user_id: int, user_data: UserUpdate):
    """Update an existing user."""
    user = db.update_user(user_id, user_data)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.delete("/users/{user_id}")
async def delete_user(user_id: int):
    """Delete a user."""
    if not db.delete_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted successfully"}


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "version": "2.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)

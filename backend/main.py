from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
import sqlite3
from passlib.hash import bcrypt
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional

# ====================
# App Setup
# ====================
app = FastAPI()

SECRET_KEY = "supersecretkey"   # Change this to a random long string
ALGORITHM = "HS256"

# ====================
# Database Setup
# ====================
def init_db():
    conn = sqlite3.connect("rice_disease.db")
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE,
            password TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Predictions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            image_name TEXT,
            disease_name TEXT,
            confidence REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    conn.commit()
    conn.close()

init_db()

# ====================
# Schemas
# ====================
class User(BaseModel):
    email: str
    password: str

class Prediction(BaseModel):
    image_name: str
    disease_name: str
    confidence: float

# ====================
# Auth Helpers
# ====================
def create_token(user_id: int):
    token_data = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(hours=2)
    }
    return jwt.encode(token_data, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload.get("sub"))
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

# ====================
# Routes
# ====================

@app.get("/")
def root():
    return {"message": "Rice Disease Detection Backend is running 🚀"}

# User Registration
@app.post("/register")
def register(user: User):
    conn = sqlite3.connect("rice_disease.db")
    cursor = conn.cursor()
    hashed_pw = bcrypt.hash(user.password)
    try:
        cursor.execute("INSERT INTO users (email, password) VALUES (?, ?)", (user.email, hashed_pw))
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already registered")
    finally:
        conn.close()
    return {"status": "success", "msg": "User registered"}

# User Login
@app.post("/login")
def login(user: User):
    conn = sqlite3.connect("rice_disease.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, password FROM users WHERE email=?", (user.email,))
    result = cursor.fetchone()
    conn.close()

    if not result or not bcrypt.verify(user.password, result[1]):
        raise HTTPException(status_code=400, detail="Invalid credentials")

    user_id = result[0]
    token = create_token(user_id)
    return {"access_token": token, "token_type": "bearer", "user_id": user_id}

# Prediction Endpoint (Dummy Model for now)
@app.post("/predict")
def predict(user_id: int, file: UploadFile = File(...)):
    # ✅ TODO: Replace this part with real ML model later
    disease_name = "Leaf Blight"
    confidence = 0.94

    conn = sqlite3.connect("rice_disease.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO predictions (user_id, image_name, disease_name, confidence) VALUES (?, ?, ?, ?)",
        (user_id, file.filename, disease_name, confidence)
    )
    conn.commit()
    conn.close()

    return {
        "status": "success",
        "disease_name": disease_name,
        "confidence": confidence,
        "file": file.filename
    }

# Get Prediction History
@app.get("/history/{user_id}")
def get_history(user_id: int):
    conn = sqlite3.connect("rice_disease.db")
    cursor = conn.cursor()
    cursor.execute("SELECT image_name, disease_name, confidence, created_at FROM predictions WHERE user_id=?", (user_id,))
    rows = cursor.fetchall()
    conn.close()

    history = [
        {"image_name": r[0], "disease_name": r[1], "confidence": r[2], "created_at": r[3]}
        for r in rows
    ]
    return {"history": history}

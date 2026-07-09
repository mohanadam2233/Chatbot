import os
from pathlib import Path
from dotenv import load_dotenv

# Load variables from the .env file
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
CHROMA_DIR = BASE_DIR / "chroma_db"

# --- Core Settings---
COLLECTION_NAME = "semester_subject_materials"
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 4

# --- DeepSeek Configuration ---
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

class Config:
    # --- PostgreSQL Configuration ---
    # Default is set to a standard local connection string. 
    # Change the values in your .env file, not here!
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", 
        "postgresql://postgres:12345@localhost:5432/student_chatbot"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

# Expose these variables for easy import in other files (like db.py)
DATABASE_URL = Config.SQLALCHEMY_DATABASE_URI
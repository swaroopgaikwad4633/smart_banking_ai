# backend/config.py - .env file madhun secret settings vachnari file

import os
from dotenv import load_dotenv

# Step 1: Root folder madhli .env file ughad aani saglya values memory madhe load kar
load_dotenv()

# Step 2: Ek-ek value baher kadh (Python dictionary sarkha)
# Dusri value ("Apex Smart Bank", "localhost") hi backup/default value aste
APP_NAME = os.getenv("APP_NAME", "Apex Smart Bank")
APP_ENV = os.getenv("APP_ENV", "development")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "smart_banking_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# Step 3: Safety check - jar .env madhe password takaycha rahila asel tar lagech error de
if not DB_PASSWORD:
    raise ValueError("DB_PASSWORD is missing in .env file!")

# Step 4: Saglya details jodun PostgreSQL cha 1 purna address (URL) tayar kar
DATABASE_URL = f"postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
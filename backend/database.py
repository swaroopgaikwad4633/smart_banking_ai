# backend/database.py - FastAPI aani PostgreSQL la jodnari main reusable file

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from backend.config import DATABASE_URL

# Step 1: Main Database Engine (Pipeline) banav
# pool_pre_ping=True -> Query pathavnya aadhi check karta ki DB line chalu ahe ka (stability sathi)
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

# Step 2: Session Factory (Pratyek API request sathi navin DB session tayar karnara machine)
# autocommit=False -> Aapan swatah sangel tevach data save (commit) hoil (safe banking rule)
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Step 3: Reusable Dependency Function (Pudhe saglya APIs madhe haach vaparnar)
def get_db():
    db = SessionLocal()   # Navin DB session ughad
    try:
        yield db          # API la ha session vaprayla de
    finally:
        db.close()        # Kaam samplayavar (kinva error aala tari) session nakki band kar

# Step 4: Quick Health Check Function (PostgreSQL zinda ahe ka check karnyasathi)
def check_db_connection() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))  # DB la simple "Hello?" message pathav
        return True
    except Exception as error:
        print(f"Database connection error: {error}")
        return False
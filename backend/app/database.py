from sqlalchemy import create_engine, inspect, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from .config import settings

# For SQLite, check_same_thread=False allows multi-threaded requests
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_safe_migrations():
    """Safely add new columns to existing tables without dropping existing user, food, or scan data."""
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()

    migrations = {
        "users": {
            "role": "VARCHAR(20) DEFAULT 'user'",
            "account_status": "VARCHAR(20) DEFAULT 'active'",
            "last_login": "DATETIME",
        },
        "food_items": {
            "tamil_name": "VARCHAR(200) DEFAULT ''",
            "alternative_names": "TEXT DEFAULT '[]'",
            "regional_names": "TEXT DEFAULT '[]'",
            "region_origin": "VARCHAR(100) DEFAULT 'India'",
            "measurement_unit": "VARCHAR(50) DEFAULT 'g'",
            "is_verified": "BOOLEAN DEFAULT 1",
            "missing_nutrients_note": "VARCHAR(255) DEFAULT ''",
            "zinc_mg": "FLOAT",
            "vitamin_b_mg": "FLOAT",
            "vitamin_e_mg": "FLOAT",
            "vitamin_k_mcg": "FLOAT",
            "water_g": "FLOAT",
        },
        "scan_history": {
            "food_item_id": "INTEGER",
            "recognized_items_json": "TEXT DEFAULT '[]'",
            "scan_mode": "VARCHAR(30) DEFAULT 'upload'",
            "serving_size_label": "VARCHAR(100) DEFAULT '100g'",
            "sugar": "FLOAT DEFAULT 0.0",
            "saturated_fat": "FLOAT DEFAULT 0.0",
            "mufa": "FLOAT DEFAULT 0.0",
            "pufa": "FLOAT DEFAULT 0.0",
            "sodium_mg": "FLOAT DEFAULT 0.0",
            "is_corrected": "BOOLEAN DEFAULT 0",
            "scan_status": "VARCHAR(20) DEFAULT 'success'",
            "food_category": "VARCHAR(100) DEFAULT 'General'",
        },
    }

    with engine.begin() as conn:
        for table_name, columns in migrations.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_def in columns.items():
                if col_name not in existing_cols:
                    try:
                        conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))
                    except Exception as exc:
                        print(f"Migration notice ({table_name}.{col_name}): {exc}")

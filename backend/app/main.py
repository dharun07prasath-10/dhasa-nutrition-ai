from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .database import engine, Base, SessionLocal, run_safe_migrations
from .models import User, FoodItem, FoodAlias
from .seed_data import SEED_FOODS
from .global_foods import get_all_seed_foods, extract_aliases_for_food
from .auth import hash_password
from .routers import (
    auth,
    foods,
    recipes,
    scanner,
    recommendations,
    meal_planner,
    shopping_list,
    tracker,
    assistant,
    diet_charts,
    admin,
)

# Create tables and run safe schema migrations on existing DBs
Base.metadata.create_all(bind=engine)
run_safe_migrations()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="DHASA AI — Global Food Scanner, Nutrition Analysis, Diet Chart & Multilingual AI Assistant",
)

# Configure CORS cleanly for Vercel frontend + local development
raw_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
allow_all = "*" in raw_origins or not raw_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all else raw_origins,
    allow_credentials=not allow_all,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_db_seed():
    db = SessionLocal()
    try:
        # 1. Preserve default fitness demo user
        demo_user = db.query(User).filter(User.email == "user@aifitness.local").first()
        if not demo_user:
            demo_user = User(
                username="fitness_user",
                email="user@aifitness.local",
                hashed_password=hash_password("fitness123"),
                full_name="Fitness Champion",
                role="user",
                account_status="active",
                daily_calorie_target=2200.0,
                daily_protein_target=110.0,
                daily_budget_inr=180.0,
                dietary_preference="all",
                preferred_cuisine="South Indian & Tamil",
            )
            db.add(demo_user)
            db.commit()

        # 2. Ensure authorized admin account exists
        admin_email = settings.ADMIN_EMAIL.strip().lower()
        admin_user = db.query(User).filter(
            (User.email == admin_email) | (User.username == "dhasa_admin")
        ).first()
        if not admin_user:
            admin_user = User(
                username="dhasa_admin",
                email=admin_email,
                hashed_password=hash_password(settings.ADMIN_PASSWORD),
                full_name=settings.ADMIN_NAME,
                role="admin",
                account_status="active",
                daily_calorie_target=2200.0,
                daily_protein_target=110.0,
                daily_budget_inr=180.0,
                dietary_preference="all",
                preferred_cuisine="Global & South Indian",
            )
            db.add(admin_user)
            db.commit()
        else:
            admin_user.email = admin_email
            admin_user.hashed_password = hash_password(settings.ADMIN_PASSWORD)
            admin_user.full_name = settings.ADMIN_NAME
            admin_user.role = "admin"
            db.commit()

        # 3. Safely enrich existing 100 foods + insert new global foods without duplicates
        all_seed = get_all_seed_foods(SEED_FOODS)
        existing_by_name = {f.name.strip().lower(): f for f in db.query(FoodItem).all()}
        existing_alias_food_ids = {
            row[0] for row in db.query(FoodAlias.food_item_id).distinct().all()
        }

        for item in all_seed:
            key = item["name"].strip().lower()
            existing = existing_by_name.get(key)
            if existing:
                # Enrich missing multilingual/global metadata without overwriting user edits
                if not existing.tamil_name and item.get("tamil_name"):
                    existing.tamil_name = item["tamil_name"]
                if (not existing.alternative_names or existing.alternative_names == "[]") and item.get("alternative_names"):
                    existing.alternative_names = item["alternative_names"]
                if (not existing.regional_names or existing.regional_names == "[]") and item.get("regional_names"):
                    existing.regional_names = item["regional_names"]
                if (not existing.region_origin or existing.region_origin == "India") and item.get("region_origin"):
                    existing.region_origin = item["region_origin"]
                if not existing.image_url and item.get("image_url"):
                    existing.image_url = item["image_url"]
                if not existing.missing_nutrients_note and item.get("missing_nutrients_note"):
                    existing.missing_nutrients_note = item["missing_nutrients_note"]
                for col in ("zinc_mg", "vitamin_b_mg", "vitamin_e_mg", "vitamin_k_mcg", "water_g"):
                    if getattr(existing, col, None) is None and item.get(col) is not None:
                        setattr(existing, col, item[col])
                target_food = existing
            else:
                create_data = {k: v for k, v in item.items() if k != "id"}
                target_food = FoodItem(**create_data)
                db.add(target_food)
                db.flush()
                existing_by_name[key] = target_food

            if target_food.id not in existing_alias_food_ids:
                for alias_name, lang in extract_aliases_for_food(item):
                    db.add(FoodAlias(food_item_id=target_food.id, alias_name=alias_name, language=lang))
                existing_alias_food_ids.add(target_food.id)

        db.commit()
    finally:
        db.close()


# Include routers (all existing + upgraded)
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(foods.router, prefix=settings.API_V1_STR)
app.include_router(recipes.router, prefix=settings.API_V1_STR)
app.include_router(scanner.router, prefix=settings.API_V1_STR)
app.include_router(recommendations.router, prefix=settings.API_V1_STR)
app.include_router(meal_planner.router, prefix=settings.API_V1_STR)
app.include_router(shopping_list.router, prefix=settings.API_V1_STR)
app.include_router(tracker.router, prefix=settings.API_V1_STR)
app.include_router(assistant.router, prefix=settings.API_V1_STR)
app.include_router(diet_charts.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {
        "status": "online",
        "app_name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "endpoints": {
            "docs": "/docs",
            "health": "/api/health",
            "auth": "/api/auth",
            "foods": "/api/foods",
            "scanner": "/api/scanner",
            "assistant": "/api/assistant",
            "diet_charts": "/api/diet-charts",
            "recommendations": "/api/recommendations",
            "admin": "/api/admin",
        },
    }


@app.get("/api/health")
def health_check():
    db = SessionLocal()
    try:
        food_count = db.query(FoodItem).count()
        return {
            "status": "healthy",
            "database": "connected",
            "total_foods": food_count,
            "huggingface_configured": bool(settings.HUGGINGFACE_API_KEY),
            "vision_model": settings.HF_VISION_MODEL,
            "chat_model": settings.HF_CHAT_MODEL,
        }
    finally:
        db.close()

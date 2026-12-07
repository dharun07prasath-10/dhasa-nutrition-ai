import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(80), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), default="DHASA User")
    role = Column(String(20), default="user", nullable=False)  # user | admin
    account_status = Column(String(20), default="active", nullable=False)  # active | suspended
    last_login = Column(DateTime, nullable=True)

    # Nutrition & Budget Targets
    daily_calorie_target = Column(Float, default=2200.0)
    daily_protein_target = Column(Float, default=110.0)
    daily_carb_target = Column(Float, default=250.0)
    daily_fat_target = Column(Float, default=60.0)
    daily_fiber_target = Column(Float, default=32.0)
    daily_budget_inr = Column(Float, default=180.0)

    # Preferences
    dietary_preference = Column(String(50), default="all")
    preferred_cuisine = Column(String(100), default="South Indian & Tamil")
    allergies = Column(String(255), default="")
    cooking_equipment = Column(String(255), default="Stove, Pan, Pressure Cooker")
    available_cooking_time = Column(Integer, default=30)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    saved_recipes = relationship("SavedRecipe", back_populates="user", cascade="all, delete-orphan")
    meal_plans = relationship("MealPlan", back_populates="user", cascade="all, delete-orphan")
    shopping_items = relationship("ShoppingListItem", back_populates="user", cascade="all, delete-orphan")
    daily_logs = relationship("DailyLogItem", back_populates="user", cascade="all, delete-orphan")
    scan_history = relationship("ScanHistory", back_populates="user", cascade="all, delete-orphan")
    diet_charts = relationship("DietChart", back_populates="user", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, index=True)
    jti = Column(String(120), unique=True, index=True, nullable=False)
    revoked_at = Column(DateTime, default=datetime.datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)


class FoodItem(Base):
    __tablename__ = "food_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, index=True, nullable=False)
    tamil_name = Column(String(200), default="", index=True)
    alternative_names = Column(Text, default="[]")  # JSON list
    regional_names = Column(Text, default="[]")     # JSON list
    region_origin = Column(String(100), default="India", index=True)
    category = Column(String(100), index=True, nullable=False)
    is_recipe = Column(Boolean, default=False)

    # Weight and serving
    serving_size = Column(String(100), nullable=False)
    serving_weight_g = Column(Float, default=100.0)
    measurement_unit = Column(String(50), default="g")
    weight_status = Column(String(50), default="cooked")  # raw | cooked | fried | processed | dry
    dietary_type = Column(String(50), default="vegetarian")

    # Energy & Macronutrients (per serving)
    calories = Column(Float, default=0.0)
    protein = Column(Float, default=0.0)
    carbs = Column(Float, default=0.0)
    fats = Column(Float, default=0.0)
    fiber = Column(Float, default=0.0)
    sugar = Column(Float, default=0.0)
    added_sugar = Column(Float, default=0.0)

    # Fats breakdown (grams)
    mufa = Column(Float, default=0.0)
    pufa = Column(Float, default=0.0)
    omega3 = Column(Float, default=0.0)
    omega6 = Column(Float, default=0.0)
    saturated_fat = Column(Float, default=0.0)
    trans_fat = Column(Float, default=0.0)

    # Micronutrients & Water per serving (nullable fields indicate Data unavailable when None)
    cholesterol_mg = Column(Float, default=0.0)
    sodium_mg = Column(Float, default=0.0)
    potassium_mg = Column(Float, default=0.0)
    calcium_mg = Column(Float, default=0.0)
    iron_mg = Column(Float, default=0.0)
    magnesium_mg = Column(Float, default=0.0)
    zinc_mg = Column(Float, nullable=True)
    vitamin_a_mcg = Column(Float, default=0.0)
    vitamin_b_mg = Column(Float, nullable=True)
    vitamin_b12_mcg = Column(Float, default=0.0)
    vitamin_c_mg = Column(Float, default=0.0)
    vitamin_d_iu = Column(Float, default=0.0)
    vitamin_e_mg = Column(Float, nullable=True)
    vitamin_k_mcg = Column(Float, nullable=True)
    water_g = Column(Float, nullable=True)

    # Cost metrics in INR
    cost_per_serving_inr = Column(Float, default=0.0)
    cost_per_100g_inr = Column(Float, default=0.0)
    cost_per_10g_protein_inr = Column(Float, default=0.0)

    # Recipe specific fields
    prep_time_minutes = Column(Integer, default=10)
    cooking_time_minutes = Column(Integer, default=15)
    difficulty = Column(String(50), default="Easy")
    cuisine = Column(String(100), default="South Indian")

    # JSON encoded strings
    main_ingredients = Column(Text, default="[]")
    recipe_instructions = Column(Text, default="[]")
    budget_substitutions = Column(Text, default="[]")
    cooking_tips = Column(Text, default="")

    # Provenance and verified data sources
    nutrition_source = Column(String(150), default="ICMR-NIN Indian Food Composition Tables (IFCT 2017)")
    is_verified = Column(Boolean, default=True)
    missing_nutrients_note = Column(String(255), default="")
    confidence_score = Column(Float, default=0.95)
    image_url = Column(Text, default="")

    saved_by = relationship("SavedRecipe", back_populates="food_item", cascade="all, delete-orphan")
    aliases = relationship("FoodAlias", back_populates="food_item", cascade="all, delete-orphan")


class FoodAlias(Base):
    __tablename__ = "food_aliases"

    id = Column(Integer, primary_key=True, index=True)
    food_item_id = Column(Integer, ForeignKey("food_items.id", ondelete="CASCADE"), nullable=False, index=True)
    alias_name = Column(String(180), index=True, nullable=False)
    language = Column(String(30), default="en")

    food_item = relationship("FoodItem", back_populates="aliases")


class SavedRecipe(Base):
    __tablename__ = "saved_recipes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    food_item_id = Column(Integer, ForeignKey("food_items.id"), nullable=False)
    notes = Column(Text, default="")
    saved_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="saved_recipes")
    food_item = relationship("FoodItem", back_populates="saved_by")


class MealPlan(Base):
    __tablename__ = "meal_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(150), default="Personalized Budget 7-Day Plan")
    target_calories = Column(Float, default=2000.0)
    target_protein = Column(Float, default=100.0)
    daily_budget_inr = Column(Float, default=180.0)
    plan_json = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="meal_plans")


class DietChart(Base):
    __tablename__ = "diet_charts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(180), default="Balanced Daily Diet Chart")
    dietary_preference = Column(String(50), default="all")
    region_style = Column(String(100), default="South Indian & Tamil")
    budget_tier = Column(String(50), default="affordable")
    target_calories = Column(Float, default=2000.0)
    target_protein = Column(Float, default=90.0)
    chart_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="diet_charts")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    session_id = Column(String(80), default="default", index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    language_detected = Column(String(30), default="en")
    referenced_foods_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="chat_messages")


class ShoppingListItem(Base):
    __tablename__ = "shopping_list_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    item_name = Column(String(150), nullable=False)
    quantity = Column(String(100), default="100g")
    estimated_cost_inr = Column(Float, default=0.0)
    category = Column(String(100), default="General")
    is_checked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="shopping_items")


class DailyLogItem(Base):
    __tablename__ = "daily_log_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    log_date = Column(String(20), index=True, nullable=False)
    meal_type = Column(String(50), nullable=False)
    food_name = Column(String(150), nullable=False)
    serving_amount = Column(Float, default=1.0)
    serving_unit = Column(String(50), default="serving")

    calories = Column(Float, default=0.0)
    protein = Column(Float, default=0.0)
    carbs = Column(Float, default=0.0)
    fats = Column(Float, default=0.0)
    fiber = Column(Float, default=0.0)
    sugar = Column(Float, default=0.0)
    sodium_mg = Column(Float, default=0.0)
    saturated_fat = Column(Float, default=0.0)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="daily_logs")


class DailyWaterLog(Base):
    __tablename__ = "daily_water_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    log_date = Column(String(20), index=True, nullable=False)
    glasses = Column(Integer, default=0)
    ml = Column(Integer, default=0)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow)


class ScanHistory(Base):
    __tablename__ = "scan_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    food_item_id = Column(Integer, nullable=True)
    identified_food = Column(String(150), nullable=False)
    food_category = Column(String(100), default="General")
    confidence = Column(Float, default=0.90)
    portion_weight_g = Column(Float, default=100.0)
    serving_size_label = Column(String(100), default="100g")
    scan_mode = Column(String(30), default="upload")
    scan_status = Column(String(20), default="success")  # success | uncertain | failed
    recognized_items_json = Column(Text, default="[]")
    is_corrected = Column(Boolean, default=False)

    calories = Column(Float, default=0.0)
    protein = Column(Float, default=0.0)
    carbs = Column(Float, default=0.0)
    fats = Column(Float, default=0.0)
    fiber = Column(Float, default=0.0)
    sugar = Column(Float, default=0.0)
    saturated_fat = Column(Float, default=0.0)
    mufa = Column(Float, default=0.0)
    pufa = Column(Float, default=0.0)
    sodium_mg = Column(Float, default=0.0)

    uncertainty_note = Column(Text, default="Estimated from standard portion reference.")
    scanned_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    user = relationship("User", back_populates="scan_history")

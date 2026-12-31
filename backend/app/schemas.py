from typing import List, Optional, Any, Dict
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime


# ==================== AUTH & USER ====================
class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=72)
    username: Optional[str] = None
    daily_calorie_target: Optional[float] = 2200.0
    daily_protein_target: Optional[float] = 110.0
    daily_budget_inr: Optional[float] = 180.0
    dietary_preference: Optional[str] = "all"
    preferred_cuisine: Optional[str] = "South Indian & Tamil"


class UserLogin(BaseModel):
    email: Optional[str] = None
    username: Optional[str] = None
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    daily_calorie_target: Optional[float] = None
    daily_protein_target: Optional[float] = None
    daily_carb_target: Optional[float] = None
    daily_fat_target: Optional[float] = None
    daily_fiber_target: Optional[float] = None
    daily_budget_inr: Optional[float] = None
    dietary_preference: Optional[str] = None
    preferred_cuisine: Optional[str] = None
    allergies: Optional[str] = None
    cooking_equipment: Optional[str] = None
    available_cooking_time: Optional[int] = None


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: str = "user"
    account_status: str = "active"
    created_at: Optional[datetime] = None
    last_login: Optional[datetime] = None
    daily_calorie_target: float
    daily_protein_target: float
    daily_carb_target: float
    daily_fat_target: float
    daily_fiber_target: float
    daily_budget_inr: float
    dietary_preference: str
    preferred_cuisine: str
    allergies: str
    cooking_equipment: str
    available_cooking_time: int

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserOut


class AdminUserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: str
    account_status: str
    created_at: Optional[datetime] = None
    last_login: Optional[datetime] = None
    dietary_preference: str
    preferred_cuisine: str
    scan_count: int = 0
    diet_chart_count: int = 0


class AdminUserUpdate(BaseModel):
    account_status: Optional[str] = None  # active | suspended
    role: Optional[str] = None            # user | admin
    full_name: Optional[str] = None


# ==================== FOOD & RECIPE ====================
class FoodItemOut(BaseModel):
    id: int
    name: str
    tamil_name: str = ""
    alternative_names: str = "[]"
    regional_names: str = "[]"
    region_origin: str = "India"
    category: str
    is_recipe: bool
    serving_size: str
    serving_weight_g: float
    measurement_unit: str = "g"
    weight_status: str
    dietary_type: str
    calories: float
    protein: float
    carbs: float
    fats: float
    fiber: float
    sugar: float
    added_sugar: float
    mufa: float
    pufa: float
    omega3: float
    omega6: float
    saturated_fat: float
    trans_fat: float
    cholesterol_mg: float
    sodium_mg: float
    potassium_mg: float
    calcium_mg: float
    iron_mg: float
    magnesium_mg: float
    zinc_mg: Optional[float] = None
    vitamin_a_mcg: float
    vitamin_b_mg: Optional[float] = None
    vitamin_b12_mcg: float
    vitamin_c_mg: float
    vitamin_d_iu: float
    vitamin_e_mg: Optional[float] = None
    vitamin_k_mcg: Optional[float] = None
    water_g: Optional[float] = None
    cost_per_serving_inr: float
    cost_per_100g_inr: float
    cost_per_10g_protein_inr: float
    prep_time_minutes: int
    cooking_time_minutes: int
    difficulty: str
    cuisine: str
    main_ingredients: str
    recipe_instructions: str
    budget_substitutions: str
    cooking_tips: str
    nutrition_source: str
    is_verified: bool = True
    missing_nutrients_note: str = ""
    confidence_score: float
    image_url: str

    class Config:
        from_attributes = True


class FoodItemCreate(BaseModel):
    name: str
    tamil_name: Optional[str] = ""
    alternative_names: Optional[List[str]] = []
    regional_names: Optional[List[str]] = []
    region_origin: Optional[str] = "Global"
    category: str = "Other international cuisines"
    is_recipe: bool = False
    serving_size: str = "100g"
    serving_weight_g: float = 100.0
    measurement_unit: str = "g"
    weight_status: str = "cooked"
    dietary_type: str = "vegetarian"
    calories: float = 0.0
    protein: float = 0.0
    carbs: float = 0.0
    fats: float = 0.0
    fiber: float = 0.0
    sugar: float = 0.0
    added_sugar: float = 0.0
    mufa: float = 0.0
    pufa: float = 0.0
    omega3: float = 0.0
    omega6: float = 0.0
    saturated_fat: float = 0.0
    trans_fat: float = 0.0
    cholesterol_mg: float = 0.0
    sodium_mg: float = 0.0
    potassium_mg: float = 0.0
    calcium_mg: float = 0.0
    iron_mg: float = 0.0
    magnesium_mg: float = 0.0
    zinc_mg: Optional[float] = None
    vitamin_a_mcg: float = 0.0
    vitamin_b_mg: Optional[float] = None
    vitamin_b12_mcg: float = 0.0
    vitamin_c_mg: float = 0.0
    vitamin_d_iu: float = 0.0
    vitamin_e_mg: Optional[float] = None
    vitamin_k_mcg: Optional[float] = None
    water_g: Optional[float] = None
    cost_per_serving_inr: float = 20.0
    cuisine: str = "Global"
    nutrition_source: str = "USDA FoodData Central"
    is_verified: bool = True
    missing_nutrients_note: Optional[str] = ""
    image_url: Optional[str] = ""
    cooking_tips: Optional[str] = ""


class FoodItemUpdate(BaseModel):
    name: Optional[str] = None
    tamil_name: Optional[str] = None
    alternative_names: Optional[List[str]] = None
    regional_names: Optional[List[str]] = None
    region_origin: Optional[str] = None
    category: Optional[str] = None
    serving_size: Optional[str] = None
    serving_weight_g: Optional[float] = None
    measurement_unit: Optional[str] = None
    weight_status: Optional[str] = None
    dietary_type: Optional[str] = None
    calories: Optional[float] = None
    protein: Optional[float] = None
    carbs: Optional[float] = None
    fats: Optional[float] = None
    fiber: Optional[float] = None
    sugar: Optional[float] = None
    mufa: Optional[float] = None
    pufa: Optional[float] = None
    saturated_fat: Optional[float] = None
    trans_fat: Optional[float] = None
    cholesterol_mg: Optional[float] = None
    sodium_mg: Optional[float] = None
    potassium_mg: Optional[float] = None
    calcium_mg: Optional[float] = None
    iron_mg: Optional[float] = None
    magnesium_mg: Optional[float] = None
    zinc_mg: Optional[float] = None
    vitamin_a_mcg: Optional[float] = None
    vitamin_b_mg: Optional[float] = None
    vitamin_b12_mcg: Optional[float] = None
    vitamin_c_mg: Optional[float] = None
    vitamin_d_iu: Optional[float] = None
    vitamin_e_mg: Optional[float] = None
    vitamin_k_mcg: Optional[float] = None
    water_g: Optional[float] = None
    cost_per_serving_inr: Optional[float] = None
    cuisine: Optional[str] = None
    nutrition_source: Optional[str] = None
    is_verified: Optional[bool] = None
    missing_nutrients_note: Optional[str] = None
    image_url: Optional[str] = None


class PriceAdjustmentRequest(BaseModel):
    food_id: int
    new_cost_per_serving_inr: float


class ServingRecalcRequest(BaseModel):
    recipe_id: int
    servings: float = 1.0


# ==================== AI RECOMMENDATIONS ====================
class RecommendationRequest(BaseModel):
    dietary_preference: str = "all"
    daily_budget_inr: float = 180.0
    available_ingredients: Optional[List[str]] = []
    preferred_cuisine: Optional[str] = "South Indian & Tamil"
    available_cooking_time: Optional[int] = 30
    allergies: Optional[List[str]] = []
    preferred_protein_range: Optional[str] = "20g - 35g"
    cooking_equipment: Optional[List[str]] = ["Pan", "Pressure Cooker"]


class RecommendedMealItem(BaseModel):
    id: Optional[int] = None
    name: str
    tamil_name: Optional[str] = ""
    category: str
    dietary_type: str
    region_origin: Optional[str] = "India"
    calories: float
    protein: float
    carbs: float
    fats: float
    fiber: float
    cost_inr: float
    prep_time: int
    image_url: Optional[str] = ""
    match_reason: str
    budget_substitutions: List[str]
    ingredients: List[str]


class RecommendationResponse(BaseModel):
    recommended_meals: List[RecommendedMealItem]
    daily_budget_utilization: float
    protein_total_est: float
    budget_friendly_tips: List[str]
    tamil_cuisine_highlights: List[str]


# ==================== MEAL PLANNER ====================
class MealPlanGenerateRequest(BaseModel):
    daily_budget_inr: float = 180.0
    dietary_preference: str = "all"
    preferred_cuisine: str = "South Indian & Tamil"
    target_protein: float = 100.0
    target_calories: float = 2100.0
    allergies: Optional[List[str]] = []


class MealSlot(BaseModel):
    name: str
    category: str
    protein: float
    calories: float
    carbs: float
    fats: float
    fiber: float
    cost_inr: float
    ingredients: List[str]


class DayPlan(BaseModel):
    day: str
    breakfast: MealSlot
    lunch: MealSlot
    evening_snack: MealSlot
    dinner: MealSlot
    total_cost: float
    total_protein: float
    total_calories: float


class MealPlanResponse(BaseModel):
    title: str
    days: List[DayPlan]
    estimated_weekly_cost: float
    average_daily_protein: float
    average_daily_calories: float
    grocery_list: List[Dict[str, Any]]
    ingredient_reuse_notes: List[str]


# ==================== AI DIET CHART GENERATOR ====================
class DietChartGenerateRequest(BaseModel):
    dietary_preference: str = "all"
    region_style: str = "South Indian & Tamil"
    budget_tier: str = "affordable"
    target_calories: float = 2000.0
    target_protein: float = 90.0
    allergies: Optional[List[str]] = []


class DietChartSlot(BaseModel):
    slot: str
    food_id: Optional[int] = None
    name: str
    tamil_name: str = ""
    portion: str
    image_url: str = ""
    dietary_type: str = "vegetarian"
    calories: float
    protein: float
    carbs: float
    fats: float
    fiber: float
    cost_inr: float
    data_source: str = ""
    substitutions: List[str] = []


class DietChartResponse(BaseModel):
    title: str
    dietary_preference: str
    region_style: str
    budget_tier: str
    meals: List[DietChartSlot]
    total_calories: float
    total_protein: float
    total_carbs: float
    total_fats: float
    total_fiber: float
    total_cost_inr: float
    guidance_notes: List[str]
    safety_note: str


class DietChartReplaceMealRequest(BaseModel):
    slot: str
    current_food_name: str
    dietary_preference: str = "all"
    region_style: str = "South Indian & Tamil"
    budget_tier: str = "affordable"
    exclude_names: Optional[List[str]] = []


class DietChartSaveRequest(BaseModel):
    title: str
    dietary_preference: str
    region_style: str
    budget_tier: str
    target_calories: float
    target_protein: float
    chart_data: Dict[str, Any]


# ==================== SHOPPING & SAVED RECIPES ====================
class ShoppingListItemCreate(BaseModel):
    item_name: str
    quantity: str = "100g"
    estimated_cost_inr: float = 25.0
    category: str = "Pantry"


class ShoppingListItemOut(BaseModel):
    id: int
    item_name: str
    quantity: str
    estimated_cost_inr: float
    category: str
    is_checked: bool
    created_at: datetime

    class Config:
        from_attributes = True


class SavedRecipeOut(BaseModel):
    id: int
    notes: str
    saved_at: datetime
    recipe: FoodItemOut

    class Config:
        from_attributes = True


# ==================== DAILY TRACKER ====================
class DailyLogItemCreate(BaseModel):
    log_date: str
    meal_type: str
    food_name: str
    serving_amount: float = 1.0
    serving_unit: str = "serving"
    calories: float
    protein: float
    carbs: float
    fats: float
    fiber: float
    sugar: Optional[float] = 0.0
    sodium_mg: Optional[float] = 0.0
    saturated_fat: Optional[float] = 0.0


class DailyLogItemOut(BaseModel):
    id: int
    log_date: str
    meal_type: str
    food_name: str
    serving_amount: float
    serving_unit: str
    calories: float
    protein: float
    carbs: float
    fats: float
    fiber: float
    sugar: float
    sodium_mg: float
    saturated_fat: float
    created_at: datetime

    class Config:
        from_attributes = True


class DailySummary(BaseModel):
    date: str
    total_calories: float
    total_protein: float
    total_carbs: float
    total_fats: float
    total_fiber: float
    total_sugar: float
    total_sodium: float
    total_saturated_fat: float
    water_glasses: int
    water_ml: int
    target_calories: float
    target_protein: float
    items: List[DailyLogItemOut]


# ==================== SCANNER ====================
class PortionOption(BaseModel):
    label: str
    multiplier: float
    weight_g: float


class FoodHealthReport(BaseModel):
    status: str
    nutrient_highlight: str
    explanation: str
    benefits: List[str]
    concerns: List[str]
    allergens: List[str]


class SimilarAlternative(BaseModel):
    name: str
    protein: float
    cost_per_serving: float
    saving_tip: str


class RecognizedPlateItem(BaseModel):
    food_id: Optional[int] = None
    name: str
    tamil_name: str = ""
    category: str = "General"
    image_url: str = ""
    confidence: float
    portion_multiplier: float = 1.0
    estimated_weight_g: float
    serving_label: str
    preparation_style: str = "cooked"
    calories: float
    protein: float
    carbs: float
    fats: float
    fiber: float
    saturated_fat: float = 0.0
    unsaturated_fat: float = 0.0
    sugar: float = 0.0
    sodium_mg: float = 0.0
    data_source: str = ""
    is_verified: bool = True


class ScannerResult(BaseModel):
    scan_id: Optional[int] = None
    food_id: Optional[int] = None
    identified_food: str
    tamil_name: str = ""
    food_category: str = "General"
    food_image_url: str = ""
    preparation_style: str = "cooked"
    is_verified: bool = True
    confidence: float
    needs_confirmation: bool = False
    is_food_detected: bool = True
    uncertainty_message: Optional[str] = None
    candidates: List[Dict[str, Any]] = []
    image_quality: Optional[Dict[str, Any]] = None
    is_multi_food_plate: bool = False
    recognized_items: List[RecognizedPlateItem] = []
    serving_size: str
    serving_weight_g: float
    calories: float
    calories_per_100g: float
    protein: float
    carbs: float
    fats: float
    fiber: float
    sugar: float
    added_sugar: float
    good_fats_mufa: float
    good_fats_pufa: float
    unsaturated_fat: float = 0.0
    omega3: float
    omega6: float
    saturated_fat: float
    trans_fat: float
    cholesterol_mg: float
    sodium_mg: float
    potassium_mg: float
    calcium_mg: float
    iron_mg: float
    magnesium_mg: float
    zinc_mg: Optional[float] = None
    vitamin_a_mcg: float
    vitamin_b_mg: Optional[float] = None
    vitamin_b12_mcg: float
    vitamin_c_mg: float
    vitamin_d_iu: float
    vitamin_e_mg: Optional[float] = None
    vitamin_k_mcg: Optional[float] = None
    water_g: Optional[float] = None
    per_100g: Dict[str, Optional[float]] = {}
    health_assessment: FoodHealthReport
    portion_options: List[PortionOption]
    uncertainty_note: str
    data_source: str
    missing_nutrients_note: str = ""
    high_protein_alternatives: List[SimilarAlternative]
    recommended_recipes: List[Dict[str, Any]]


class MultiPlateItemInput(BaseModel):
    food_name: str
    portion_multiplier: float = 1.0
    preparation_style: Optional[str] = None


class MultiScanConfirmRequest(BaseModel):
    scan_id: Optional[int] = None
    items: List[MultiPlateItemInput]
    scan_mode: str = "correction"


# ==================== AI ASSISTANT ====================
class AssistantChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"
    scan_context_id: Optional[int] = None


class AssistantChatResponse(BaseModel):
    reply: str
    language_detected: str = "en"
    referenced_foods: List[Dict[str, Any]] = []
    ai_mode: str = "rag"
    uncertainty_note: str = ""

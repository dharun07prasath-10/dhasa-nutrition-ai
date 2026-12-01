import re
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User
from ..schemas import UserCreate, UserLogin, UserOut, UserUpdate, Token
from ..auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    oauth2_scheme,
    revoke_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _generate_unique_username(email: str, db: Session) -> str:
    base = re.sub(r"[^a-zA-Z0-9_]", "_", email.split("@")[0]).strip("_") or "user"
    base = base[:40].lower()
    candidate = base
    suffix = 1
    while db.query(User).filter(User.username == candidate).first():
        candidate = f"{base}_{suffix}"
        suffix += 1
    return candidate


def _register_user(user_data: UserCreate, db: Session) -> dict:
    normalized_email = user_data.email.strip().lower()
    if db.query(User).filter(User.email == normalized_email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists.",
        )

    username = (user_data.username or "").strip().lower()
    if username:
        if db.query(User).filter(User.username == username).first():
            username = _generate_unique_username(normalized_email, db)
    else:
        username = _generate_unique_username(normalized_email, db)

    now = datetime.utcnow()
    new_user = User(
        username=username,
        email=normalized_email,
        hashed_password=hash_password(user_data.password),
        full_name=user_data.full_name.strip(),
        role="user",
        account_status="active",
        last_login=now,
        daily_calorie_target=user_data.daily_calorie_target or 2200.0,
        daily_protein_target=user_data.daily_protein_target or 110.0,
        daily_budget_inr=user_data.daily_budget_inr or 180.0,
        dietary_preference=user_data.dietary_preference or "all",
        preferred_cuisine=user_data.preferred_cuisine or "South Indian & Tamil",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token(data={"sub": new_user.email, "uid": new_user.id, "role": new_user.role})
    return {"access_token": token, "token_type": "bearer", "user": new_user}


@router.post("/register", response_model=Token)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    return _register_user(user_data, db)


@router.post("/signup", response_model=Token)
def signup(user_data: UserCreate, db: Session = Depends(get_db)):
    return _register_user(user_data, db)


@router.post("/login", response_model=Token)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    identifier = (login_data.email or login_data.username or "").strip().lower()
    if not identifier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter your registered email address.",
        )

    user = db.query(User).filter(
        (User.email == identifier) | (User.username == identifier)
    ).first()

    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email address or password.",
        )

    if getattr(user, "account_status", "active") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended. Please contact support.",
        )

    # Upgrade legacy SHA-256 hash transparently to bcrypt on successful login
    if not user.hashed_password.startswith("$2"):
        user.hashed_password = hash_password(login_data.password)

    user.last_login = datetime.utcnow()
    db.commit()
    db.refresh(user)

    token = create_access_token(data={"sub": user.email, "uid": user.id, "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.post("/logout")
def logout(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    if token:
        revoke_token(token, db)
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserOut)
def update_profile(
    updates: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for field, value in updates.model_dump(exclude_unset=True).items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return current_user

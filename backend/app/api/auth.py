from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import timedelta

from app.core.database import get_db
from app.core.security import (
    get_password_hash, verify_password,
    create_access_token, get_current_user,
)
from app.core.redis_client import get_redis
from app.core.config import settings
from app.models.user import User
from app.schemas import UserCreate, UserOut, OTPRequest, OTPVerify, LoginRequest, TokenResponse
from app.services.email_service import generate_otp, send_otp_email

router = APIRouter()


@router.post("/register", response_model=UserOut, status_code=201)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user. Sends OTP for email verification."""
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered.")

    hashed = get_password_hash(user_data.password)
    user = User(
        email=user_data.email,
        hashed_password=hashed,
        full_name=user_data.full_name,
        is_active=False,
        is_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    otp = generate_otp()
    redis = get_redis()
    redis.setex(f"otp:{user_data.email}", settings.OTP_EXPIRE_SECONDS, otp)
    await send_otp_email(user_data.email, otp)
    return user


@router.post("/send-otp")
async def send_otp(req: OTPRequest, db: Session = Depends(get_db)):
    """Resend OTP to user email."""
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    otp = generate_otp()
    redis = get_redis()
    redis.setex(f"otp:{req.email}", settings.OTP_EXPIRE_SECONDS, otp)
    await send_otp_email(req.email, otp)
    return {"message": "OTP sent successfully."}


@router.post("/verify-otp", response_model=TokenResponse)
async def verify_otp(req: OTPVerify, db: Session = Depends(get_db)):
    """Verify OTP and activate user account. Returns JWT token."""
    redis = get_redis()
    stored_otp = redis.get(f"otp:{req.email}")
    if not stored_otp or stored_otp != req.otp:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP.")

    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.is_active = True
    user.is_verified = True
    db.commit()
    db.refresh(user)
    redis.delete(f"otp:{req.email}")

    token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return TokenResponse(access_token=token, user=UserOut.from_orm(user))


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: Session = Depends(get_db)):
    """Login with email + password. Returns JWT token."""
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Account not verified. Please verify your OTP first.")

    token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return TokenResponse(access_token=token, user=UserOut.from_orm(user))


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current user profile."""
    return current_user


"""Authentication API routes."""
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel
from passlib.context import CryptContext
from app.db.mongodb import get_database
from app.auth.jwt_handler import create_access_token
from app.auth.dependencies import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class LoginRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    username: str
    full_name: str
    email: str
    role: str
    company_id: str
    company_name: str
    is_admin: bool
    policy_up_to_date: bool


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Authenticate user and return JWT."""
    db = get_database()
    user = await db.users.find_one({"username": request.username})

    if not user or not pwd_context.verify(request.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = create_access_token(data={"sub": user["username"]})

    return LoginResponse(
        access_token=token,
        user=UserResponse(
            username=user["username"],
            full_name=user["full_name"],
            email=user["email"],
            role=user["role"],
            company_id=user["company_id"],
            company_name=user["company_name"],
            is_admin=user["is_admin"],
            policy_up_to_date=user["policy_up_to_date"],
        ),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(user: dict = Depends(get_current_user)):
    """Get current authenticated user info."""
    return UserResponse(
        username=user["username"],
        full_name=user["full_name"],
        email=user["email"],
        role=user["role"],
        company_id=user["company_id"],
        company_name=user["company_name"],
        is_admin=user["is_admin"],
        policy_up_to_date=user["policy_up_to_date"],
    )

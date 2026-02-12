"""
Authentication router for user management and JWT tokens
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from pydantic import BaseModel, EmailStr
from database import get_db
from auth import AuthHandler
from models import ApiUser

router = APIRouter(prefix="/auth", tags=["Authentication"])
auth_handler = AuthHandler()


class UserCreate(BaseModel):
    """User registration schema"""
    username: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    """User login schema"""
    username: str
    password: str


class UserResponse(BaseModel):
    """User response schema"""
    username: str
    email: str
    is_active: bool


class TokenResponse(BaseModel):
    """JWT token response"""
    access_token: str
    token_type: str = "bearer"


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
async def register_user(request: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new API user
    
    Creates a new user account with hashed password.
    Users can then login to get JWT tokens for protected endpoints.
    
    **Note**: Username and email must be unique.
    """
    try:
        # Check if username already exists
        statement = select(ApiUser).where(ApiUser.username == request.username)
        existing_user = db.exec(statement).first()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Username '{request.username}' already exists"
            )
        
        # Check if email already exists
        statement = select(ApiUser).where(ApiUser.email == request.email)
        existing_email = db.exec(statement).first()
        
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email '{request.email}' already registered"
            )
        
        # Create new user
        hashed_password = auth_handler.get_password_hash(request.password)
        new_user = ApiUser(
            username=request.username,
            email=request.email,
            hashed_password=hashed_password
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        return UserResponse(
            username=new_user.username,
            email=new_user.email,
            is_active=new_user.is_active
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
        )


@router.post("/login", response_model=TokenResponse)
async def login(request: UserLogin, db: Session = Depends(get_db)):
    """
    Login with username and password
    
    Returns a JWT token for authentication.
    Token expires in 24 hours.
    
    Use the token in the Authorization header:
    `Authorization: Bearer <your_token>`
    """
    try:
        # Find user by username
        statement = select(ApiUser).where(ApiUser.username == request.username)
        user = db.exec(statement).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        # Verify password
        if not auth_handler.verify_password(request.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        # Check if user is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive"
            )
        
        # Generate token
        token = auth_handler.encode_token(user.username)
        
        return TokenResponse(access_token=token)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )


@router.get("/verify")
async def verify_token(username: str = Depends(auth_handler.auth_wrapper)):
    """
    Verify JWT token validity
    
    Protected endpoint that requires valid JWT token.
    Returns the authenticated username.
    """
    return {
        "username": username,
        "message": "Token is valid",
        "status": "authenticated"
    }


@router.get("/me", response_model=UserResponse)
async def get_current_user(
    username: str = Depends(auth_handler.auth_wrapper),
    db: Session = Depends(get_db)
):
    """
    Get current authenticated user information
    
    Protected endpoint that returns the user profile.
    """
    statement = select(ApiUser).where(ApiUser.username == username)
    user = db.exec(statement).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse(
        username=user.username,
        email=user.email,
        is_active=user.is_active
    )

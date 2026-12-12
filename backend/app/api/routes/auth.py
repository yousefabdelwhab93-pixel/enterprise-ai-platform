
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.app.core.security import verify_password, create_access_token
from backend.app.models.user import User
from backend.app.models.tenant import Tenant
from backend.app.schemas.auth import LoginRequest, TokenResponse
from backend.app.api.dependencies import get_db, get_current_user
from backend.app.schemas.user import UserResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db),
):
    # DEBUG: Check which database the API is connected to
    db_info = db.execute(
        text("""
            SELECT
                current_database(),
                inet_server_addr()::text,
                inet_server_port(),
                current_user
        """)
    ).one()

    logger.warning("LOGIN DB INFO: %s", db_info)

    # 1. Check if tenant exists and is active
    tenant = db.scalar(
        select(Tenant).where(
            Tenant.id == login_data.tenant_id,
            Tenant.is_active.is_(True),
        )
    )

    logger.warning("LOGIN DEBUG - Tenant found: %s", tenant is not None)

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    # 2. Find user inside the tenant
    user = db.scalar(
        select(User).where(
            User.tenant_id == login_data.tenant_id,
            User.email == login_data.email.lower().strip(),
            User.is_active.is_(True),
        )
    )

    logger.warning("LOGIN DEBUG - User found: %s", user is not None)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    # 3. Verify password
    password_valid = verify_password(
        login_data.password,
        user.password_hash,
    )

    logger.warning("LOGIN DEBUG - Password valid: %s", password_valid)

    if not password_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    # 4. Generate JWT
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "tenant_id": str(user.tenant_id),
            "role": user.role,
        }
    )

    logger.warning("LOGIN DEBUG - Authentication successful")

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.api.dependencies import (
    get_db,
    get_current_user,
    require_permission,
    require_tenant_access,
)
from backend.app.core.permissions import Permission
from backend.app.core.roles import Role
from backend.app.core.security import hash_password
from backend.app.models.tenant import Tenant
from backend.app.models.user import User
from backend.app.schemas.user import UserCreate, UserResponse, UserUpdate


router = APIRouter(prefix="/users", tags=["Users"])


def ensure_another_active_admin_exists(
    db: Session,
    tenant_id: UUID,
    excluded_user_id: UUID,
) -> None:
    active_admin_count = db.scalar(
        select(func.count(User.id)).where(
            User.tenant_id == tenant_id,
            User.role == Role.ADMIN.value,
            User.is_active.is_(True),
            User.id != excluded_user_id,
        )
    )

    if not active_admin_count:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot remove or deactivate the last active admin.",
        )


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(Permission.USERS_CREATE))],
)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.tenant_id != user_data.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this tenant.",
        )

    tenant = db.scalar(
        select(Tenant).where(
            Tenant.id == user_data.tenant_id,
            Tenant.is_active.is_(True),
        )
    )

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active tenant not found.",
        )

    new_user = User(
        tenant_id=user_data.tenant_id,
        full_name=user_data.full_name.strip(),
        email=str(user_data.email).strip().lower(),
        password_hash=hash_password(user_data.password),
        role=user_data.role.value,
    )

    db.add(new_user)

    try:
        db.commit()
        db.refresh(new_user)
        return new_user

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists in this tenant.",
        )


@router.get(
    "/",
    response_model=list[UserResponse],
    dependencies=[
        Depends(require_permission(Permission.USERS_READ)),
        Depends(require_tenant_access),
    ],
)
def get_all_users(
    tenant_id: UUID,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
):
    tenant = db.scalar(
        select(Tenant).where(
            Tenant.id == tenant_id,
            Tenant.is_active.is_(True),
        )
    )

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active tenant not found.",
        )

    statement = select(User).where(User.tenant_id == tenant_id)

    if not include_inactive:
        statement = statement.where(User.is_active.is_(True))

    return db.scalars(statement).all()


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    dependencies=[
        Depends(require_permission(Permission.USERS_READ)),
        Depends(require_tenant_access),
    ],
)
def get_user_by_id(
    user_id: UUID,
    tenant_id: UUID,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(
            User.id == user_id,
            User.tenant_id == tenant_id,
            User.is_active.is_(True),
        )
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return user


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    dependencies=[
        Depends(require_permission(Permission.USERS_UPDATE)),
        Depends(require_tenant_access),
    ],
)
def update_user(
    user_id: UUID,
    tenant_id: UUID,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = db.scalar(
        select(User).where(
            User.id == user_id,
            User.tenant_id == tenant_id,
        )
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    update_data = user_data.model_dump(exclude_unset=True)

    if current_user.id == user.id:
        if update_data.get("is_active") is False:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot deactivate your own account.",
            )

        if (
            "role" in update_data
            and update_data["role"] is not None
            and update_data["role"] != Role.ADMIN
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot change your own admin role.",
            )

    new_role = update_data.get("role", user.role)
    if isinstance(new_role, Role):
        new_role = new_role.value

    new_is_active = update_data.get("is_active", user.is_active)

    removing_admin = (
        user.role == Role.ADMIN.value
        and (new_role != Role.ADMIN.value or new_is_active is False)
        and user.is_active
    )

    if removing_admin:
        ensure_another_active_admin_exists(
            db=db,
            tenant_id=tenant_id,
            excluded_user_id=user.id,
        )

    if "email" in update_data and update_data["email"] is not None:
        update_data["email"] = str(update_data["email"]).strip().lower()

    if "role" in update_data and update_data["role"] is not None:
        update_data["role"] = update_data["role"].value

    for field, value in update_data.items():
        setattr(user, field, value)

    try:
        db.commit()
        db.refresh(user)
        return user

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists in this tenant.",
        )


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[
        Depends(require_permission(Permission.USERS_DELETE)),
        Depends(require_tenant_access),
    ],
)
def delete_user(
    user_id: UUID,
    tenant_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = db.scalar(
        select(User).where(
            User.id == user_id,
            User.tenant_id == tenant_id,
            User.is_active.is_(True),
        )
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    if current_user.id == user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot deactivate your own account.",
        )

    if user.role == Role.ADMIN.value:
        ensure_another_active_admin_exists(
            db=db,
            tenant_id=tenant_id,
            excluded_user_id=user.id,
        )

    user.is_active = False
    db.commit()

    return None
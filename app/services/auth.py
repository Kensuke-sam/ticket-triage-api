from __future__ import annotations

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import models, schemas
from app.core.errors import AuthorizationError, ConflictError, PersistenceError
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories import UserRepository


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def register(self, payload: schemas.UserRegister) -> schemas.UserResponse:
        normalized_email = payload.email.lower()
        if self.users.get_by_email(normalized_email) is not None:
            raise ConflictError("User with this email already exists.")

        user = models.User(
            email=normalized_email,
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            is_active=True,
        )
        try:
            self.users.create(user)
            self.db.commit()
            self.db.refresh(user)
        except SQLAlchemyError as exc:
            self.db.rollback()
            raise PersistenceError("Failed to save user.") from exc
        return schemas.UserResponse.model_validate(user)

    def authenticate(self, payload: schemas.LoginRequest) -> schemas.TokenResponse:
        normalized_email = payload.email.lower()
        user = self.users.get_by_email(normalized_email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise AuthorizationError("Invalid email or password.")
        if not user.is_active:
            raise AuthorizationError("Inactive user cannot sign in.")

        access_token, expires_in = create_access_token(user.id)
        return schemas.TokenResponse(
            access_token=access_token,
            expires_in=expires_in,
        )

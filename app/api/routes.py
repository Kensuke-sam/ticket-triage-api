from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.core.security import get_current_user
from app.db import get_db
from app.services.ai import TicketAiService
from app.services.auth import AuthService
from app.services.domain import TicketService

router = APIRouter()
CurrentUser = Annotated[models.User, Depends(get_current_user)]


def get_ticket_service(db: Session = Depends(get_db)) -> TicketService:
    return TicketService(db=db, ai_service=TicketAiService())


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db=db)


@router.get("/healthz", response_model=schemas.HealthResponse)
def healthz() -> schemas.HealthResponse:
    return schemas.HealthResponse()


@router.post(
    "/auth/register",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: schemas.UserRegister,
    service: AuthService = Depends(get_auth_service),
) -> schemas.UserResponse:
    return service.register(payload)


@router.post("/auth/token", response_model=schemas.TokenResponse)
def issue_token(
    payload: schemas.LoginRequest,
    service: AuthService = Depends(get_auth_service),
) -> schemas.TokenResponse:
    return service.authenticate(payload)


@router.get("/auth/me", response_model=schemas.UserResponse)
def get_me(current_user: CurrentUser) -> schemas.UserResponse:
    return schemas.UserResponse.model_validate(current_user)


@router.get("/tickets", response_model=list[schemas.TicketResponse])
def list_records(
    current_user: CurrentUser,
    service: TicketService = Depends(get_ticket_service),
) -> list[schemas.TicketResponse]:
    return service.list_tickets(current_user)


@router.post("/tickets", response_model=schemas.TicketResponse, status_code=status.HTTP_201_CREATED)
def create_record(
    payload: schemas.TicketCreate,
    current_user: CurrentUser,
    service: TicketService = Depends(get_ticket_service),
) -> schemas.TicketResponse:
    return service.create_ticket(payload, current_user)


@router.get("/tickets/{record_id}", response_model=schemas.TicketResponse)
def get_record(
    record_id: str,
    current_user: CurrentUser,
    service: TicketService = Depends(get_ticket_service),
) -> schemas.TicketResponse:
    return service.get_ticket(record_id, current_user)


@router.post("/tickets/{record_id}/triage", response_model=schemas.TicketTriageResponse)
def analyze_record(
    record_id: str,
    current_user: CurrentUser,
    service: TicketService = Depends(get_ticket_service),
) -> schemas.TicketTriageResponse:
    return service.triage_ticket(record_id, current_user)


@router.get("/tickets/{record_id}/triage", response_model=schemas.TicketTriageResponse)
def get_analysis(
    record_id: str,
    current_user: CurrentUser,
    service: TicketService = Depends(get_ticket_service),
) -> schemas.TicketTriageResponse:
    return service.get_triage(record_id, current_user)

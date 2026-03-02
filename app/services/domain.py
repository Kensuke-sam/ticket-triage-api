from __future__ import annotations

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import models, schemas
from app.core.errors import NotFoundError, PersistenceError
from app.repositories import SupportTicketRepository, TicketTriageRepository
from app.services.ai import TicketAiService


class TicketService:
    def __init__(self, db: Session, ai_service: TicketAiService) -> None:
        self.db = db
        self.ai_service = ai_service
        self.entities = SupportTicketRepository(db)
        self.analyses = TicketTriageRepository(db)

    def list_tickets(self, current_user: models.User) -> list[schemas.TicketResponse]:
        records = self.entities.list_by_user_id(current_user.id)
        return [schemas.TicketResponse.model_validate(record) for record in records]

    def create_ticket(
        self,
        payload: schemas.TicketCreate,
        current_user: models.User,
    ) -> schemas.TicketResponse:
        record = models.SupportTicket(
            created_by_user_id=current_user.id,
            customer_email=str(payload.customer_email),
            subject=payload.subject,
            body=payload.body,
        )
        try:
            self.entities.create(record)
            self.db.commit()
            self.db.refresh(record)
        except SQLAlchemyError as exc:
            self.db.rollback()
            raise PersistenceError("Failed to save 問い合わせチケット.") from exc
        return schemas.TicketResponse.model_validate(record)

    def get_ticket(self, record_id: str, current_user: models.User) -> schemas.TicketResponse:
        record = self._get_owned_ticket(record_id, current_user.id)
        return schemas.TicketResponse.model_validate(record)

    def triage_ticket(
        self,
        record_id: str,
        current_user: models.User,
    ) -> schemas.TicketTriageResponse:
        record = self._get_owned_ticket(record_id, current_user.id)

        draft = self.ai_service.generate(record)
        existing = self.analyses.get_by_support_ticket_id(record_id)
        if existing is None:
            existing = models.TicketTriage(
                support_ticket_id=record_id,
                **draft.model_dump(),
            )
            self.analyses.save(existing)
        else:
            existing.summary = draft.summary
            existing.category = draft.category
            existing.priority = draft.priority
            existing.reply_suggestion = draft.reply_suggestion

        try:
            self.db.commit()
            self.db.refresh(existing)
        except SQLAlchemyError as exc:
            self.db.rollback()
            raise PersistenceError("Failed to save トリアージ結果.") from exc

        return schemas.TicketTriageResponse.model_validate(existing)

    def get_triage(
        self,
        record_id: str,
        current_user: models.User,
    ) -> schemas.TicketTriageResponse:
        self._get_owned_ticket(record_id, current_user.id)

        analysis = self.analyses.get_by_support_ticket_id(record_id)
        if analysis is None:
            raise NotFoundError("トリアージ結果 not found.")
        return schemas.TicketTriageResponse.model_validate(analysis)

    def _get_owned_ticket(self, record_id: str, current_user_id: str) -> models.SupportTicket:
        record = self.entities.get_by_id_for_user(record_id, current_user_id)
        if record is None:
            raise NotFoundError("問い合わせチケット not found.")
        return record

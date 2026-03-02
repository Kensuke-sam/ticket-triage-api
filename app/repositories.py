from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, record: models.User) -> models.User:
        self.db.add(record)
        return record

    def get_by_id(self, user_id: str) -> models.User | None:
        statement = select(models.User).where(models.User.id == user_id)
        return self.db.scalar(statement)

    def get_by_email(self, email: str) -> models.User | None:
        statement = select(models.User).where(models.User.email == email)
        return self.db.scalar(statement)


class SupportTicketRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, record: models.SupportTicket) -> models.SupportTicket:
        self.db.add(record)
        return record

    def list_by_user_id(self, user_id: str) -> list[models.SupportTicket]:
        statement = (
            select(models.SupportTicket)
            .where(models.SupportTicket.created_by_user_id == user_id)
            .order_by(models.SupportTicket.created_at.desc())
        )
        return list(self.db.scalars(statement))

    def get_by_id_for_user(self, record_id: str, user_id: str) -> models.SupportTicket | None:
        statement = select(models.SupportTicket).where(
            models.SupportTicket.id == record_id,
            models.SupportTicket.created_by_user_id == user_id,
        )
        return self.db.scalar(statement)


class TicketTriageRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save(self, record: models.TicketTriage) -> models.TicketTriage:
        self.db.add(record)
        return record

    def get_by_support_ticket_id(self, record_id: str) -> models.TicketTriage | None:
        statement = select(models.TicketTriage).where(
            models.TicketTriage.support_ticket_id == record_id,
        )
        return self.db.scalar(statement)

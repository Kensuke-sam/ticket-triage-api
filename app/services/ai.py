from __future__ import annotations

import json
from typing import Any

import httpx

from app import models
from app.core.config import get_settings
from app.core.errors import ExternalServiceError
from app.schemas import TicketTriageDraft


class OpenAIJsonGateway:
    def __init__(self, *, api_key: str, base_url: str, model: str, timeout_seconds: float) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds

    def complete_json(self, *, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "temperature": 0,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ExternalServiceError("AI provider request failed.") from exc

        body = response.json()
        if not isinstance(body, dict):
            raise ExternalServiceError("AI provider returned an invalid response body.")
        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ExternalServiceError("AI provider returned no choices.")
        first_choice = choices[0]
        if not isinstance(first_choice, dict):
            raise ExternalServiceError("AI provider returned an invalid choice payload.")
        message = first_choice.get("message")
        if not isinstance(message, dict):
            raise ExternalServiceError("AI provider returned an invalid message payload.")
        content = message.get("content")
        if not isinstance(content, str):
            raise ExternalServiceError("AI provider returned an unsupported payload.")

        start = content.find("{")
        end = content.rfind("}")
        if start == -1 or end == -1:
            raise ExternalServiceError("AI provider returned non-JSON content.")

        try:
            parsed = json.loads(content[start : end + 1])
        except json.JSONDecodeError as exc:
            raise ExternalServiceError("AI provider returned invalid JSON.") from exc
        if not isinstance(parsed, dict):
            raise ExternalServiceError("AI provider returned a non-object JSON payload.")
        return parsed


class TicketAiService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.gateway = self._build_gateway()

    def _build_gateway(self) -> OpenAIJsonGateway | None:
        if self.settings.ai_provider == "mock":
            return None
        if self.settings.ai_provider != "openai":
            raise ExternalServiceError("Unsupported AI provider.")
        if not self.settings.openai_api_key:
            raise ExternalServiceError("OPENAI_API_KEY is not configured.")
        return OpenAIJsonGateway(
            api_key=self.settings.openai_api_key,
            base_url=self.settings.openai_base_url,
            model=self.settings.openai_model,
            timeout_seconds=self.settings.ai_timeout_seconds,
        )

    def generate(self, ticket: models.SupportTicket) -> TicketTriageDraft:
        if self.gateway is None:
            return self._mock(ticket)

        system_prompt = (
            "You are supporting Ticket Triage API. "
            "Return only JSON that matches the requested schema."
        )
        user_prompt = "\n".join(
            [
                "Goal: 顧客対応を止めずに、一次切り分けの速度を上げる",
                "Output fields:",
                (
                    "- summary: Short operational summary\n"
                    "- category: Assigned category\n"
                    "- priority: Operational priority\n"
                    "- reply_suggestion: Draft reply guidance"
                ),
                "",
                "Record:",
                *self._render_record(ticket),
            ],
        )
        payload = self.gateway.complete_json(system_prompt=system_prompt, user_prompt=user_prompt)
        return TicketTriageDraft.model_validate(payload)

    def _render_record(self, ticket: models.SupportTicket) -> list[str]:
        return [
            "customer_email: " + str(ticket.customer_email),
            "subject: " + str(ticket.subject),
            "body: " + str(ticket.body),
        ]

    def _mock(self, ticket: models.SupportTicket) -> TicketTriageDraft:
        text = f"{ticket.subject} {ticket.body}".lower()
        if any(keyword in text for keyword in ("outage", "sev1", "urgent", "cannot login")):
            priority = "high"
        elif any(keyword in text for keyword in ("payment", "billing", "error")):
            priority = "medium"
        else:
            priority = "low"

        if any(keyword in text for keyword in ("payment", "invoice", "refund", "billing")):
            category = "billing"
        elif any(keyword in text for keyword in ("bug", "error", "crash", "login")):
            category = "product"
        else:
            category = "general"

        return TicketTriageDraft(
            summary=ticket.body[:180],
            category=category,
            priority=priority,
            reply_suggestion="Acknowledge the issue, capture logs, and route it to the correct queue.",
        )

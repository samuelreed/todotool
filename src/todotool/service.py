from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .repository import ItemRepository


class DomainError(Exception):
    pass


@dataclass
class ItemService:
    repo: ItemRepository

    @staticmethod
    def _validate_due_date(due_date: str | None) -> str | None:
        if due_date is None:
            return None
        try:
            parsed = date.fromisoformat(due_date)
            if parsed.isoformat() != due_date:
                raise ValueError
            return parsed.isoformat()
        except ValueError as exc:
            raise DomainError("due date must use YYYY-MM-DD format.") from exc

    def add(
        self,
        item_type: str,
        text: str,
        report: str | None,
        due_date: str | None = None,
        source_item_id: int | None = None,
    ) -> int:
        if item_type not in {"todo", "1on1"}:
            raise DomainError("type must be 'todo' or '1on1'.")
        if not text.strip():
            raise DomainError("text must not be empty.")
        if item_type == "todo" and report is not None:
            raise DomainError("--report is only valid for type '1on1'.")
        if item_type == "1on1" and (report is None or not report.strip()):
            raise DomainError("type '1on1' requires --report <name>.")
        if source_item_id is not None:
            if item_type != "todo":
                raise DomainError("follow-ups must be todos.")
            source = self.repo.get_item(source_item_id)
            if source is None or source["type"] != "1on1" or source["status"] != "relayed":
                raise DomainError(
                    f"item {source_item_id} must be a relayed 1on1 item to add a follow-up."
                )
        return self.repo.add_item(
            item_type=item_type,
            text=text.strip(),
            report=report.strip() if report else None,
            due_date=self._validate_due_date(due_date),
            source_item_id=source_item_id,
        )

    def edit(
        self,
        item_id: int,
        *,
        text: str | None,
        report: str | None,
        due_date: str | None,
        clear_due: bool,
    ) -> None:
        item = self.repo.get_item(item_id)
        if item is None:
            raise DomainError(f"item {item_id} not found.")
        if due_date is not None and clear_due:
            raise DomainError("--due and --clear-due cannot be used together.")
        if text is None and report is None and due_date is None and not clear_due:
            raise DomainError("provide at least one field to update.")

        changes = {}
        if text is not None:
            if not text.strip():
                raise DomainError("text must not be empty.")
            changes["text"] = text.strip()
        if report is not None:
            if item["type"] != "1on1":
                raise DomainError("--report can only be changed on type '1on1'.")
            if not report.strip():
                raise DomainError("report must not be empty.")
            changes["report"] = report.strip()
        if due_date is not None:
            changes["due_date"] = self._validate_due_date(due_date)
        elif clear_due:
            changes["due_date"] = None
        self.repo.update_item(item_id, changes)

    def list_items(
        self,
        *,
        include_closed: bool,
        include_archived: bool,
        item_type: str | None,
        report: str | None,
        keyword: str | None = None,
        due_filter: str | None = None,
    ):
        if item_type is not None and item_type not in {"todo", "1on1"}:
            raise DomainError("--type must be 'todo' or '1on1'.")
        if report is not None and item_type == "todo":
            raise DomainError("--report cannot be used with --type todo.")
        if due_filter is not None and due_filter not in {"today", "overdue"}:
            raise DomainError("--due must be 'today' or 'overdue'.")
        return self.repo.query_items(
            include_closed=include_closed,
            include_archived=include_archived,
            item_type=item_type,
            report=report,
            keyword=keyword,
            due_filter=due_filter,
        )

    def complete(self, item_id: int) -> None:
        item = self.repo.get_item(item_id)
        if item is None:
            raise DomainError(f"item {item_id} not found.")
        if item["type"] != "todo":
            raise DomainError(f"item {item_id} is type '{item['type']}', not todo.")
        if item["status"] != "open":
            raise DomainError(f"item {item_id} is already {item['status']}.")
        self.repo.set_status(item_id, "completed")

    def relay(self, item_id: int, outcome: str | None = None) -> None:
        item = self.repo.get_item(item_id)
        if item is None:
            raise DomainError(f"item {item_id} not found.")
        if item["type"] != "1on1":
            raise DomainError(f"item {item_id} is type '{item['type']}', not 1on1.")
        if item["status"] != "open":
            raise DomainError(f"item {item_id} is already {item['status']}.")
        if outcome is not None and not outcome.strip():
            raise DomainError("outcome must not be empty.")
        self.repo.relay_item(item_id, outcome.strip() if outcome else None)

    def reopen(self, item_id: int) -> None:
        item = self.repo.get_item(item_id)
        if item is None:
            raise DomainError(f"item {item_id} not found.")
        if item["status"] == "open":
            raise DomainError(f"item {item_id} is already open.")
        self.repo.set_status(item_id, "open")

    def archive(self, item_id: int) -> None:
        item = self.repo.get_item(item_id)
        if item is None:
            raise DomainError(f"item {item_id} not found.")
        if item["archived"] == 1:
            raise DomainError(f"item {item_id} is already archived.")
        self.repo.archive_item(item_id)

    def unarchive(self, item_id: int) -> None:
        item = self.repo.get_item(item_id)
        if item is None:
            raise DomainError(f"item {item_id} not found.")
        if item["archived"] == 0:
            raise DomainError(f"item {item_id} is not archived.")
        self.repo.unarchive_item(item_id)

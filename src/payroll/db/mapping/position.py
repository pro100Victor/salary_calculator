"""Маппер PositionMapper."""

from payroll.db.models import (
    PositionRow,
)
from payroll.models import (
    Position,
)


class PositionMapper:
    """Преобразует ORM-данные в предметные модели без открытой Session."""

    @staticmethod
    def to_domain(row: PositionRow) -> Position:
        """Собирает доменную модель должности из ORM-ряда."""

        return Position(row.name, row.base_rate, row.seniority_percent)

    @staticmethod
    def to_orm(position: Position, row: PositionRow | None = None) -> PositionRow:
        """Создаёт должность или переносит тариф в существующую строку."""

        if row is None:
            row = PositionRow(name=position.name)
        row.base_rate = position.base_rate
        row.seniority_percent = position.seniority_percent
        return row

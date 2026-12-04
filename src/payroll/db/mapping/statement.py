"""Маппер StatementMapper."""

from payroll.db.mapping.payroll_result import PayrollResultMapper
from payroll.db.models import (
    StatementResultRow,
    StatementRow,
)
from payroll.models import (
    PayrollStatement,
    Period,
)


class StatementMapper:
    """Преобразует ORM-данные в предметные модели без открытой Session."""

    @staticmethod
    def to_domain(
        header: StatementRow, rows: list[StatementResultRow]
    ) -> PayrollStatement:
        """Собирает ведомость со снимками сотрудников из строк результата."""

        results = [PayrollResultMapper.to_domain(row) for row in rows]
        return PayrollStatement(
            Period(header.year, header.month),
            header.organization_name,
            tuple(results),
            header.source_revision,
        )

    @staticmethod
    def to_orm(
        statement: PayrollStatement, row: StatementRow | None = None
    ) -> StatementRow:
        """Создаёт или обновляет шапку; строки переносит PayrollResultMapper."""

        if row is None:
            row = StatementRow(year=statement.period.year, month=statement.period.month)
        row.organization_name = statement.organization_name
        row.source_revision = statement.source_revision
        return row

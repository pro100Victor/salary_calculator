"""Маппер TimesheetMapper."""

from payroll.db.mapping.timesheet_entry import TimesheetEntryMapper
from payroll.db.models import (
    TimesheetEntryRow,
    TimesheetRow,
)
from payroll.models import (
    Period,
    Timesheet,
)


class TimesheetMapper:
    """Преобразует ORM-данные в предметные модели без открытой Session."""

    @staticmethod
    def to_domain(header: TimesheetRow, rows: list[TimesheetEntryRow]) -> Timesheet:
        """Собирает доменный табель: участники из всех строк, записи из заполненных."""

        entries = {}
        for row in rows:
            entry = TimesheetEntryMapper.to_domain(row)
            if entry is not None:
                entries[row.employee_id] = entry
        return Timesheet(
            Period(header.year, header.month),
            header.shift_norm,
            tuple(row.employee_id for row in rows),
            entries,
            header.revision,
            header.closed,
        )

    @staticmethod
    def to_orm(timesheet: Timesheet, row: TimesheetRow | None = None) -> TimesheetRow:
        """Создаёт или обновляет шапку; строки переносит TimesheetEntryMapper."""

        if row is None:
            row = TimesheetRow(year=timesheet.period.year, month=timesheet.period.month)
        row.shift_norm = timesheet.shift_norm
        row.revision = timesheet.revision
        row.closed = timesheet.closed
        return row

"""Преобразование заполненной строки табеля."""

from payroll.db.models import TimesheetEntryRow
from payroll.models import TimesheetEntry


class TimesheetEntryMapper:
    """Отличает отсутствующий ввод от явно заданных нулей."""

    @staticmethod
    def to_domain(row: TimesheetEntryRow) -> TimesheetEntry | None:
        """Возвращает None для незаполненной строки."""

        if row.worked_shifts is None:
            return None
        return TimesheetEntry(
            row.employee_id, row.worked_shifts, row.sick_days, row.vacation_days
        )

    @staticmethod
    def to_orm(
        entry: TimesheetEntry | None, timesheet_id: int, employee_id: int
    ) -> TimesheetEntryRow:
        """Создаёт строку; для незаполненной записи оставляет числа равными NULL."""

        return TimesheetEntryRow(
            timesheet_id=timesheet_id,
            employee_id=employee_id,
            worked_shifts=entry.worked_shifts if entry is not None else None,
            sick_days=entry.sick_days if entry is not None else None,
            vacation_days=entry.vacation_days if entry is not None else None,
        )

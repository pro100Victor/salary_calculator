"""Контракт и реализации репозитория: timesheet."""

from abc import ABC, abstractmethod

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from payroll.db.locking import lock_period
from payroll.db.mapping.timesheet import TimesheetMapper
from payroll.db.mapping.timesheet_entry import TimesheetEntryMapper
from payroll.db.models import TimesheetEntryRow, TimesheetRow
from payroll.models import Period, Timesheet


class TimesheetRepository(ABC):
    """Определяет обязательные операции хранилища табелей."""

    @abstractmethod
    def save(self, timesheet: Timesheet) -> None:
        """Сохраняет табель за один месяц."""

    @abstractmethod
    def get(self, period: Period) -> Timesheet:
        """Возвращает табель за выбранный месяц."""

    @abstractmethod
    def contains(self, period: Period) -> bool:
        """Проверяет существование табеля за выбранный месяц."""


class InMemoryTimesheetRepository(TimesheetRepository):
    """Хранит месячные табели в словаре по периоду."""

    def __init__(self) -> None:
        """Создаёт пустое хранилище табелей."""

        self._items: dict[Period, Timesheet] = {}

    def save(self, timesheet: Timesheet) -> None:
        """Сохраняет табель в оперативной памяти."""

        self._items[timesheet.period] = timesheet

    def get(self, period: Period) -> Timesheet:
        """Возвращает существующий табель."""

        try:
            return self._items[period]
        except KeyError as error:
            raise LookupError(f"табель за {period} не найден") from error

    def contains(self, period: Period) -> bool:
        """Сообщает, существует ли табель за период."""

        return period in self._items


class SqlTimesheetRepository(TimesheetRepository):
    """Сохраняет табель целиком; чтение блокирует строку шапки."""

    def __init__(self, session: Session) -> None:
        """Принимает Session текущей операции."""

        self._session = session

    def save(self, timesheet: Timesheet) -> Timesheet:
        """Создаёт табель или перезаписывает строки по текущему состоянию."""

        lock_period(self._session, timesheet.period)
        header = self._session.execute(
            select(TimesheetRow)
            .where(
                TimesheetRow.year == timesheet.period.year,
                TimesheetRow.month == timesheet.period.month,
            )
            .with_for_update()
        ).scalar_one_or_none()
        if header is None:
            header = TimesheetMapper.to_orm(timesheet)
            self._session.add(header)
            self._session.flush()
        else:
            TimesheetMapper.to_orm(timesheet, header)
            self._session.execute(
                delete(TimesheetEntryRow).where(
                    TimesheetEntryRow.timesheet_id == header.timesheet_id
                )
            )
        for employee_id in timesheet.employee_ids:
            entry = timesheet.entries.get(employee_id)
            self._session.add(
                TimesheetEntryMapper.to_orm(entry, header.timesheet_id, employee_id)
            )
        self._session.flush()
        return timesheet

    def get(self, period: Period) -> Timesheet:
        """Возвращает табель, блокируя шапку от параллельной правки."""

        lock_period(self._session, period)
        header = self._session.execute(
            select(TimesheetRow)
            .where(TimesheetRow.year == period.year, TimesheetRow.month == period.month)
            .with_for_update()
        ).scalar_one_or_none()
        if header is None:
            raise LookupError(f"табель за {period} не найден")
        rows = (
            self._session.execute(
                select(TimesheetEntryRow)
                .where(TimesheetEntryRow.timesheet_id == header.timesheet_id)
                .order_by(TimesheetEntryRow.employee_id)
            )
            .scalars()
            .all()
        )
        return TimesheetMapper.to_domain(header, rows)

    def contains(self, period: Period) -> bool:
        """Проверяет существование табеля за период."""

        lock_period(self._session, period)
        return bool(
            self._session.execute(
                select(func.count())
                .select_from(TimesheetRow)
                .where(
                    TimesheetRow.year == period.year, TimesheetRow.month == period.month
                )
            ).scalar_one()
        )

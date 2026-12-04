"""Контракт и реализации репозитория: calendar_norm."""

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from payroll.db.locking import lock_period
from payroll.db.models import CalendarNormRow, TimesheetRow
from payroll.models import Period


class CalendarNormRepository(ABC):
    """Определяет обязательные операции хранилища норм календаря."""

    @abstractmethod
    def get(self, period: Period) -> int | None:
        """Возвращает сохранённую норму или None, если она не задана."""

    @abstractmethod
    def set(self, period: Period, shifts: int) -> None:
        """Сохраняет норму для периода."""


class InMemoryCalendarNormRepository(CalendarNormRepository):
    """Хранит нормы в словаре по периоду."""

    def __init__(self) -> None:
        """Создаёт пустой словарь нормативов."""

        self._items: dict[Period, int] = {}

    def get(self, period: Period) -> int | None:
        """Возвращает норму периода или None."""

        return self._items.get(period)

    def set(self, period: Period, shifts: int) -> None:
        """Сохраняет норму периода."""

        self._items[period] = shifts


class SqlCalendarNormRepository(CalendarNormRepository):
    """Хранит переопределения нормы; отсутствие записи означает будни."""

    def __init__(self, session: Session) -> None:
        """Принимает Session текущей операции."""

        self._session = session

    def get(self, period: Period) -> int | None:
        """Возвращает сохранённую норму или None, если она не задана."""

        lock_period(self._session, period)
        row = self._session.execute(
            select(CalendarNormRow).where(
                CalendarNormRow.year == period.year,
                CalendarNormRow.month == period.month,
            )
        ).scalar_one_or_none()
        return None if row is None else row.shifts

    def set(self, period: Period, shifts: int) -> None:
        """Создаёт или обновляет норму для периода."""

        lock_period(self._session, period)
        existing = self._session.execute(
            select(TimesheetRow.timesheet_id).where(
                TimesheetRow.year == period.year, TimesheetRow.month == period.month
            )
        ).scalar_one_or_none()
        if existing is not None:
            raise ValueError("после создания табеля норму смен менять нельзя")

        row = self._session.execute(
            select(CalendarNormRow)
            .where(
                CalendarNormRow.year == period.year,
                CalendarNormRow.month == period.month,
            )
            .with_for_update()
        ).scalar_one_or_none()
        if row is None:
            self._session.add(
                CalendarNormRow(year=period.year, month=period.month, shifts=shifts)
            )
        else:
            row.shifts = shifts
        self._session.flush()

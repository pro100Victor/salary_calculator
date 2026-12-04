"""Контракт и реализации репозитория: statement."""

from abc import ABC, abstractmethod

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from payroll.db.locking import lock_period
from payroll.db.mapping.payroll_result import PayrollResultMapper
from payroll.db.mapping.statement import StatementMapper
from payroll.db.models import StatementResultRow, StatementRow
from payroll.models import PayrollStatement, Period


class StatementRepository(ABC):
    """Определяет обязательные операции хранилища ведомостей."""

    @abstractmethod
    def save(self, statement: PayrollStatement) -> None:
        """Сохраняет проверенную расчётную ведомость."""

    @abstractmethod
    def get(self, period: Period) -> PayrollStatement:
        """Возвращает ведомость за выбранный месяц."""

    @abstractmethod
    def contains(self, period: Period) -> bool:
        """Проверяет наличие ранее сформированной ведомости."""


class InMemoryStatementRepository(StatementRepository):
    """Хранит ведомости в оперативной памяти по месяцам."""

    def __init__(self) -> None:
        """Создаёт пустое хранилище ведомостей."""

        self._items: dict[Period, PayrollStatement] = {}

    def save(self, statement: PayrollStatement) -> None:
        """Сохраняет подтверждённую ведомость."""

        self._items[statement.period] = statement

    def get(self, period: Period) -> PayrollStatement:
        """Возвращает ведомость за расчётный месяц."""

        try:
            return self._items[period]
        except KeyError as error:
            raise LookupError(f"ведомость за {period} не найдена") from error

    def contains(self, period: Period) -> bool:
        """Сообщает, существует ли ведомость за период."""

        return period in self._items


class SqlStatementRepository(StatementRepository):
    """Заменяет ведомость целиком: проверка прошла — данные зафиксированы."""

    def __init__(self, session: Session) -> None:
        """Принимает Session текущей операции."""

        self._session = session

    def save(self, statement: PayrollStatement) -> PayrollStatement:
        """Создаёт или перезаписывает ведомость вместе со всеми строками."""

        lock_period(self._session, statement.period)
        header = self._session.execute(
            select(StatementRow)
            .where(
                StatementRow.year == statement.period.year,
                StatementRow.month == statement.period.month,
            )
            .with_for_update()
        ).scalar_one_or_none()
        if header is None:
            header = StatementMapper.to_orm(statement)
            self._session.add(header)
            self._session.flush()
        else:
            StatementMapper.to_orm(statement, header)
            self._session.execute(
                delete(StatementResultRow).where(
                    StatementResultRow.statement_id == header.statement_id
                )
            )
        for result in statement.results:
            self._session.add(PayrollResultMapper.to_orm(result, header.statement_id))
        self._session.flush()
        return statement

    def get(self, period: Period) -> PayrollStatement:
        """Возвращает ведомость за период или поднимает знакомую ошибку."""

        lock_period(self._session, period)
        header = self._session.execute(
            select(StatementRow).where(
                StatementRow.year == period.year, StatementRow.month == period.month
            )
        ).scalar_one_or_none()
        if header is None:
            raise LookupError(f"ведомость за {period} не найдена")
        rows = (
            self._session.execute(
                select(StatementResultRow)
                .where(StatementResultRow.statement_id == header.statement_id)
                .order_by(StatementResultRow.employee_id)
            )
            .scalars()
            .all()
        )
        return StatementMapper.to_domain(header, rows)

    def contains(self, period: Period) -> bool:
        """Проверяет существование ведомости за период."""

        lock_period(self._session, period)
        return bool(
            self._session.execute(
                select(func.count())
                .select_from(StatementRow)
                .where(
                    StatementRow.year == period.year, StatementRow.month == period.month
                )
            ).scalar_one()
        )

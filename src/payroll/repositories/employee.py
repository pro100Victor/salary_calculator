"""Контракт и реализации репозитория: employee."""

from abc import ABC, abstractmethod
from dataclasses import replace

from sqlalchemy import select
from sqlalchemy.orm import Session

from payroll.db.mapping.employee import EmployeeMapper
from payroll.db.models import EmployeeRow
from payroll.models import Employee


class EmployeeRepository(ABC):
    """Определяет операции хранения сотрудников независимо от реализации."""

    @abstractmethod
    def save(self, employee: Employee) -> Employee:
        """Сохраняет карточку; при ID = 0 назначает новый идентификатор."""

    @abstractmethod
    def get(self, employee_id: int) -> Employee:
        """Возвращает карточку или поднимает LookupError."""

    @abstractmethod
    def list_all(self) -> list[Employee]:
        """Возвращает все карточки сотрудников."""

    def find_by_inn(self, inn: str) -> Employee | None:
        """Находит карточку по ИНН или возвращает None."""

        return next((item for item in self.list_all() if item.inn == inn), None)


class InMemoryEmployeeRepository(EmployeeRepository):
    """Хранит неизменяемые карточки в словаре по идентификатору."""

    def __init__(self) -> None:
        """Создаёт пустое хранилище и счётчик идентификаторов."""

        self._items: dict[int, Employee] = {}
        self._next_id = 1

    def save(self, employee: Employee) -> Employee:
        """Назначает ID новой карточке и сохраняет её."""

        duplicate = self.find_by_inn(employee.inn)
        if duplicate is not None and (
            employee.employee_id == 0 or duplicate.employee_id != employee.employee_id
        ):
            raise ValueError("сотрудник с таким ИНН уже существует")
        if employee.employee_id == 0:
            employee = replace(employee, employee_id=self._next_id)
        self._items[employee.employee_id] = employee
        self._next_id = max(self._next_id, employee.employee_id + 1)
        return employee

    def get(self, employee_id: int) -> Employee:
        """Находит карточку по идентификатору."""

        try:
            return self._items[employee_id]
        except KeyError as error:
            raise LookupError(f"сотрудник с ID {employee_id} не найден") from error

    def list_all(self) -> list[Employee]:
        """Возвращает карточки по возрастанию идентификатора."""

        return sorted(self._items.values(), key=lambda item: item.employee_id)


class SqlEmployeeRepository(EmployeeRepository):
    """Хранит карточки в PostgreSQL; идентификатор назначает база."""

    def __init__(self, session: Session) -> None:
        """Принимает Session текущей операции."""

        self._session = session

    def save(self, employee: Employee) -> Employee:
        """Вставляет новую карточку или обновляет существующую по ID."""

        if employee.employee_id:
            row = self._session.get(EmployeeRow, employee.employee_id)
            if row is None:
                raise LookupError(f"сотрудник с ID {employee.employee_id} не найден")
            EmployeeMapper.to_orm(employee, row)
        else:
            row = EmployeeMapper.to_orm(employee)
            self._session.add(row)
        self._session.flush()
        return EmployeeMapper.to_domain(row)

    def get(self, employee_id: int) -> Employee:
        """Находит сотрудника по идентификатору или сообщает об отсутствии."""

        row = self._session.get(EmployeeRow, employee_id)
        if row is None:
            raise LookupError(f"сотрудник с ID {employee_id} не найден")
        return EmployeeMapper.to_domain(row)

    def list_all(self) -> list[Employee]:
        """Возвращает все карточки по возрастанию идентификатора."""

        rows = (
            self._session.execute(select(EmployeeRow).order_by(EmployeeRow.employee_id))
            .scalars()
            .all()
        )
        return [EmployeeMapper.to_domain(row) for row in rows]

    def find_by_inn(self, inn: str) -> Employee | None:
        """Ищет карточку по ИНН; возвращает None, если ИНН свободен."""

        row = self._session.execute(
            select(EmployeeRow).where(EmployeeRow.inn == inn)
        ).scalar_one_or_none()
        return None if row is None else EmployeeMapper.to_domain(row)

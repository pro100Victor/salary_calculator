"""Контракт и реализации репозитория: position."""

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from payroll.db.mapping.position import PositionMapper
from payroll.db.models import PositionRow
from payroll.models import Position


class PositionRepository(ABC):
    """Определяет обязательные операции хранилища должностей."""

    @abstractmethod
    def save(self, position: Position) -> Position:
        """Создаёт должность или обновляет тариф по имени."""

    @abstractmethod
    def get(self, name: str) -> Position:
        """Находит должность по имени; при отсутствии — LookupError."""

    @abstractmethod
    def list_all(self) -> list[Position]:
        """Возвращает все должности."""


class InMemoryPositionRepository(PositionRepository):
    """Хранит должности в словаре по имени."""

    def __init__(self) -> None:
        """Создаёт пустой справочник должностей."""

        self._items: dict[str, Position] = {}

    def save(self, position: Position) -> Position:
        """Добавляет или обновляет должность."""

        self._items[position.name.casefold()] = position
        return position

    def get(self, name: str) -> Position:
        """Находит должность по имени."""

        try:
            return self._items[name.strip().casefold()]
        except KeyError as error:
            raise LookupError(f"должность {name} не найдена") from error

    def list_all(self) -> list[Position]:
        """Возвращает все должности."""

        return list(self._items.values())


class SqlPositionRepository(PositionRepository):
    """Сохраняет должности; повторное имя обновляет тариф."""

    def __init__(self, session: Session) -> None:
        """Принимает Session текущей операции."""

        self._session = session

    def save(self, position: Position) -> Position:
        """Вставляет новую должность или обновляет ставки существующей."""

        row = self._session.get(PositionRow, position.name)
        if row is None:
            self._session.add(PositionMapper.to_orm(position))
        else:
            PositionMapper.to_orm(position, row)
        self._session.flush()
        return position

    def get(self, name: str) -> Position:
        """Находит должность без учёта регистра и крайних пробелов."""

        key = name.strip().casefold()
        for position in self.list_all():
            if position.name.casefold() == key:
                return position
        raise LookupError(f"должность «{name}» не найдена")

    def list_all(self) -> list[Position]:
        """Возвращает все должности по алфавиту."""

        rows = (
            self._session.execute(select(PositionRow).order_by(PositionRow.name))
            .scalars()
            .all()
        )
        return [PositionMapper.to_domain(row) for row in rows]

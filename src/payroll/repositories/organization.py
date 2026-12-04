"""Контракт и реализации репозитория: organization."""

from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

from payroll.db.mapping.organization import OrganizationMapper
from payroll.db.models import OrganizationRow
from payroll.models import Organization


class OrganizationRepository(ABC):
    """Определяет обязательные операции хранилища реквизитов."""

    @abstractmethod
    def get(self) -> Organization:
        """Возвращает реквизиты; при отсутствии поднимает LookupError."""

    @abstractmethod
    def save(self, organization: Organization) -> Organization:
        """Создаёт или обновляет единственные реквизиты предприятия."""


class InMemoryOrganizationRepository(OrganizationRepository):
    """Хранит реквизиты в переменной процесса."""

    def __init__(self) -> None:
        """Создаёт пустую конфигурацию предприятия."""

        self._organization: Organization | None = None

    def get(self) -> Organization:
        """Возвращает реквизиты или требует первоначальной настройки."""

        if self._organization is None:
            raise LookupError("сначала настройте организацию")
        return self._organization

    def save(self, organization: Organization) -> Organization:
        """Сохраняет реквизиты предприятия."""

        self._organization = organization
        return organization


class SqlOrganizationRepository(OrganizationRepository):
    """Хранит единственные реквизиты предприятия."""

    def __init__(self, session: Session) -> None:
        """Принимает Session текущей операции."""

        self._session = session

    def get(self) -> Organization:
        """Возвращает реквизиты или требует первоначальной настройки."""

        row = self._session.get(OrganizationRow, 1)
        if row is None:
            raise LookupError("сначала настройте организацию")
        return OrganizationMapper.to_domain(row)

    def save(self, organization: Organization) -> Organization:
        """Создаёт или обновляет единственную строку реквизитов."""

        row = self._session.get(OrganizationRow, 1)
        if row is None:
            self._session.add(OrganizationMapper.to_orm(organization))
        else:
            OrganizationMapper.to_orm(organization, row)
        self._session.flush()
        return organization

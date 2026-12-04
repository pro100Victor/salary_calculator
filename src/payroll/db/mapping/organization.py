"""Маппер OrganizationMapper."""

from payroll.db.models import (
    OrganizationRow,
)
from payroll.models import (
    Organization,
)


class OrganizationMapper:
    """Преобразует ORM-данные в предметные модели без открытой Session."""

    @staticmethod
    def to_domain(row: OrganizationRow) -> Organization:
        """Собирает доменную модель реквизитов из ORM-ряда."""

        return Organization(row.name, row.inn, row.kpp or "", row.address)

    @staticmethod
    def to_orm(
        organization: Organization, row: OrganizationRow | None = None
    ) -> OrganizationRow:
        """Создаёт или обновляет реквизиты; пустой КПП записывает как NULL."""

        if row is None:
            row = OrganizationRow(id=1)
        row.name = organization.name
        row.inn = organization.inn
        row.kpp = organization.kpp or None
        row.address = organization.address
        return row

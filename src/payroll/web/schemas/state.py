"""Данные ответа главной страницы."""

from pydantic import BaseModel

from payroll.web.schemas.employee import EmployeeResponse
from payroll.web.schemas.organization import OrganizationResponse
from payroll.web.schemas.position import PositionResponse


class DirectoryResponse(BaseModel):
    """Возвращает справочники без режима хранения."""

    organization: OrganizationResponse | None
    positions: list[PositionResponse]
    employees: list[EmployeeResponse]


class StateResponse(DirectoryResponse):
    """Возвращает справочники и режим хранения для главной страницы."""

    storage_mode: str

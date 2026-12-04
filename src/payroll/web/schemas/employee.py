"""Данные формы employee."""

from datetime import date

from pydantic import BaseModel, ConfigDict, StrictInt


class EmployeeInput(BaseModel):
    """Принимает только объявленные поля формы."""

    model_config = ConfigDict(extra="forbid")

    full_name: str
    inn: str
    position: str
    hire_date: date
    experience_years: StrictInt


class EmployeeResponse(BaseModel):
    """Возвращает карточку сотрудника с вычисляемым статусом."""

    employee_id: int
    full_name: str
    inn: str
    position: str
    hire_date: str
    experience_years: int
    rate_per_shift: str
    dismissal_date: str | None
    status: str


class EmployeeShortResponse(BaseModel):
    """Возвращает сотрудника внутри результата расчёта, без статуса."""

    employee_id: int
    full_name: str
    inn: str
    position: str
    hire_date: str
    experience_years: int
    rate_per_shift: str
    dismissal_date: str | None

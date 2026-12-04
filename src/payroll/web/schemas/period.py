"""Данные ответов экрана расчётного периода."""

from pydantic import BaseModel

from payroll.web.schemas.employee import EmployeeShortResponse


class PeriodResponse(BaseModel):
    """Возвращает расчётный период."""

    year: int
    month: int


class TimesheetEntryResponse(BaseModel):
    """Возвращает строку табеля одного сотрудника."""

    employee_id: int
    worked_shifts: int
    sick_days: int
    vacation_days: int


class TimesheetResponse(BaseModel):
    """Возвращает табель периода; ключи entries приходят строками."""

    period: PeriodResponse
    shift_norm: int
    employee_ids: list[int]
    entries: dict[str, TimesheetEntryResponse]
    revision: int
    closed: bool


class PayrollResultResponse(BaseModel):
    """Возвращает результат расчёта зарплаты одного сотрудника."""

    employee: EmployeeShortResponse
    worked_shifts: int
    sick_days: int
    vacation_days: int
    accrued: str
    tax: str
    amount_to_pay: str


class PayrollStatementResponse(BaseModel):
    """Возвращает ведомость с итогами и признаком актуальности."""

    period: PeriodResponse
    organization_name: str
    results: list[PayrollResultResponse]
    source_revision: int
    total_accrued: str
    total_tax: str
    total_to_pay: str
    is_current: bool


class PeriodViewResponse(BaseModel):
    """Возвращает состояние экрана периода целиком."""

    period: PeriodResponse
    norm: int
    timesheet: TimesheetResponse | None
    statement: PayrollStatementResponse | None

"""Представления состояния для экранов; чтение не создаёт табели."""

from payroll.application.services import ApplicationServices
from payroll.models import Employee, Period
from payroll.web.schemas.employee import EmployeeResponse
from payroll.web.schemas.organization import OrganizationResponse
from payroll.web.schemas.period import (
    PeriodResponse,
    PeriodViewResponse,
    PayrollStatementResponse,
    TimesheetResponse,
)
from payroll.web.schemas.position import PositionResponse
from payroll.web.schemas.state import DirectoryResponse
from payroll.web.serialization import to_json


def employee_response(item: Employee) -> EmployeeResponse:
    """Собирает ответ сотрудника с вычисляемым статусом."""

    return EmployeeResponse.model_validate({**to_json(item), "status": item.status})


def directory_view(services: ApplicationServices) -> DirectoryResponse:
    """Возвращает реквизиты, должности и сотрудников с серверными ставками."""

    try:
        organization = services.organization.get_organization()
    except LookupError:
        organization = None
    return DirectoryResponse(
        organization=(
            OrganizationResponse.model_validate(to_json(organization))
            if organization is not None
            else None
        ),
        positions=[
            PositionResponse.model_validate(to_json(item))
            for item in services.organization.list_positions()
        ],
        employees=[
            employee_response(item) for item in services.employees.get_all_employees()
        ],
    )


def period_view(services: ApplicationServices, period: Period) -> PeriodViewResponse:
    """Возвращает табель и ведомость с итогами и признаком устаревания."""

    try:
        timesheet = services.timesheets.get(period)
    except LookupError:
        timesheet = None
    try:
        statement = services.payroll.get_statement(period)
    except LookupError:
        statement = None
    statement_data = None
    if statement is not None:
        statement_data = PayrollStatementResponse.model_validate(
            {
                **to_json(statement),
                "total_accrued": str(statement.total_accrued),
                "total_tax": str(statement.total_tax),
                "total_to_pay": str(statement.total_to_pay),
                "is_current": services.payroll.is_current(period),
            }
        )
    return PeriodViewResponse(
        period=PeriodResponse.model_validate(to_json(period)),
        norm=timesheet.shift_norm
        if timesheet
        else services.calendar.get_norm(period),
        timesheet=(
            TimesheetResponse.model_validate(to_json(timesheet))
            if timesheet is not None
            else None
        ),
        statement=statement_data,
    )

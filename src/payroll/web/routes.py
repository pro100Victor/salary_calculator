"""Команды экранов: ввод → сервис → JSON, без формул и SQL."""

from fastapi import APIRouter, Depends, Request

from payroll.models import Period
from payroll.web.dependencies import Services, require_login
from payroll.web.schemas.calculation import CalculationInput
from payroll.web.schemas.dismissal import DismissalInput
from payroll.web.schemas.employee import EmployeeInput, EmployeeResponse
from payroll.web.schemas.entry import EntryInput
from payroll.web.schemas.norm import NormInput
from payroll.web.schemas.organization import OrganizationInput, OrganizationResponse
from payroll.web.schemas.period import PeriodViewResponse
from payroll.web.schemas.position import PositionInput, PositionResponse
from payroll.web.schemas.rate import RateResponse
from payroll.web.schemas.state import StateResponse
from payroll.web.serialization import to_json
from payroll.web.validation import checked
from payroll.web.views import directory_view, employee_response, period_view

router = APIRouter(prefix="/api", dependencies=[Depends(require_login)])


def read_period(year: int, month: int) -> Period:
    """Передаёт год и месяц валидаторам модели с именами полей формы."""

    checked("year", lambda: Period.validate_year(year))
    checked("month", lambda: Period.validate_month(month))
    return Period(year, month)


@router.get("/state", response_model=StateResponse)
def state(services: Services, request: Request) -> StateResponse:
    """Возвращает справочники и режим хранения для главной страницы."""

    return StateResponse(
        **directory_view(services).model_dump(),
        storage_mode=request.app.state.provider.storage_mode,
    )


@router.put("/organization", response_model=OrganizationResponse)
def organization(
    data: OrganizationInput, services: Services
) -> OrganizationResponse:
    """Сохраняет реквизиты с общими для CLI и веба правилами."""

    service = services.organization
    checked("name", lambda: service.validate_name(data.name))
    checked("inn", lambda: service.validate_inn(data.inn))
    checked("kpp", lambda: service.validate_kpp(data.kpp, data.inn))
    checked("address", lambda: service.validate_address(data.address))
    return OrganizationResponse.model_validate(
        to_json(service.set_organization(**data.model_dump()))
    )


@router.put("/positions", response_model=PositionResponse)
def position(data: PositionInput, services: Services) -> PositionResponse:
    """Добавляет или обновляет тариф существующим сервисом организации."""

    service = services.organization
    service.get_organization()
    checked("name", lambda: service.validate_position_name(data.name))
    checked("base_rate", lambda: service.validate_base_rate(data.base_rate))
    checked(
        "seniority_percent",
        lambda: service.validate_seniority_percent(data.seniority_percent),
    )
    return PositionResponse.model_validate(
        to_json(service.set_position(**data.model_dump()))
    )


@router.get("/rate", response_model=RateResponse)
def rate(position: str, experience_years: int, services: Services) -> RateResponse:
    """Показывает ставку с сервера без повторения формулы в JavaScript."""

    checked("position", lambda: services.organization.get_position(position))
    checked(
        "experience_years",
        lambda: services.organization.validate_experience_years(experience_years),
    )
    return RateResponse(
        rate_per_shift=str(
            services.organization.rate_for(position, experience_years)
        )
    )


def validate_employee(
    data: EmployeeInput, services: Services, employee_id: int | None = None
) -> None:
    """Связывает поля формы с публичными валидаторами сервисов и моделей."""

    service = services.employees
    old = service.get_employee_by_id(employee_id) if employee_id is not None else None
    checked("full_name", lambda: service.validate_full_name(data.full_name))
    checked(
        "inn", lambda: service.validate_inn(data.inn.strip(), except_id=employee_id)
    )
    checked("position", lambda: services.organization.get_position(data.position))
    checked(
        "hire_date",
        lambda: service.validate_hire_date(
            data.hire_date, old.dismissal_date if old else None
        ),
    )
    checked(
        "experience_years",
        lambda: services.organization.validate_experience_years(data.experience_years),
    )


@router.post("/employees", status_code=201, response_model=EmployeeResponse)
def add_employee(
    data: EmployeeInput, services: Services
) -> EmployeeResponse:
    """Создаёт карточку; окончательная проверка остаётся в сервисе."""

    services.organization.get_organization()
    validate_employee(data, services)
    employee = services.employees.add_employee(**data.model_dump())
    return employee_response(employee)


@router.put("/employees/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: int, data: EmployeeInput, services: Services
) -> EmployeeResponse:
    """Редактирует карточку с сохранением серверного расчёта ставки."""

    validate_employee(data, services, employee_id)
    employee = services.employees.update_employee(
        employee_id, **data.model_dump()
    )
    return employee_response(employee)


@router.post("/employees/{employee_id}/dismiss", response_model=EmployeeResponse)
def dismiss_employee(
    employee_id: int, data: DismissalInput, services: Services
) -> EmployeeResponse:
    """Увольняет сотрудника, не удаляя его историю."""

    checked(
        "dismissal_date",
        lambda: services.employees.validate_dismissal_date(
            employee_id, data.dismissal_date
        ),
    )
    employee = services.employees.dismiss_employee(employee_id, data.dismissal_date)
    return employee_response(employee)


@router.get("/periods/{year}/{month}", response_model=PeriodViewResponse)
def get_period(
    year: int, month: int, services: Services
) -> PeriodViewResponse:
    """Загружает выбранный период без создания данных."""

    return period_view(services, read_period(year, month))


@router.put("/periods/{year}/{month}/norm", response_model=PeriodViewResponse)
def norm(
    year: int, month: int, data: NormInput, services: Services
) -> PeriodViewResponse:
    """Меняет норму только до создания табеля, как в существующем CLI."""

    period = read_period(year, month)
    try:
        services.timesheets.get(period)
    except LookupError:
        pass
    else:
        raise ValueError("табель уже создан; норма периода зафиксирована")
    checked("shifts", lambda: services.calendar.validate_norm(period, data.shifts))
    services.calendar.set_norm(period, data.shifts)
    return period_view(services, period)


@router.post("/periods/{year}/{month}/timesheet", response_model=PeriodViewResponse)
def generate(year: int, month: int, services: Services) -> PeriodViewResponse:
    """Формирует табель по пересечению месяца с датами работы сотрудников."""

    period = read_period(year, month)
    services.organization.get_organization()
    services.timesheets.generate(period)
    return period_view(services, period)


@router.put(
    "/periods/{year}/{month}/entries/{employee_id}",
    response_model=PeriodViewResponse,
)
def fill(
    year: int, month: int, employee_id: int, data: EntryInput, services: Services
) -> PeriodViewResponse:
    """Сохраняет одну строку; при ошибке остальные строки не меняются."""

    period = read_period(year, month)
    sheet = services.timesheets.get(period)
    if sheet.closed:
        raise ValueError("расчётный период закрыт")
    checked("worked_shifts", lambda: sheet.validate_days(data.worked_shifts))
    checked(
        "sick_days", lambda: sheet.validate_days(data.sick_days, data.worked_shifts)
    )
    checked(
        "vacation_days",
        lambda: sheet.validate_days(
            data.vacation_days, data.worked_shifts + data.sick_days
        ),
    )
    services.timesheets.fill(period, employee_id, **data.model_dump())
    return period_view(services, period)


@router.post("/periods/{year}/{month}/statement", response_model=PeriodViewResponse)
def calculate(
    year: int, month: int, data: CalculationInput, services: Services
) -> PeriodViewResponse:
    """Запускает существующее расчётное ядро с явным подтверждением перерасчёта."""

    period = read_period(year, month)
    services.payroll.calculate_period(period, data.replace_existing)
    return period_view(services, period)


@router.post("/periods/{year}/{month}/close", response_model=PeriodViewResponse)
def close(year: int, month: int, services: Services) -> PeriodViewResponse:
    """Закрывает период через проверку актуальности ведомости в PayrollService."""

    period = read_period(year, month)
    services.payroll.close_period(period)
    return period_view(services, period)

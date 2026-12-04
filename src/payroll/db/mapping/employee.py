"""Маппер EmployeeMapper."""

from payroll.db.models import (
    EmployeeRow,
)
from payroll.models import (
    Employee,
)


class EmployeeMapper:
    """Преобразует ORM-данные в предметные модели без открытой Session."""

    @staticmethod
    def to_domain(row: EmployeeRow) -> Employee:
        """Собирает кадровую карточку из ORM-ряда."""

        return Employee(
            row.employee_id,
            row.full_name,
            row.inn,
            row.position,
            row.hire_date,
            row.experience_years,
            row.rate_per_shift,
            row.dismissal_date,
        )

    @staticmethod
    def to_orm(employee: Employee, row: EmployeeRow | None = None) -> EmployeeRow:
        """Создаёт или обновляет ORM-карточку, сохраняя выданный базой ID."""

        if row is None:
            row = EmployeeRow()
            if employee.employee_id != 0:
                row.employee_id = employee.employee_id

        row.full_name = employee.full_name
        row.inn = employee.inn
        row.position = employee.position
        row.hire_date = employee.hire_date
        row.experience_years = employee.experience_years
        row.rate_per_shift = employee.rate_per_shift
        row.dismissal_date = employee.dismissal_date
        return row

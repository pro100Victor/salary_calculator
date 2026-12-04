"""Преобразование исторического снимка расчётного листка."""

from payroll.db.models import StatementResultRow
from payroll.models import Employee, PayrollResult


class PayrollResultMapper:
    """Читает снимок карточки, не подменяя его текущим сотрудником."""

    @staticmethod
    def to_domain(row: StatementResultRow) -> PayrollResult:
        """Собирает персональный расчёт из строки ведомости."""

        snapshot = Employee(
            row.employee_id,
            row.full_name,
            row.inn,
            row.position,
            row.hire_date,
            row.experience_years,
            row.rate_per_shift,
            row.dismissal_date,
        )
        return PayrollResult(
            snapshot,
            row.worked_shifts,
            row.sick_days,
            row.vacation_days,
            row.accrued,
            row.tax,
            row.amount_to_pay,
        )

    @staticmethod
    def to_orm(result: PayrollResult, statement_id: int) -> StatementResultRow:
        """Создаёт строку ведомости из исторического снимка сотрудника."""

        employee = result.employee
        return StatementResultRow(
            statement_id=statement_id,
            employee_id=employee.employee_id,
            full_name=employee.full_name,
            inn=employee.inn,
            position=employee.position,
            hire_date=employee.hire_date,
            experience_years=employee.experience_years,
            rate_per_shift=employee.rate_per_shift,
            dismissal_date=employee.dismissal_date,
            worked_shifts=result.worked_shifts,
            sick_days=result.sick_days,
            vacation_days=result.vacation_days,
            accrued=result.accrued,
            tax=result.tax,
            amount_to_pay=result.amount_to_pay,
        )

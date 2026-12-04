"""Данные ответа rate."""

from pydantic import BaseModel


class RateResponse(BaseModel):
    """Возвращает ставку за смену, рассчитанную на сервере."""

    rate_per_shift: str

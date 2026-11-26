"""Автотесты формы бронирования: позитивный, негативный и тест на дефект BUG-01."""

from datetime import date, timedelta

import pytest
from playwright.sync_api import Page, expect

SUCCESS_TEXT = "Бронирование создано."
FORM_ERROR_TEXT = "Проверьте, пожалуйста, заполнение формы."

# Базовый набор валидных значений. Тест переопределяет только проверяемые поля.
VALID_BOOKING = {
    "room": "small",
    "start_time": "10:00",
    "end_time": "11:00",
    "participants": "2",
    "name": "Тест",
    "email": "test@company.ru",
}


def tomorrow() -> str:
    """Завтрашняя дата в формате ГГГГ-ММ-ДД.

    С будущей датой результат теста не зависит от времени запуска.
    """
    return (date.today() + timedelta(days=1)).isoformat()


def submit_booking(page: Page, base_url: str, **overrides: str) -> dict:
    """Открывает страницу, заполняет форму и отправляет её.
    Именованные аргументы заменяют значения из VALID_BOOKING.
    Возвращает словарь отправленных значений.
    """
    data = {**VALID_BOOKING, "date": tomorrow(), **overrides}

    # Недоступная страница - ошибка окружения, а не дефект приложения.
    # Здесь RuntimeError, а не assert: тест дефекта помечен
    # xfail(raises=AssertionError) и засчитал бы AssertionError как ожидаемое падение.
    response = page.goto(base_url, wait_until="domcontentloaded")
    if response is None or not response.ok:
        raise RuntimeError(f"Страница бронирования недоступна: {base_url}")

    page.locator("#room").select_option(data["room"])
    page.locator("#date").fill(data["date"])
    page.locator("#start-time").fill(data["start_time"])
    page.locator("#end-time").fill(data["end_time"])
    page.locator("#participants").fill(data["participants"])
    page.locator("#name").fill(data["name"])
    page.locator("#email").fill(data["email"])
    page.get_by_role("button", name="Забронировать").click()

    # Ждём результата отправки: блок статуса получает класс success или error.
    # Если этого не произошло, wait_for падает с TimeoutError.
    page.locator("#form-status.success, #form-status.error").wait_for()
    return data


def test_successful_booking(page: Page, base_url: str):
    """ТЕСТ-1: Позитивный сценарий на граничных значениях: 30 минут, 4 участника в «Малой»."""
    booking = submit_booking(page, base_url, end_time="10:30", participants="4")

    status = page.locator("#form-status")
    expect(status).to_contain_text(SUCCESS_TEXT)
    for expected in ("Малая", booking["date"], "10:00–10:30", booking["name"]):
        expect(status).to_contain_text(expected)
    expect(page.locator(".field.has-error")).to_have_count(0)


def test_invalid_booking(page: Page, base_url: str):
    """ТЕСТ-2: Негативный сценарий: 5 участников в «Малой» при вместимости 4."""
    submit_booking(page, base_url, participants="5")

    expect(page.locator('[data-error-for="participants"]')).to_have_text(
        "В комнате максимум 4 участника."
    )
    # Ошибка должна быть только у одного поля.
    expect(page.locator(".field.has-error")).to_have_count(1)
    expect(page.locator("#form-status")).to_have_text(FORM_ERROR_TEXT)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-01: бронь на 29 минут принимается при минимальной длительности 30 минут",
    raises=AssertionError,
)
def test_discovered_defect(page: Page, base_url: str):
    """ТЕСТ-3: BUG-01: бронь на 29 минут должна отклоняться, минимальная длительность 30 минут."""
    submit_booking(page, base_url, end_time="10:29")

    expect(page.locator("#form-status")).to_have_text(FORM_ERROR_TEXT)
    expect(page.locator('[data-error-for="endTime"]')).not_to_be_empty()

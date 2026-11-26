# Запуск автотестов

Нужен Docker с Docker Compose v2. Из корня репозитория:

```bash
docker compose run --build --rm tests
```

Один тест:

```bash
docker compose run --rm tests python -m pytest tests/test_booking.py::test_invalid_booking
```

Без Docker:

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m pytest
```

Отчёт сохраняется в `artifacts/junit.xml`, снимки экрана и trace упавших тестов — в `artifacts/browser/`.

## Окружение

| | |
|---|---|
| ОС | Ubuntu 24.04.5 LTS в контейнере, хост — Windows 11 Pro |
| Браузер | Chromium 156.0.8078.4, headless |
| Python | 3.12.3 |
| Playwright | 1.64.1 |
| pytest | 8.3.5 |
| Docker | 29.2.1, Compose 5.1.0 |

## Результат

Прогон 26.11.2026:

```
tests/test_booking.py ..x                                                [ 75%]
tests/test_smoke.py .                                                    [100%]

XFAIL tests/test_booking.py::test_discovered_defect[chromium] - BUG-01: бронь на 29 минут принимается при минимальной длительности 30 минут
======================== 3 passed, 1 xfailed in 11.35s =========================
```

| Тест | Что проверяет | Итог |
|---|---|---|
| `test_booking_page_is_available` | Страница открывается. Тест из каркаса | passed |
| `test_successful_booking` | Бронь создаётся: «Малая», 4 участника, 30 минут | passed |
| `test_invalid_booking` | 5 участников в «Малой» — ошибка | passed |
| `test_discovered_defect` | Бронь на 29 минут должна отклоняться | xfailed, BUG-01 |

`test_discovered_defect` помечен `xfail`: он проверяет правильное поведение и падает из-за BUG-01. Когда дефект исправят, прогон станет красным (`strict=True`), и метку нужно будет снять. Ошибки окружения под метку не попадают: она срабатывает только на `AssertionError`.

# Banking77 LLM — интеллектуальная классификация банковских обращений

## О проекте

Проект демонстрирует полный жизненный цикл LLM-приложения для автоматической маршрутизации обращений клиентов банковской поддержки

Пользователь системы — специалист службы клиентской поддержки

На вход система принимает обращение на английском языке, на выходе возвращает бизнес-категорию, статус обработки и технические параметры запроса

Выбран путь А — локальная языковая модель Qwen2.5:3b-instruct через Ollama

Платные API, подписки и GPU не требуются

## Архитектура

```mermaid
flowchart TD
    A[BANKING77] --> B[Подготовка данных]
    B --> C[Eval Dataset]
    C --> D[LLM-эксперименты]
    D --> E[MLflow]
    D --> F[Pipeline и Airflow]
    F --> G{Quality Gate}
    G -->|PASSED| H[Активный релиз]
    G -->|FAILED| I[Блокировка публикации]
    H --> J[FastAPI]
    J --> K[Пользовательский интерфейс]
    J --> L[Мониторинг]
    L --> M[Rollback]
    J --> N[Docker]
```

## Результаты экспериментов

| Версия | Accuracy | F1-macro | Quality Gate |
|---|---:|---:|---|
| Baseline | 0.667 | 0.622 | FAILED |
| Candidate | 0.600 | 0.471 | FAILED |
| Candidate v2 | 0.867 | 0.867 | PASSED |
| Candidate v2 Guarded | 0.867 | 0.867 | PASSED |

Итоговая версия: candidate_v2_guarded

Порог accuracy — 0.80, минимальная точность на пограничных случаях — 4 из 6, обработка невалидных запросов — 100%

Результаты получены на наборе из 17 проверочных случаев

Подробнее: [сравнение метрик](artifacts/metrics_comparison.csv)

## Данные

Используется открытый датасет [BANKING77](https://huggingface.co/datasets/PolyAI/banking77) от PolyAI

Источник: Casanueva et al., Efficient Intent Detection with Dual Sentence Encoders, 2020

Лицензия датасета: CC BY 4.0

Исходные 77 категорий объединены в девять бизнес-категорий. Дополнительно предусмотрен результат other для неподходящих запросов

В репозитории сохранены исходные данные, подготовленные выборки, правила классификации и журнал внесенных изменений

## Требования к окружению

- Python 3.10
- Ollama
- Docker Desktop для контейнеризированного запуска
- 8 ГБ оперативной памяти
- Несколько гигабайт свободного места на диске

MLflow, Airflow и Docker допускается запускать последовательно для экономии ресурсов

## Быстрый запуск

Все команды выполняются из корня репозитория

### Получение модели

Установить Ollama с официального сайта https://ollama.com/

Запустить Ollama и загрузить модель:

```bash
ollama pull qwen2.5:3b-instruct
```

Если Ollama не запущена, выполнить в отдельном терминале:

```bash
ollama serve
```

### Запуск через Python

```bash
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-api.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

На macOS вместо python3.10 можно использовать python3, если он соответствует версии Python 3.10

- Интерфейс: http://127.0.0.1:8000/
- Swagger: http://127.0.0.1:8000/docs

Настройки сервиса определяются переменными окружения. Пример конфигурации находится в `.env.example`

### Запуск через Docker Desktop

При работающей Ollama выполнить:

```bash
docker build -t banking77-api:1.0 .
docker run -d --name banking77-api -p 127.0.0.1:8001:8000 banking77-api:1.0
```

- Интерфейс: http://127.0.0.1:8001/
- Swagger: http://127.0.0.1:8001/docs

Контейнер обращается к локальной Ollama через host.docker.internal

Проверка состояния:

```bash
docker ps
curl http://127.0.0.1:8001/health
```

Остановка:

```bash
docker stop banking77-api
docker rm banking77-api
```

Для Linux без Docker Desktop предусмотрен обычный локальный запуск через Python

## API

| Метод | Эндпоинт | Назначение |
|---|---|---|
| GET | /health | Проверка сервиса |
| GET | /version | Информация об активном релизе |
| POST | /predict | Классификация обращения |

Пример запроса:

```bash
curl -X POST http://127.0.0.1:8001/predict \
  -H "Content-Type: application/json" \
  -d '{"text":"My debit card was stolen yesterday."}'
```

Ответ содержит:

- request_id — уникальный идентификатор запроса
- category — бизнес-категорию
- status — статус обработки
- version и model — версию классификатора и идентификатор модели
- latency_ms — время обработки
- input_tokens и output_tokens — ресурсные показатели

HTTP 422 используется для некорректного ввода, HTTP 503 — при недоступности релиза или ошибке модели

## Воспроизведение экспериментов

Установить полное окружение:

```bash
python -m pip install -r requirements.txt
```

В VS Code выбрать созданное виртуальное окружение в качестве ядра Jupyter

Ноутбуки выполняются из корня проекта:

- 01_eda.ipynb — анализ и подготовка данных
- 02_evaluation.ipynb — формирование Eval Dataset и Quality Gate
- 03_model_experiments.ipynb — сравнение версий
- 04_mlflow.ipynb — регистрация экспериментов
- 05_pipeline.ipynb — пайплайн и Airflow
- 06_api.ipynb — сервис, контейнеризация, мониторинг и тесты

Подготовленные данные и результаты уже включены в репозиторий, поэтому для запуска готового сервиса повторно выполнять ноутбуки не требуется

## MLflow

Для восстановления экспериментов выполнить регистрационные ячейки ноутбука 04_mlflow.ipynb после установки полного окружения

Запуск интерфейса:

```bash
python start_mlflow.py
```

Адрес: http://127.0.0.1:5000

Эксперимент: banking77-classification

Сведения об исходных запусках сохранены в artifacts/mlflow_runs.csv. При восстановлении экспериментов будут созданы новые run ID

## Pipeline

Запуск полного цикла оценки и публикации:

```bash
python -m pipeline.workflow all --version candidate_v2_guarded --run-id reproduction_001
```

Проверка блокировки baseline:

```bash
python -m pipeline.workflow all --version baseline --run-id reproduction_baseline_001
```

Для baseline ожидается неуспешная валидация

Повтор с тем же идентификатором и неизменными входными данными использует сохраненные результаты оценки

## Airflow

Airflow устанавливается в отдельное виртуальное окружение:

```bash
python3.10 -m venv .airflow_venv

.airflow_venv/bin/python -m pip install "apache-airflow==2.10.5" --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.10.txt"

export AIRFLOW_HOME="$PWD/.airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__CORE__EXECUTOR=SequentialExecutor
export PROJECT_PYTHON="$PWD/.venv/bin/python"

.airflow_venv/bin/airflow db migrate
```

Запуск DAG:

```bash
.airflow_venv/bin/airflow dags test banking77_release --conf '{"version":"candidate_v2_guarded","run_id":"reproduction_airflow_001"}'
```

Проверка истории запусков:

```bash
.airflow_venv/bin/airflow dags reserialize
.airflow_venv/bin/airflow dags list-runs -d banking77_release
```

## Тестирование и CI

```bash
python -m pip install -r requirements-ci.txt
python -m pytest -q
```

Локально пройдено 10 автоматических тестов

GitHub Actions запускает тесты и Quality Gate при изменении репозитория

Для CI не требуются Ollama, модель, GPU и ключи доступа

## Мониторинг и безопасность

Сервис журналирует идентификаторы запросов, категории, версии, статусы, задержки и токены без сохранения исходных текстов обращений

Проверяется ограничение длины ввода до 2000 символов и применяется механизм защиты от ряда известных форм Prompt Injection

Пустые и обнаруженные подозрительные запросы обрабатываются до вызова LLM

Порог системных ошибок — 5%, P95 задержки — 10 секунд при достаточном количестве наблюдений

Для оценки качества после выпуска предусмотрена последующая ручная проверка выборки классифицированных обращений и пополнение регрессионного набора

Ресурсные показатели доступны в artifacts/monitoring_metrics.json

Логи контейнера:

```bash
docker logs banking77-api
```

## Rollback

Переключение на предыдущий допустимый релиз:

```bash
python -m pipeline.rollback --run-id guarded_001
```

Восстановление выбранного релиза:

```bash
python -m pipeline.rollback --run-id airflow_guarded_001
```

Проверка активной версии:

```bash
curl http://127.0.0.1:8000/version
```

После переключения необходимо повторить smoke-test. Для Docker нужно пересобрать образ с обновленной конфигурацией релиза и перезапустить контейнер

## Известные ограничения

- Модель предназначена для обращений на английском языке
- Eval Dataset включает 17 специально отобранных случаев и использовался при итерациях над промптом
- Полученные метрики не являются независимой оценкой качества на всей совокупности банковских обращений
- Защитный механизм не гарантирует обнаружение всех видов Prompt Injection
- Задержки зависят от оборудования и состояния загрузки модели
- Мониторинг проверен на небольшом количестве учебных запросов
- Тест отката подтверждает переключение между двумя релизами одной защищенной версии классификатора
- Сервис не выполняет банковские операции и не предназначен для промышленного использования

## Артефакты проекта

- [Паспорт проекта](project_passport.md)
- [Метрики экспериментов](artifacts/metrics_comparison.csv)
- [MLflow runs](artifacts/mlflow_runs.csv)
- [История Airflow](artifacts/airflow_runs.json)
- [Docker Smoke Test](artifacts/docker_smoke_test.json)
- [Результаты автоматических тестов](artifacts/test_results.txt)
- [Метрики мониторинга](artifacts/monitoring_metrics.json)
- [Digest модели](artifacts/model_info.json)

# Система пользовательских опросов (UGC) на Django

## Описание

Высоконагруженная система для создания и прохождения опросов с поддержкой миллионов пользователей и опросов.

## Требования по нагрузке

- **Опросов:** 1 000 000
- **Вопросов:** 15 000 000 (15 на опрос)
- **Вариантов ответов:** 75 000 000 (5 на вопрос)
- **Пользователей:** 15 000 000
- **Прохождений опросов:** 75 000 000 (5 на пользователя)
- **Ответов пользователей:** 1 125 000 000

## Архитектура моделей данных

### 1. Survey (Опрос)

Основная модель опроса.

**Поля:**
- `title` - название опроса
- `author` - автор (ForeignKey на User)
- `created_at` - дата создания
- `updated_at` - дата обновления
- `is_active` - активен ли опрос
- `description` - описание опроса

**Индексы:**
- `(author, -created_at)` - для быстрой выборки опросов автора
- `(is_active, -created_at)` - для выборки активных опросов

**Методы:**
- `get_questions_ordered()` - получить вопросы в правильном порядке
- `get_statistics()` - получить статистику по опросу

### 2. Question (Вопрос)

Модель вопроса в опросе.

**Поля:**
- `survey` - опрос (ForeignKey)
- `text` - текст вопроса
- `order` - порядок отображения
- `is_active` - активен ли вопрос
- `question_type` - тип вопроса (single/multiple choice)
- `created_at` - дата создания

**Индексы:**
- `(survey, order)` - для быстрой сортировки вопросов
- `(survey, is_active, order)` - для выборки активных вопросов

**Уникальность:**
- `(survey, order)` - уникальность порядка в рамках опроса

**Методы:**
- `get_answers_ordered()` - получить варианты ответов в порядке
- `get_answer_statistics()` - получить статистику по ответам

### 3. AnswerChoice (Вариант ответа)

Модель варианта ответа на вопрос.

**Поля:**
- `question` - вопрос (ForeignKey)
- `text` - текст варианта
- `order` - порядок отображения
- `is_active` - активен ли вариант
- `created_at` - дата создания

**Индексы:**
- `(question, order)` - для быстрой сортировки вариантов
- `(question, is_active, order)` - для выборки активных вариантов

**Уникальность:**
- `(question, order)` - уникальность порядка в рамках вопроса

### 4. UserSurveyProgress (Прогресс пользователя)

Модель для отслеживания прогресса прохождения опроса.

**Поля:**
- `user` - пользователь (ForeignKey)
- `survey` - опрос (ForeignKey)
- `current_question` - текущий вопрос (ForeignKey, nullable)
- `started_at` - начало прохождения
- `completed_at` - завершение прохождения

**Индексы:**
- `(user, survey)` - для быстрого поиска прогресса
- `(survey, completed_at)` - для статистики по опросу
- `(user, completed_at)` - для истории пользователя

**Уникальность:**
- `(user, survey)` - один пользователь проходит опрос один раз

**Методы:**
- `is_completed` - property для проверки завершения
- `completion_time` - property для времени прохождения
- `get_next_question()` - получить следующий неотвеченный вопрос
- `mark_completed()` - отметить опрос как завершенный

### 5. UserAnswer (Ответ пользователя)

Модель ответа пользователя на вопрос.

**Поля:**
- `user` - пользователь (ForeignKey)
- `progress` - прогресс прохождения (ForeignKey)
- `question` - вопрос (ForeignKey)
- `answer` - выбранный вариант (ForeignKey)
- `answered_at` - время ответа

**Индексы:**
- `(user, question)` - для проверки наличия ответа
- `(progress, question)` - для получения ответов пользователя
- `(question, answer)` - для статистики по вопросу
- `(answered_at)` - для временного анализа

## Основные Views

### 1. `get_survey_question(request, survey_id)`

**Назначение:** Получить следующий вопрос для пользователя в опросе.

**Алгоритм:**
1. Получить или создать прогресс пользователя
2. Проверить, не завершен ли опрос
3. Найти следующий неотвеченный вопрос
4. Получить варианты ответов
5. Вернуть данные в JSON

**Возвращает:**
```json
{
  "status": "in_progress",
  "question_id": 123,
  "question_text": "Ты любишь буратту с помидорами?",
  "question_number": 1,
  "total_questions": 15,
  "question_type": "single",
  "answers": [
    {"id": 1, "text": "Да", "order": 0},
    {"id": 2, "text": "Нет", "order": 1},
    {"id": 3, "text": "У меня непереносимость лактозы", "order": 2}
  ],
  "progress_percentage": 6.67,
  "answered_questions": 1
}
```

**Оптимизации:**
- `select_related('author')` для загрузки автора за один запрос
- `get_or_create()` для атомарного создания прогресса
- Использование методов модели для переиспользования логики

### 2. `get_specific_question(request, survey_id, question_order)`

**Назначение:** Получить конкретный вопрос по номеру.

**Оптимизации:**
- Кеширование структуры вопроса на 1 час
- `Prefetch` для эффективной загрузки вариантов ответов
- Ключ кеша: `survey_{survey_id}_question_{question_order}`

### 3. `submit_answer(request, survey_id, question_id)`

**Назначение:** Сохранить ответ пользователя.

**Принимает POST JSON:**
```json
{
  "answer_ids": [1]  // или [1, 2, 3] для multiple choice
}
```

**Логика:**
- Проверка существования ответа
- Удаление старых ответов при изменении
- Создание новых записей ответов
- Поддержка множественного выбора

### 4. `get_survey_statistics(request, survey_id)`

**Назначение:** Получить статистику по опросу (только для автора).

**Возвращает:**
- Общая статистика опроса
- Статистика по каждому вопросу
- Популярные ответы
- Среднее время прохождения

## Оптимизации для высоких нагрузок

### 1. Индексы базы данных

Все внешние ключи и поля для сортировки проиндексированы:
- Композитные индексы для частых запросов
- Уникальные индексы для предотвращения дубликатов

### 2. ORM оптимизации

- `select_related()` для связей один-к-одному и многие-к-одному
- `prefetch_related()` для связей один-ко-многим и многие-ко-многим
- `Prefetch` объекты для кастомной загрузки связанных данных
- `only()` и `defer()` для выборочной загрузки полей (где необходимо)

### 3. Кеширование

- Кеширование структуры вопросов (не меняется часто)
- Время жизни кеша: 1 час
- Инвалидация кеша при изменении вопросов

### 4. Батчинг и агрегация

- `annotate()` для подсчета связанных объектов
- `aggregate()` для вычисления статистики
- Групповые операции вместо циклов

### 5. Архитектурные решения

**Денормализация:** `UserSurveyProgress.current_question` для быстрого доступа

**Атомарность:** `get_or_create()` для предотвращения race conditions

**Пагинация:** В будущем можно добавить для списков опросов

### 6. Масштабирование базы данных

Рекомендации для продакшена:

**Партиционирование:**
- `UserAnswer` по `answered_at` (по месяцам/годам)
- `UserSurveyProgress` по `started_at`

**Репликация:**
- Master для записи
- Slaves для чтения (статистика, просмотр опросов)

**Шардирование:**
- По `user_id` для таблиц с ответами
- По `survey_id` для опросов и вопросов

### 7. Кеширование на уровне приложения

```python
# Redis/Memcached для:
- Структуры опросов (редко меняются)
- Статистики (обновляется раз в N минут)
- Списков активных опросов
```

### 8. Асинхронные задачи

Celery для тяжелых операций:
- Подсчет статистики
- Экспорт данных
- Отправка уведомлений

### 9. Мониторинг запросов

```python
# Django Debug Toolbar для development
# django-silk для production
# Логирование медленных запросов (> 100ms)
```

## Примеры использования

### Создание опроса

```python
from django.contrib.auth.models import User
from .models import Survey, Question, AnswerChoice

# Создать опрос
author = User.objects.get(username='admin')
survey = Survey.objects.create(
    title='Овощи',
    author=author,
    description='Опрос о предпочтениях в овощах'
)

# Добавить вопросы
q1 = Question.objects.create(
    survey=survey,
    text='Ты любишь буратту с помидорами?',
    order=0,
    question_type='single'
)

# Добавить варианты ответов
AnswerChoice.objects.create(question=q1, text='Да', order=0)
AnswerChoice.objects.create(question=q1, text='Нет', order=1)
AnswerChoice.objects.create(question=q1, text='У меня непереносимость лактозы', order=2)
```

### Прохождение опроса (через API)

```bash
# Получить первый вопрос
curl -X GET http://localhost:8000/surveys/1/question/

# Ответить на вопрос
curl -X POST http://localhost:8000/surveys/1/question/123/answer/ \
  -H "Content-Type: application/json" \
  -d '{"answer_ids": [1]}'

# Получить следующий вопрос
curl -X GET http://localhost:8000/surveys/1/question/
```

### Получение статистики

```python
survey = Survey.objects.get(id=1)

# Общая статистика
stats = survey.get_statistics()
print(f"Завершено: {stats['total_completions']}")
print(f"Среднее время: {stats['avg_completion_time']} сек")

# Статистика по вопросу
question = survey.questions.first()
answer_stats = question.get_answer_statistics()
for stat in answer_stats:
    print(f"{stat['answer_text']}: {stat['percentage']}%")
```

## Установка и настройка

### 1. Добавить в INSTALLED_APPS

```python
INSTALLED_APPS = [
    ...
    'surveys',  # название вашего приложения
]
```

### 2. Настроить URL

```python
# urls.py проекта
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('surveys/', include('surveys.urls')),
]
```

### 3. Настроить кеш

```python
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
    }
}
```

### 4. Применить миграции

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Создать суперпользователя

```bash
python manage.py createsuperuser
```

## Тестирование производительности

### Генерация тестовых данных

```python
# management/commands/generate_test_data.py
from django.core.management.base import BaseCommand
from surveys.models import Survey, Question, AnswerChoice
from django.contrib.auth.models import User
import random

class Command(BaseCommand):
    def handle(self, *args, **options):
        # Создать пользователей
        users = []
        for i in range(10000):
            user = User.objects.create_user(f'user{i}', f'user{i}@test.com')
            users.append(user)
        
        # Создать опросы
        for i in range(1000):
            author = random.choice(users)
            survey = Survey.objects.create(
                title=f'Опрос {i}',
                author=author
            )
            
            # Создать вопросы
            for j in range(15):
                question = Question.objects.create(
                    survey=survey,
                    text=f'Вопрос {j}',
                    order=j
                )
                
                # Создать ответы
                for k in range(5):
                    AnswerChoice.objects.create(
                        question=question,
                        text=f'Ответ {k}',
                        order=k
                    )
```

### Нагрузочное тестирование

```bash
# Использовать locust или ab для нагрузочного тестирования
locust -f locustfile.py --host=http://localhost:8000
```

## Безопасность

- Все views требуют аутентификации (`@login_required`)
- Проверка прав доступа для статистики (только автор)
- Валидация входных данных
- Защита от SQL injection (Django ORM)
- CSRF защита для POST запросов


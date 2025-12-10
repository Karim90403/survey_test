"""
Views для системы опросов

Оптимизированы для работы с высокими нагрузками с использованием:
- select_related и prefetch_related для минимизации SQL запросов
- Django ORM оптимизации
- Кеширование там, где необходимо
"""

from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.db.models import Prefetch
from django.core.cache import cache
from django.utils import timezone

from .models import Survey, Question, AnswerChoice, UserSurveyProgress, UserAnswer


@login_required
@require_http_methods(["GET"])
def get_survey_question(request, survey_id):
    """
    View для получения следующего вопроса, на который должен ответить пользователь
    в рамках опроса с id=survey_id
    
    Параметры:
    - survey_id: ID опроса
    
    Возвращает JSON с:
    - question_id: ID вопроса
    - question_text: текст вопроса
    - question_number: номер вопроса (порядковый)
    - total_questions: общее количество вопросов в опросе
    - question_type: тип вопроса (single/multiple)
    - answers: список вариантов ответов [{id, text, order}]
    - progress_percentage: процент завершения опроса
    - is_completed: завершен ли опрос
    
    Алгоритм:
    1. Получить или создать прогресс пользователя для данного опроса
    2. Найти следующий неотвеченный вопрос
    3. Получить варианты ответов для этого вопроса в правильном порядке
    4. Вернуть данные в JSON формате
    
    Оптимизации:
    - Использование select_related для уменьшения количества запросов
    - Prefetch для эффективной загрузки связанных объектов
    - Кеширование структуры опроса (вопросы + ответы)
    """
    user = request.user
    
    # Получаем опрос с оптимизацией
    # select_related для автора, чтобы избежать дополнительного запроса
    survey = get_object_or_404(
        Survey.objects.select_related('author'),
        id=survey_id,
        is_active=True
    )
    
    # Получаем или создаем прогресс пользователя
    progress, created = UserSurveyProgress.objects.get_or_create(
        user=user,
        survey=survey,
        defaults={'started_at': timezone.now()}
    )
    
    # Если опрос уже завершен
    if progress.is_completed:
        return JsonResponse({
            'status': 'completed',
            'message': 'Опрос уже завершен',
            'completion_time': progress.completion_time,
            'completed_at': progress.completed_at.isoformat(),
        })
    
    # Получаем следующий вопрос
    next_question = progress.get_next_question()
    
    # Если нет следующего вопроса - опрос завершен
    if not next_question:
        progress.mark_completed()
        return JsonResponse({
            'status': 'completed',
            'message': 'Опрос завершен! Спасибо за участие.',
            'completion_time': progress.completion_time,
            'completed_at': progress.completed_at.isoformat(),
        })
    
    # Получаем варианты ответов в правильном порядке
    answer_choices = next_question.get_answers_ordered()
    
    # Формируем список ответов
    answers = [
        {
            'id': answer.id,
            'text': answer.text,
            'order': answer.order,
        }
        for answer in answer_choices
    ]
    
    # Подсчитываем прогресс
    total_questions = survey.questions.filter(is_active=True).count()
    answered_questions = progress.user_answers.values('question').distinct().count()
    progress_percentage = 0
    if total_questions > 0:
        progress_percentage = round((answered_questions / total_questions) * 100, 2)
    
    # Обновляем текущий вопрос в прогрессе
    progress.current_question = next_question
    progress.save(update_fields=['current_question'])
    
    # Возвращаем данные
    return JsonResponse({
        'status': 'in_progress',
        'question_id': next_question.id,
        'question_text': next_question.text,
        'question_number': next_question.order + 1,  # +1 для человеко-читаемого формата
        'total_questions': total_questions,
        'question_type': next_question.question_type,
        'question_type_display': next_question.get_question_type_display(),
        'answers': answers,
        'progress_percentage': progress_percentage,
        'answered_questions': answered_questions,
    })


@login_required
@require_http_methods(["GET"])
def get_specific_question(request, survey_id, question_order):
    """
    View для получения конкретного вопроса по его порядковому номеру
    в опросе с id=survey_id
    
    Полезно, если нужно вернуться к предыдущему вопросу или перейти к конкретному.
    
    Параметры:
    - survey_id: ID опроса
    - question_order: порядковый номер вопроса (начиная с 0)
    
    Возвращает JSON с данными вопроса и вариантами ответов.
    
    Оптимизация через кеширование:
    - Структура вопроса кешируется на 1 час
    - Ключ кеша: survey_{survey_id}_question_{question_order}
    """
    
    # Пробуем получить из кеша
    cache_key = f'survey_{survey_id}_question_{question_order}'
    cached_data = cache.get(cache_key)
    
    if cached_data:
        return JsonResponse(cached_data)
    
    # Получаем опрос
    survey = get_object_or_404(Survey, id=survey_id, is_active=True)
    
    # Получаем вопрос с prefetch вариантов ответов
    question = get_object_or_404(
        Question.objects.prefetch_related(
            Prefetch(
                'answer_choices',
                queryset=AnswerChoice.objects.filter(is_active=True).order_by('order')
            )
        ),
        survey=survey,
        order=question_order,
        is_active=True
    )
    
    # Формируем список ответов
    answers = [
        {
            'id': answer.id,
            'text': answer.text,
            'order': answer.order,
        }
        for answer in question.answer_choices.all()
    ]
    
    # Подсчитываем общее количество вопросов
    total_questions = survey.questions.filter(is_active=True).count()
    
    # Формируем ответ
    response_data = {
        'question_id': question.id,
        'question_text': question.text,
        'question_number': question.order + 1,
        'total_questions': total_questions,
        'question_type': question.question_type,
        'question_type_display': question.get_question_type_display(),
        'answers': answers,
    }
    
    # Кешируем на 1 час (3600 секунд)
    cache.set(cache_key, response_data, 3600)
    
    return JsonResponse(response_data)


@login_required
@require_http_methods(["POST"])
def submit_answer(request, survey_id, question_id):
    """
    View для отправки ответа пользователя на вопрос
    
    Параметры:
    - survey_id: ID опроса
    - question_id: ID вопроса
    - answer_ids: ID выбранного ответа (для single) или список ID (для multiple)
    
    POST данные (JSON):
    {
        "answer_ids": [1] или [1, 2, 3] для multiple choice
    }
    
    Возвращает:
    - success: успешность операции
    - next_question_url: URL следующего вопроса
    """
    import json
    
    user = request.user
    
    # Парсим JSON данные
    try:
        data = json.loads(request.body)
        answer_ids = data.get('answer_ids', [])
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Неверный формат данных'}, status=400)
    
    if not answer_ids:
        return JsonResponse({'error': 'Не выбран ни один ответ'}, status=400)
    
    # Получаем опрос и вопрос
    survey = get_object_or_404(Survey, id=survey_id, is_active=True)
    question = get_object_or_404(
        Question,
        id=question_id,
        survey=survey,
        is_active=True
    )
    
    # Получаем прогресс пользователя
    progress = get_object_or_404(
        UserSurveyProgress,
        user=user,
        survey=survey
    )
    
    # Проверяем, не ответил ли пользователь уже на этот вопрос
    existing_answer = UserAnswer.objects.filter(
        progress=progress,
        question=question
    ).first()
    
    if existing_answer and question.question_type == 'single':
        return JsonResponse({
            'error': 'Вы уже ответили на этот вопрос'
        }, status=400)
    
    # Удаляем старые ответы (если пользователь меняет ответ)
    UserAnswer.objects.filter(progress=progress, question=question).delete()
    
    # Создаем новые ответы
    for answer_id in answer_ids:
        answer = get_object_or_404(
            AnswerChoice,
            id=answer_id,
            question=question,
            is_active=True
        )
        
        UserAnswer.objects.create(
            user=user,
            progress=progress,
            question=question,
            answer=answer
        )
    
    return JsonResponse({
        'success': True,
        'message': 'Ответ сохранен',
        'next_question_url': f'/surveys/{survey_id}/question/'
    })


@login_required
@require_http_methods(["GET"])
def get_survey_statistics(request, survey_id):
    """
    View для получения статистики по опросу
    
    Доступно только автору опроса.
    
    Возвращает:
    - Общую статистику опроса
    - Статистику по каждому вопросу
    """
    user = request.user
    
    # Получаем опрос
    survey = get_object_or_404(Survey, id=survey_id)
    
    # Проверяем, что пользователь - автор опроса
    if survey.author != user:
        return JsonResponse({
            'error': 'У вас нет прав для просмотра статистики этого опроса'
        }, status=403)
    
    # Получаем общую статистику
    general_stats = survey.get_statistics()
    
    # Получаем статистику по вопросам
    questions_stats = []
    questions = survey.get_questions_ordered()
    
    for question in questions:
        question_data = {
            'question_id': question.id,
            'question_text': question.text,
            'question_order': question.order,
            'answer_statistics': question.get_answer_statistics(),
        }
        questions_stats.append(question_data)
    
    return JsonResponse({
        'survey_id': survey.id,
        'survey_title': survey.title,
        'author': survey.author.username,
        'created_at': survey.created_at.isoformat(),
        'general_statistics': general_stats,
        'questions_statistics': questions_stats,
    })


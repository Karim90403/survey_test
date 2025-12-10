"""
URL маршруты для системы опросов
"""

from django.urls import path
from . import views

app_name = 'surveys'

urlpatterns = [
    # Получить следующий вопрос в опросе
    path(
        '<int:survey_id>/question/',
        views.get_survey_question,
        name='get_survey_question'
    ),
    
    # Получить конкретный вопрос по порядковому номеру
    path(
        '<int:survey_id>/question/<int:question_order>/',
        views.get_specific_question,
        name='get_specific_question'
    ),
    
    # Отправить ответ на вопрос
    path(
        '<int:survey_id>/question/<int:question_id>/answer/',
        views.submit_answer,
        name='submit_answer'
    ),
    
    # Получить статистику по опросу (только для автора)
    path(
        '<int:survey_id>/statistics/',
        views.get_survey_statistics,
        name='survey_statistics'
    ),
]


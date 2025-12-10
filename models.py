"""
Модели данных для системы пользовательских опросов (UGC)

Архитектура спроектирована с учетом высоких нагрузок:
- 1 000 000 опросов
- 15 000 000 вопросов (15 на опрос)
- 75 000 000 вариантов ответов (5 на вопрос)
- 15 000 000 пользователей
- 75 000 000 прохождений опросов
- 1 125 000 000 ответов пользователей
"""

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db.models import Count, Avg, F, Q
from django.utils import timezone


class Survey(models.Model):
    """
    Модель опроса
    
    Поля:
    - title: название опроса
    - author: автор опроса (может создавать и редактировать)
    - created_at: дата создания
    - is_active: активен ли опрос для прохождения
    - description: опциональное описание опроса
    """
    title = models.CharField(max_length=255, verbose_name="Название опроса")
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_surveys',
        verbose_name="Автор"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    description = models.TextField(blank=True, verbose_name="Описание")
    
    class Meta:
        verbose_name = "Опрос"
        verbose_name_plural = "Опросы"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['author', '-created_at']),
            models.Index(fields=['is_active', '-created_at']),
        ]
    
    def __str__(self):
        return self.title
    
    def get_questions_ordered(self):
        """Получить вопросы в правильном порядке"""
        return self.questions.filter(is_active=True).order_by('order')
    
    def get_statistics(self):
        """
        Получить статистику по опросу
        
        Возвращает:
        - total_completions: количество завершенных прохождений
        - total_started: количество начатых прохождений
        - avg_completion_time: среднее время прохождения в секундах
        - completion_rate: процент завершения
        """
        from django.db.models import Count, Avg, ExpressionWrapper, F, FloatField
        
        completions = self.user_progress.filter(completed_at__isnull=False)
        started = self.user_progress.all()
        
        total_completions = completions.count()
        total_started = started.count()
        
        # Среднее время прохождения
        avg_time = completions.annotate(
            duration=ExpressionWrapper(
                F('completed_at') - F('started_at'),
                output_field=models.DurationField()
            )
        ).aggregate(avg_duration=Avg('duration'))
        
        avg_completion_time = None
        if avg_time['avg_duration']:
            avg_completion_time = avg_time['avg_duration'].total_seconds()
        
        completion_rate = 0
        if total_started > 0:
            completion_rate = (total_completions / total_started) * 100
        
        return {
            'total_completions': total_completions,
            'total_started': total_started,
            'avg_completion_time': avg_completion_time,
            'completion_rate': completion_rate,
        }


class Question(models.Model):
    """
    Модель вопроса в опросе
    
    Поля:
    - survey: опрос, к которому относится вопрос
    - text: текст вопроса
    - order: порядок отображения вопроса (автор может менять)
    - is_active: активен ли вопрос
    - question_type: тип вопроса (single choice, multiple choice)
    """
    
    QUESTION_TYPE_CHOICES = [
        ('single', 'Один вариант ответа'),
        ('multiple', 'Несколько вариантов ответа'),
    ]
    
    survey = models.ForeignKey(
        Survey,
        on_delete=models.CASCADE,
        related_name='questions',
        verbose_name="Опрос"
    )
    text = models.TextField(verbose_name="Текст вопроса")
    order = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Порядок"
    )
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    question_type = models.CharField(
        max_length=20,
        choices=QUESTION_TYPE_CHOICES,
        default='single',
        verbose_name="Тип вопроса"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    
    class Meta:
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"
        ordering = ['survey', 'order']
        indexes = [
            models.Index(fields=['survey', 'order']),
            models.Index(fields=['survey', 'is_active', 'order']),
        ]
        # Уникальность комбинации опрос + порядок
        unique_together = [['survey', 'order']]
    
    def __str__(self):
        return f"{self.survey.title} - Вопрос {self.order}: {self.text[:50]}"
    
    def get_answers_ordered(self):
        """Получить варианты ответов в правильном порядке"""
        return self.answer_choices.filter(is_active=True).order_by('order')
    
    def get_answer_statistics(self):
        """
        Получить статистику по ответам на вопрос
        
        Возвращает список с информацией о каждом варианте ответа:
        - answer_text: текст ответа
        - count: количество выборов
        - percentage: процент от всех ответов
        """
        from django.db.models import Count
        
        total_answers = self.user_answers.count()
        
        answer_stats = self.answer_choices.annotate(
            answer_count=Count('user_answers')
        ).values('id', 'text', 'order', 'answer_count')
        
        result = []
        for answer in answer_stats:
            percentage = 0
            if total_answers > 0:
                percentage = (answer['answer_count'] / total_answers) * 100
            
            result.append({
                'answer_text': answer['text'],
                'count': answer['answer_count'],
                'percentage': round(percentage, 2),
                'order': answer['order'],
            })
        
        return sorted(result, key=lambda x: x['count'], reverse=True)


class AnswerChoice(models.Model):
    """
    Модель варианта ответа на вопрос
    
    Поля:
    - question: вопрос, к которому относится вариант
    - text: текст варианта ответа
    - order: порядок отображения (автор может менять)
    - is_active: активен ли вариант
    """
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='answer_choices',
        verbose_name="Вопрос"
    )
    text = models.CharField(max_length=500, verbose_name="Текст ответа")
    order = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Порядок"
    )
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    
    class Meta:
        verbose_name = "Вариант ответа"
        verbose_name_plural = "Варианты ответов"
        ordering = ['question', 'order']
        indexes = [
            models.Index(fields=['question', 'order']),
            models.Index(fields=['question', 'is_active', 'order']),
        ]
        # Уникальность комбинации вопрос + порядок
        unique_together = [['question', 'order']]
    
    def __str__(self):
        return f"{self.question.text[:30]} - {self.text}"


class UserSurveyProgress(models.Model):
    """
    Модель прогресса пользователя в опросе
    
    Отслеживает, какие опросы пользователь начал и завершил,
    а также на каком вопросе находится.
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='survey_progress',
        verbose_name="Пользователь"
    )
    survey = models.ForeignKey(
        Survey,
        on_delete=models.CASCADE,
        related_name='user_progress',
        verbose_name="Опрос"
    )
    current_question = models.ForeignKey(
        Question,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='user_current_progress',
        verbose_name="Текущий вопрос"
    )
    started_at = models.DateTimeField(auto_now_add=True, verbose_name="Начало прохождения")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Завершение")
    
    class Meta:
        verbose_name = "Прогресс пользователя"
        verbose_name_plural = "Прогресс пользователей"
        # Один пользователь может проходить опрос только один раз
        unique_together = [['user', 'survey']]
        indexes = [
            models.Index(fields=['user', 'survey']),
            models.Index(fields=['survey', 'completed_at']),
            models.Index(fields=['user', 'completed_at']),
        ]
    
    def __str__(self):
        status = "Завершен" if self.completed_at else "В процессе"
        return f"{self.user.username} - {self.survey.title} ({status})"
    
    @property
    def is_completed(self):
        """Проверка, завершен ли опрос"""
        return self.completed_at is not None
    
    @property
    def completion_time(self):
        """Время прохождения опроса"""
        if self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
    
    def get_next_question(self):
        """
        Получить следующий вопрос для пользователя
        
        Возвращает следующий неотвеченный вопрос или None, если все вопросы пройдены
        """
        # Получаем все вопросы опроса в правильном порядке
        all_questions = self.survey.get_questions_ordered()
        
        # Получаем ID вопросов, на которые пользователь уже ответил
        answered_question_ids = self.user_answers.values_list('question_id', flat=True)
        
        # Находим первый неотвеченный вопрос
        next_question = all_questions.exclude(id__in=answered_question_ids).first()
        
        return next_question
    
    def mark_completed(self):
        """Отметить опрос как завершенный"""
        self.completed_at = timezone.now()
        self.save(update_fields=['completed_at'])


class UserAnswer(models.Model):
    """
    Модель ответа пользователя на вопрос
    
    Хранит выбранный пользователем вариант ответа и время ответа.
    Для вопросов с множественным выбором создается несколько записей.
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='given_answers',
        verbose_name="Пользователь"
    )
    progress = models.ForeignKey(
        UserSurveyProgress,
        on_delete=models.CASCADE,
        related_name='user_answers',
        verbose_name="Прогресс"
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='user_answers',
        verbose_name="Вопрос"
    )
    answer = models.ForeignKey(
        AnswerChoice,
        on_delete=models.CASCADE,
        related_name='user_answers',
        verbose_name="Выбранный ответ"
    )
    answered_at = models.DateTimeField(auto_now_add=True, verbose_name="Время ответа")
    
    class Meta:
        verbose_name = "Ответ пользователя"
        verbose_name_plural = "Ответы пользователей"
        indexes = [
            models.Index(fields=['user', 'question']),
            models.Index(fields=['progress', 'question']),
            models.Index(fields=['question', 'answer']),
            models.Index(fields=['answered_at']),
        ]
        # Для single choice вопросов: один пользователь - один вопрос - один ответ
        # Для multiple choice могут быть несколько записей
    
    def __str__(self):
        return f"{self.user.username} - {self.question.text[:30]} - {self.answer.text}"


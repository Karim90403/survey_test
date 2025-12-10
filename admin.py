"""
Админка для системы опросов

Настроена для удобного управления опросами, вопросами и вариантами ответов.
Включает inline редактирование для вложенных моделей.
"""

from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html
from .models import Survey, Question, AnswerChoice, UserSurveyProgress, UserAnswer


class AnswerChoiceInline(admin.TabularInline):
    """Inline для редактирования вариантов ответов внутри вопроса"""
    model = AnswerChoice
    extra = 3
    fields = ('text', 'order', 'is_active')
    ordering = ('order',)


class QuestionInline(admin.StackedInline):
    """Inline для редактирования вопросов внутри опроса"""
    model = Question
    extra = 1
    fields = ('text', 'question_type', 'order', 'is_active')
    ordering = ('order',)
    show_change_link = True  # Ссылка для перехода к полному редактированию


@admin.register(Survey)
class SurveyAdmin(admin.ModelAdmin):
    """Админка для опросов"""
    list_display = (
        'title',
        'author',
        'created_at',
        'is_active',
        'questions_count',
        'completions_count',
    )
    list_filter = ('is_active', 'created_at', 'author')
    search_fields = ('title', 'description', 'author__username')
    readonly_fields = ('created_at', 'updated_at', 'get_statistics_display')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'author', 'description', 'is_active')
        }),
        ('Даты', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
        ('Статистика', {
            'fields': ('get_statistics_display',),
            'classes': ('collapse',)
        }),
    )
    
    inlines = [QuestionInline]
    
    def questions_count(self, obj):
        """Количество вопросов в опросе"""
        return obj.questions.filter(is_active=True).count()
    questions_count.short_description = 'Вопросов'
    
    def completions_count(self, obj):
        """Количество завершенных прохождений"""
        return obj.user_progress.filter(completed_at__isnull=False).count()
    completions_count.short_description = 'Прохождений'
    
    def get_statistics_display(self, obj):
        """Красивое отображение статистики"""
        if obj.pk:
            stats = obj.get_statistics()
            html = f"""
            <table>
                <tr><th>Начато прохождений:</th><td>{stats['total_started']}</td></tr>
                <tr><th>Завершено прохождений:</th><td>{stats['total_completions']}</td></tr>
                <tr><th>Процент завершения:</th><td>{stats['completion_rate']:.2f}%</td></tr>
                <tr><th>Среднее время (сек):</th><td>{stats['avg_completion_time'] or 'N/A'}</td></tr>
            </table>
            """
            return format_html(html)
        return "Сохраните опрос, чтобы увидеть статистику"
    get_statistics_display.short_description = 'Статистика опроса'
    
    def get_queryset(self, request):
        """Оптимизация запросов"""
        qs = super().get_queryset(request)
        return qs.select_related('author').annotate(
            _questions_count=Count('questions', distinct=True)
        )


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    """Админка для вопросов"""
    list_display = (
        'short_text',
        'survey',
        'order',
        'question_type',
        'is_active',
        'answers_count',
        'responses_count',
    )
    list_filter = ('is_active', 'question_type', 'survey', 'created_at')
    search_fields = ('text', 'survey__title')
    list_editable = ('order', 'is_active')
    ordering = ('survey', 'order')
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('survey', 'text', 'question_type', 'order', 'is_active')
        }),
        ('Дополнительно', {
            'fields': ('created_at', 'get_answer_statistics_display'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'get_answer_statistics_display')
    inlines = [AnswerChoiceInline]
    
    def short_text(self, obj):
        """Сокращенный текст вопроса"""
        return obj.text[:50] + ('...' if len(obj.text) > 50 else '')
    short_text.short_description = 'Текст вопроса'
    
    def answers_count(self, obj):
        """Количество вариантов ответов"""
        return obj.answer_choices.filter(is_active=True).count()
    answers_count.short_description = 'Вариантов'
    
    def responses_count(self, obj):
        """Количество ответов пользователей"""
        return obj.user_answers.count()
    responses_count.short_description = 'Ответов'
    
    def get_answer_statistics_display(self, obj):
        """Отображение статистики по ответам"""
        if obj.pk:
            stats = obj.get_answer_statistics()
            if not stats:
                return "Нет ответов"
            
            html = "<table><tr><th>Вариант ответа</th><th>Количество</th><th>%</th></tr>"
            for stat in stats:
                html += f"<tr><td>{stat['answer_text']}</td><td>{stat['count']}</td><td>{stat['percentage']}%</td></tr>"
            html += "</table>"
            return format_html(html)
        return "Сохраните вопрос, чтобы увидеть статистику"
    get_answer_statistics_display.short_description = 'Статистика ответов'
    
    def get_queryset(self, request):
        """Оптимизация запросов"""
        qs = super().get_queryset(request)
        return qs.select_related('survey').annotate(
            _answers_count=Count('answer_choices', distinct=True),
            _responses_count=Count('user_answers', distinct=True)
        )


@admin.register(AnswerChoice)
class AnswerChoiceAdmin(admin.ModelAdmin):
    """Админка для вариантов ответов"""
    list_display = ('text', 'question', 'order', 'is_active', 'times_selected')
    list_filter = ('is_active', 'question__survey')
    search_fields = ('text', 'question__text')
    list_editable = ('order', 'is_active')
    ordering = ('question', 'order')
    
    def times_selected(self, obj):
        """Сколько раз выбран этот вариант"""
        return obj.user_answers.count()
    times_selected.short_description = 'Раз выбран'
    
    def get_queryset(self, request):
        """Оптимизация запросов"""
        qs = super().get_queryset(request)
        return qs.select_related('question', 'question__survey')


@admin.register(UserSurveyProgress)
class UserSurveyProgressAdmin(admin.ModelAdmin):
    """Админка для прогресса пользователей"""
    list_display = (
        'user',
        'survey',
        'started_at',
        'completed_at',
        'is_completed',
        'completion_time_display',
    )
    list_filter = ('completed_at', 'started_at', 'survey')
    search_fields = ('user__username', 'survey__title')
    readonly_fields = ('started_at', 'completion_time_display')
    date_hierarchy = 'started_at'
    
    def completion_time_display(self, obj):
        """Время прохождения в читаемом формате"""
        if obj.completion_time:
            minutes = int(obj.completion_time // 60)
            seconds = int(obj.completion_time % 60)
            return f"{minutes}м {seconds}с"
        return "В процессе"
    completion_time_display.short_description = 'Время прохождения'
    
    def get_queryset(self, request):
        """Оптимизация запросов"""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'survey', 'current_question')


@admin.register(UserAnswer)
class UserAnswerAdmin(admin.ModelAdmin):
    """Админка для ответов пользователей"""
    list_display = (
        'user',
        'question_short',
        'answer_text',
        'answered_at',
    )
    list_filter = ('answered_at', 'question__survey')
    search_fields = (
        'user__username',
        'question__text',
        'answer__text'
    )
    readonly_fields = ('answered_at',)
    date_hierarchy = 'answered_at'
    
    def question_short(self, obj):
        """Сокращенный текст вопроса"""
        return obj.question.text[:40] + ('...' if len(obj.question.text) > 40 else '')
    question_short.short_description = 'Вопрос'
    
    def answer_text(self, obj):
        """Текст ответа"""
        return obj.answer.text
    answer_text.short_description = 'Ответ'
    
    def get_queryset(self, request):
        """Оптимизация запросов"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'user',
            'progress',
            'question',
            'question__survey',
            'answer'
        )


"""
Сериализаторы Django REST Framework для системы опросов

Этот файл показывает, как можно расширить систему с использованием DRF
для создания полноценного REST API.

Использование:
    1. Установить djangorestframework
    2. Создать файл serializers.py в вашем приложении
    3. Скопировать этот код
    4. Создать соответствующие ViewSets
"""

from rest_framework import serializers
from .models import Survey, Question, AnswerChoice, UserSurveyProgress, UserAnswer
from django.contrib.auth.models import User


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор для пользователя"""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


class AnswerChoiceSerializer(serializers.ModelSerializer):
    """Сериализатор для варианта ответа"""
    
    class Meta:
        model = AnswerChoice
        fields = ['id', 'text', 'order', 'is_active']
        read_only_fields = ['id']


class AnswerChoiceCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания варианта ответа"""
    
    class Meta:
        model = AnswerChoice
        fields = ['text', 'order']


class QuestionSerializer(serializers.ModelSerializer):
    """Сериализатор для вопроса с вариантами ответов"""
    answer_choices = AnswerChoiceSerializer(many=True, read_only=True)
    answer_statistics = serializers.SerializerMethodField()
    
    class Meta:
        model = Question
        fields = [
            'id', 'text', 'order', 'question_type',
            'is_active', 'answer_choices', 'answer_statistics'
        ]
        read_only_fields = ['id']
    
    def get_answer_statistics(self, obj):
        """Получить статистику по ответам (только если запрошено)"""
        request = self.context.get('request')
        if request and request.query_params.get('include_stats'):
            return obj.get_answer_statistics()
        return None


class QuestionCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания вопроса с вариантами ответов"""
    answers = AnswerChoiceCreateSerializer(many=True)
    
    class Meta:
        model = Question
        fields = ['text', 'order', 'question_type', 'answers']
    
    def create(self, validated_data):
        """Создать вопрос вместе с вариантами ответов"""
        answers_data = validated_data.pop('answers')
        question = Question.objects.create(**validated_data)
        
        for answer_data in answers_data:
            AnswerChoice.objects.create(question=question, **answer_data)
        
        return question


class SurveyListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка опросов (краткая информация)"""
    author = UserSerializer(read_only=True)
    questions_count = serializers.SerializerMethodField()
    completions_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Survey
        fields = [
            'id', 'title', 'description', 'author',
            'created_at', 'is_active', 'questions_count',
            'completions_count'
        ]
        read_only_fields = ['id', 'created_at']
    
    def get_questions_count(self, obj):
        """Количество вопросов в опросе"""
        return obj.questions.filter(is_active=True).count()
    
    def get_completions_count(self, obj):
        """Количество завершенных прохождений"""
        return obj.user_progress.filter(completed_at__isnull=False).count()


class SurveyDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации об опросе"""
    author = UserSerializer(read_only=True)
    questions = QuestionSerializer(many=True, read_only=True)
    statistics = serializers.SerializerMethodField()
    
    class Meta:
        model = Survey
        fields = [
            'id', 'title', 'description', 'author',
            'created_at', 'updated_at', 'is_active',
            'questions', 'statistics'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_statistics(self, obj):
        """Получить статистику (только для автора)"""
        request = self.context.get('request')
        if request and request.user == obj.author:
            return obj.get_statistics()
        return None


class SurveyCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания опроса с вопросами"""
    questions = QuestionCreateSerializer(many=True)
    
    class Meta:
        model = Survey
        fields = ['title', 'description', 'is_active', 'questions']
    
    def create(self, validated_data):
        """Создать опрос вместе с вопросами и ответами"""
        questions_data = validated_data.pop('questions')
        
        # Автор берется из request.user
        request = self.context.get('request')
        survey = Survey.objects.create(
            author=request.user,
            **validated_data
        )
        
        # Создаем вопросы
        for question_data in questions_data:
            answers_data = question_data.pop('answers')
            question = Question.objects.create(survey=survey, **question_data)
            
            # Создаем варианты ответов
            for answer_data in answers_data:
                AnswerChoice.objects.create(question=question, **answer_data)
        
        return survey


class UserAnswerSerializer(serializers.ModelSerializer):
    """Сериализатор для ответа пользователя"""
    question_text = serializers.CharField(source='question.text', read_only=True)
    answer_text = serializers.CharField(source='answer.text', read_only=True)
    
    class Meta:
        model = UserAnswer
        fields = [
            'id', 'question', 'question_text',
            'answer', 'answer_text', 'answered_at'
        ]
        read_only_fields = ['id', 'answered_at']


class UserAnswerCreateSerializer(serializers.Serializer):
    """Сериализатор для создания ответа пользователя"""
    question_id = serializers.IntegerField()
    answer_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1
    )
    
    def validate(self, data):
        """Валидация данных"""
        question_id = data['question_id']
        answer_ids = data['answer_ids']
        
        # Проверяем существование вопроса
        try:
            question = Question.objects.get(id=question_id, is_active=True)
        except Question.DoesNotExist:
            raise serializers.ValidationError("Вопрос не найден")
        
        # Проверяем тип вопроса и количество ответов
        if question.question_type == 'single' and len(answer_ids) > 1:
            raise serializers.ValidationError(
                "Для этого вопроса можно выбрать только один ответ"
            )
        
        # Проверяем существование всех ответов
        answers = AnswerChoice.objects.filter(
            id__in=answer_ids,
            question=question,
            is_active=True
        )
        
        if answers.count() != len(answer_ids):
            raise serializers.ValidationError("Некоторые ответы не найдены")
        
        data['question'] = question
        data['answers'] = answers
        
        return data
    
    def create(self, validated_data):
        """Создать ответы пользователя"""
        request = self.context.get('request')
        user = request.user
        question = validated_data['question']
        answers = validated_data['answers']
        survey = question.survey
        
        # Получить или создать прогресс
        progress, created = UserSurveyProgress.objects.get_or_create(
            user=user,
            survey=survey
        )
        
        # Удалить старые ответы на этот вопрос
        UserAnswer.objects.filter(
            progress=progress,
            question=question
        ).delete()
        
        # Создать новые ответы
        user_answers = []
        for answer in answers:
            user_answer = UserAnswer.objects.create(
                user=user,
                progress=progress,
                question=question,
                answer=answer
            )
            user_answers.append(user_answer)
        
        return user_answers


class UserSurveyProgressSerializer(serializers.ModelSerializer):
    """Сериализатор для прогресса пользователя"""
    survey = SurveyListSerializer(read_only=True)
    current_question = QuestionSerializer(read_only=True)
    user = UserSerializer(read_only=True)
    completion_time = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = UserSurveyProgress
        fields = [
            'id', 'user', 'survey', 'current_question',
            'started_at', 'completed_at', 'is_completed',
            'completion_time', 'progress_percentage'
        ]
        read_only_fields = ['id', 'started_at']
    
    def get_completion_time(self, obj):
        """Время прохождения в секундах"""
        return obj.completion_time
    
    def get_progress_percentage(self, obj):
        """Процент прохождения опроса"""
        total_questions = obj.survey.questions.filter(is_active=True).count()
        if total_questions == 0:
            return 0
        
        answered_questions = obj.user_answers.values('question').distinct().count()
        return round((answered_questions / total_questions) * 100, 2)


class NextQuestionSerializer(serializers.Serializer):
    """Сериализатор для получения следующего вопроса"""
    status = serializers.CharField()
    question = QuestionSerializer(required=False)
    progress_percentage = serializers.FloatField(required=False)
    answered_questions = serializers.IntegerField(required=False)
    total_questions = serializers.IntegerField(required=False)
    message = serializers.CharField(required=False)
    completion_time = serializers.FloatField(required=False)


# Пример ViewSet с использованием сериализаторов
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly


class SurveyViewSet(viewsets.ModelViewSet):
    '''ViewSet для работы с опросами'''
    queryset = Survey.objects.filter(is_active=True)
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return SurveyListSerializer
        elif self.action == 'create':
            return SurveyCreateSerializer
        return SurveyDetailSerializer
    
    def get_queryset(self):
        '''Фильтрация опросов'''
        queryset = super().get_queryset()
        
        # Фильтр по автору
        author_id = self.request.query_params.get('author')
        if author_id:
            queryset = queryset.filter(author_id=author_id)
        
        # Только мои опросы
        if self.request.query_params.get('my_surveys'):
            queryset = queryset.filter(author=self.request.user)
        
        return queryset.select_related('author').prefetch_related('questions')
    
    @action(detail=True, methods=['get'])
    def next_question(self, request, pk=None):
        '''Получить следующий вопрос для прохождения'''
        survey = self.get_object()
        user = request.user
        
        # Получить или создать прогресс
        progress, created = UserSurveyProgress.objects.get_or_create(
            user=user,
            survey=survey
        )
        
        # Проверить завершение
        if progress.is_completed:
            serializer = NextQuestionSerializer({
                'status': 'completed',
                'message': 'Опрос уже завершен',
                'completion_time': progress.completion_time
            })
            return Response(serializer.data)
        
        # Получить следующий вопрос
        next_question = progress.get_next_question()
        
        if not next_question:
            progress.mark_completed()
            serializer = NextQuestionSerializer({
                'status': 'completed',
                'message': 'Опрос завершен! Спасибо за участие.',
                'completion_time': progress.completion_time
            })
            return Response(serializer.data)
        
        # Подсчитать прогресс
        total_questions = survey.questions.filter(is_active=True).count()
        answered_questions = progress.user_answers.values('question').distinct().count()
        progress_percentage = (answered_questions / total_questions * 100) if total_questions > 0 else 0
        
        serializer = NextQuestionSerializer({
            'status': 'in_progress',
            'question': next_question,
            'progress_percentage': progress_percentage,
            'answered_questions': answered_questions,
            'total_questions': total_questions
        })
        
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def submit_answer(self, request, pk=None):
        '''Отправить ответ на вопрос'''
        survey = self.get_object()
        
        serializer = UserAnswerCreateSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return Response({
            'success': True,
            'message': 'Ответ сохранен'
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def statistics(self, request, pk=None):
        '''Получить статистику опроса (только для автора)'''
        survey = self.get_object()
        
        if survey.author != request.user:
            return Response(
                {'error': 'У вас нет прав для просмотра статистики'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = SurveyDetailSerializer(
            survey,
            context={'request': request}
        )
        return Response(serializer.data)
"""


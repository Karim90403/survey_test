"""
Management команда для генерации тестовых данных

Использование:
    python manage.py generate_survey_data --surveys 100 --users 1000

Эту команду нужно разместить в:
    yourapp/management/commands/generate_survey_data.py
"""

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from surveys.models import Survey, Question, AnswerChoice, UserSurveyProgress, UserAnswer
from django.utils import timezone
from datetime import timedelta
import random
from faker import Faker

fake = Faker('ru_RU')  # Русская локаль для реалистичных данных


class Command(BaseCommand):
    help = 'Генерирует тестовые данные для системы опросов'

    def add_arguments(self, parser):
        parser.add_argument(
            '--surveys',
            type=int,
            default=100,
            help='Количество опросов для создания'
        )
        parser.add_argument(
            '--users',
            type=int,
            default=1000,
            help='Количество пользователей для создания'
        )
        parser.add_argument(
            '--questions-per-survey',
            type=int,
            default=15,
            help='Количество вопросов в каждом опросе'
        )
        parser.add_argument(
            '--answers-per-question',
            type=int,
            default=5,
            help='Количество вариантов ответов на каждый вопрос'
        )
        parser.add_argument(
            '--completions-ratio',
            type=float,
            default=0.7,
            help='Доля пользователей, завершающих опрос (0.0-1.0)'
        )

    def handle(self, *args, **options):
        num_surveys = options['surveys']
        num_users = options['users']
        questions_per_survey = options['questions_per_survey']
        answers_per_question = options['answers_per_question']
        completions_ratio = options['completions_ratio']

        self.stdout.write(self.style.SUCCESS('Начинаем генерацию данных...'))

        # 1. Создание пользователей
        self.stdout.write('Создание пользователей...')
        users = []
        
        # Создаем авторов опросов (10% от общего числа)
        num_authors = max(10, num_users // 10)
        for i in range(num_authors):
            username = f'author_{i}'
            user = User.objects.create_user(
                username=username,
                email=f'{username}@example.com',
                password='password123',
                first_name=fake.first_name(),
                last_name=fake.last_name()
            )
            users.append(user)
            
            if i % 100 == 0:
                self.stdout.write(f'  Создано авторов: {i}/{num_authors}')
        
        authors = users.copy()
        
        # Создаем обычных пользователей
        for i in range(num_users - num_authors):
            username = f'user_{i}'
            user = User.objects.create_user(
                username=username,
                email=f'{username}@example.com',
                password='password123',
                first_name=fake.first_name(),
                last_name=fake.last_name()
            )
            users.append(user)
            
            if i % 1000 == 0:
                self.stdout.write(f'  Создано пользователей: {i + num_authors}/{num_users}')

        self.stdout.write(self.style.SUCCESS(f'✓ Создано {len(users)} пользователей'))

        # 2. Создание опросов с вопросами и ответами
        self.stdout.write('Создание опросов, вопросов и ответов...')
        surveys = []
        
        # Примеры тем опросов
        survey_topics = [
            'Овощи', 'Фрукты', 'Технологии', 'Спорт', 'Музыка',
            'Кино', 'Путешествия', 'Еда', 'Хобби', 'Образование'
        ]
        
        for i in range(num_surveys):
            # Создаем опрос
            topic = random.choice(survey_topics)
            survey = Survey.objects.create(
                title=f'{topic} - Опрос #{i + 1}',
                author=random.choice(authors),
                description=fake.text(max_nb_chars=200),
                is_active=random.random() > 0.1,  # 90% активных
                created_at=timezone.now() - timedelta(days=random.randint(1, 365))
            )
            surveys.append(survey)
            
            # Создаем вопросы для опроса
            for q_order in range(questions_per_survey):
                question_type = 'single' if random.random() > 0.2 else 'multiple'
                
                question = Question.objects.create(
                    survey=survey,
                    text=f'{fake.sentence()}?',
                    order=q_order,
                    question_type=question_type,
                    is_active=True
                )
                
                # Создаем варианты ответов
                for a_order in range(answers_per_question):
                    answer_texts = [
                        'Да', 'Нет', 'Не знаю', 'Возможно', 'Определенно',
                        'Часто', 'Редко', 'Никогда', 'Иногда', 'Всегда'
                    ]
                    
                    AnswerChoice.objects.create(
                        question=question,
                        text=random.choice(answer_texts) if a_order < 3 else fake.sentence(),
                        order=a_order,
                        is_active=True
                    )
            
            if i % 10 == 0:
                self.stdout.write(f'  Создано опросов: {i}/{num_surveys}')

        self.stdout.write(self.style.SUCCESS(
            f'✓ Создано {len(surveys)} опросов с '
            f'{len(surveys) * questions_per_survey} вопросами и '
            f'{len(surveys) * questions_per_survey * answers_per_question} вариантами ответов'
        ))

        # 3. Создание прохождений опросов
        self.stdout.write('Создание прохождений опросов...')
        
        # Каждый пользователь проходит случайное количество опросов (в среднем 5)
        total_progressions = 0
        total_answers = 0
        
        for user_idx, user in enumerate(users):
            # Пропускаем авторов
            if user in authors[:len(authors)//2]:
                continue
            
            # Каждый пользователь проходит от 1 до 10 опросов
            num_surveys_to_take = random.randint(1, min(10, len(surveys)))
            user_surveys = random.sample(surveys, num_surveys_to_take)
            
            for survey in user_surveys:
                # Создаем прогресс
                start_time = timezone.now() - timedelta(
                    days=random.randint(1, 180),
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59)
                )
                
                progress = UserSurveyProgress.objects.create(
                    user=user,
                    survey=survey,
                    started_at=start_time
                )
                total_progressions += 1
                
                # Получаем все вопросы опроса
                questions = list(survey.questions.all())
                
                # Решаем, завершит ли пользователь опрос
                will_complete = random.random() < completions_ratio
                
                if will_complete:
                    # Отвечаем на все вопросы
                    questions_to_answer = questions
                else:
                    # Отвечаем только на часть вопросов (50-90%)
                    num_to_answer = int(len(questions) * random.uniform(0.5, 0.9))
                    questions_to_answer = questions[:num_to_answer]
                
                # Создаем ответы
                for question in questions_to_answer:
                    # Получаем варианты ответов
                    answer_choices = list(question.answer_choices.all())
                    
                    if question.question_type == 'single':
                        # Один ответ
                        selected_answers = [random.choice(answer_choices)]
                    else:
                        # Несколько ответов (1-3)
                        num_answers = random.randint(1, min(3, len(answer_choices)))
                        selected_answers = random.sample(answer_choices, num_answers)
                    
                    # Создаем записи ответов
                    for answer in selected_answers:
                        answer_time = start_time + timedelta(
                            seconds=random.randint(5, 300)
                        )
                        UserAnswer.objects.create(
                            user=user,
                            progress=progress,
                            question=question,
                            answer=answer,
                            answered_at=answer_time
                        )
                        total_answers += 1
                
                # Если завершил, отмечаем
                if will_complete:
                    completion_time = start_time + timedelta(
                        minutes=random.randint(5, 60)
                    )
                    progress.completed_at = completion_time
                    progress.save()
            
            if user_idx % 100 == 0:
                self.stdout.write(f'  Обработано пользователей: {user_idx}/{len(users)}')

        self.stdout.write(self.style.SUCCESS(
            f'✓ Создано {total_progressions} прохождений с {total_answers} ответами'
        ))

        # 4. Статистика
        completed = UserSurveyProgress.objects.filter(completed_at__isnull=False).count()
        completion_rate = (completed / total_progressions * 100) if total_progressions > 0 else 0
        
        self.stdout.write(self.style.SUCCESS('\n' + '='*60))
        self.stdout.write(self.style.SUCCESS('СТАТИСТИКА СГЕНЕРИРОВАННЫХ ДАННЫХ:'))
        self.stdout.write(self.style.SUCCESS('='*60))
        self.stdout.write(f'Пользователей: {len(users)}')
        self.stdout.write(f'  - Авторов: {len(authors)}')
        self.stdout.write(f'  - Обычных: {len(users) - len(authors)}')
        self.stdout.write(f'Опросов: {len(surveys)}')
        self.stdout.write(f'Вопросов: {len(surveys) * questions_per_survey}')
        self.stdout.write(f'Вариантов ответов: {len(surveys) * questions_per_survey * answers_per_question}')
        self.stdout.write(f'Прохождений опросов: {total_progressions}')
        self.stdout.write(f'  - Завершено: {completed} ({completion_rate:.1f}%)')
        self.stdout.write(f'  - В процессе: {total_progressions - completed}')
        self.stdout.write(f'Ответов пользователей: {total_answers}')
        self.stdout.write(self.style.SUCCESS('='*60))
        
        self.stdout.write(self.style.SUCCESS('\n✓ Генерация данных завершена успешно!'))


# Дополнительная команда для очистки данных
class CleanSurveyDataCommand(BaseCommand):
    """
    Команда для очистки тестовых данных
    
    Использование:
        python manage.py clean_survey_data --confirm
    """
    help = 'Удаляет все данные системы опросов'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Подтверждение удаления данных'
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                self.style.WARNING(
                    'Для подтверждения удаления добавьте флаг --confirm'
                )
            )
            return

        self.stdout.write(self.style.WARNING('Удаление всех данных опросов...'))
        
        # Удаляем в правильном порядке (из-за внешних ключей)
        UserAnswer.objects.all().delete()
        UserSurveyProgress.objects.all().delete()
        AnswerChoice.objects.all().delete()
        Question.objects.all().delete()
        Survey.objects.all().delete()
        
        # Опционально: удаляем тестовых пользователей
        User.objects.filter(username__startswith='user_').delete()
        User.objects.filter(username__startswith='author_').delete()
        
        self.stdout.write(self.style.SUCCESS('✓ Все данные удалены'))


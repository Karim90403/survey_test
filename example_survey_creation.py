"""
Пример создания опроса "Овощи" из задания

Этот скрипт можно запустить через Django shell:
    python manage.py shell < example_survey_creation.py

Или через management команду.
"""

from django.contrib.auth.models import User
from surveys.models import Survey, Question, AnswerChoice


def create_vegetables_survey():
    """
    Создает опрос "Овощи" с примерами вопросов из задания
    """
    
    # Получаем или создаем пользователя-автора
    author, created = User.objects.get_or_create(
        username='survey_author',
        defaults={
            'email': 'author@example.com',
            'first_name': 'Автор',
            'last_name': 'Опросов'
        }
    )
    
    if created:
        author.set_password('password123')
        author.save()
        print(f"✓ Создан пользователь: {author.username}")
    else:
        print(f"✓ Используется существующий пользователь: {author.username}")
    
    # Создаем опрос
    survey = Survey.objects.create(
        title='Овощи',
        author=author,
        description='Опрос о ваших предпочтениях в овощах и блюдах',
        is_active=True
    )
    print(f"✓ Создан опрос: {survey.title} (ID: {survey.id})")
    
    # Вопрос 1: Ты любишь буратту с помидорами?
    q1 = Question.objects.create(
        survey=survey,
        text='Ты любишь буратту с помидорами?',
        order=0,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q1, text='Да', order=0)
    AnswerChoice.objects.create(question=q1, text='Нет', order=1)
    AnswerChoice.objects.create(question=q1, text='У меня непереносимость лактозы', order=2)
    print(f"  ✓ Вопрос 1: {q1.text}")
    
    # Вопрос 2: Ты любишь огурцы?
    q2 = Question.objects.create(
        survey=survey,
        text='Ты любишь огурцы?',
        order=1,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q2, text='Да', order=0)
    AnswerChoice.objects.create(question=q2, text='Нет', order=1)
    AnswerChoice.objects.create(question=q2, text='Только в коктейлях', order=2)
    print(f"  ✓ Вопрос 2: {q2.text}")
    
    # Вопрос 3: Ты любишь помидоры?
    q3 = Question.objects.create(
        survey=survey,
        text='Ты любишь помидоры?',
        order=2,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q3, text='Да', order=0)
    AnswerChoice.objects.create(question=q3, text='Нет', order=1)
    AnswerChoice.objects.create(question=q3, text='Только если гаспаччо', order=2)
    print(f"  ✓ Вопрос 3: {q3.text}")
    
    # Вопрос 4: Ты любишь огуречный салат?
    q4 = Question.objects.create(
        survey=survey,
        text='Ты любишь огуречный салат?',
        order=3,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q4, text='Да', order=0)
    AnswerChoice.objects.create(question=q4, text='Нет', order=1)
    AnswerChoice.objects.create(question=q4, text='Только с уксусом', order=2)
    print(f"  ✓ Вопрос 4: {q4.text}")
    
    # Дополнительные вопросы для полноты опроса
    q5 = Question.objects.create(
        survey=survey,
        text='Ты любишь морковь?',
        order=4,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q5, text='Да', order=0)
    AnswerChoice.objects.create(question=q5, text='Нет', order=1)
    AnswerChoice.objects.create(question=q5, text='Только в тертом виде', order=2)
    AnswerChoice.objects.create(question=q5, text='Только в супе', order=3)
    print(f"  ✓ Вопрос 5: {q5.text}")
    
    q6 = Question.objects.create(
        survey=survey,
        text='Ты любишь свеклу?',
        order=5,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q6, text='Да', order=0)
    AnswerChoice.objects.create(question=q6, text='Нет', order=1)
    AnswerChoice.objects.create(question=q6, text='Только в борще', order=2)
    AnswerChoice.objects.create(question=q6, text='Только в винегрете', order=3)
    print(f"  ✓ Вопрос 6: {q6.text}")
    
    q7 = Question.objects.create(
        survey=survey,
        text='Ты любишь капусту?',
        order=6,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q7, text='Да', order=0)
    AnswerChoice.objects.create(question=q7, text='Нет', order=1)
    AnswerChoice.objects.create(question=q7, text='Только квашеную', order=2)
    AnswerChoice.objects.create(question=q7, text='Только в пирогах', order=3)
    print(f"  ✓ Вопрос 7: {q7.text}")
    
    q8 = Question.objects.create(
        survey=survey,
        text='Какие овощи ты предпочитаешь? (можно выбрать несколько)',
        order=7,
        question_type='multiple',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q8, text='Свежие', order=0)
    AnswerChoice.objects.create(question=q8, text='Вареные', order=1)
    AnswerChoice.objects.create(question=q8, text='Жареные', order=2)
    AnswerChoice.objects.create(question=q8, text='Запеченные', order=3)
    AnswerChoice.objects.create(question=q8, text='Маринованные', order=4)
    print(f"  ✓ Вопрос 8: {q8.text} (множественный выбор)")
    
    q9 = Question.objects.create(
        survey=survey,
        text='Ты любишь баклажаны?',
        order=8,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q9, text='Да', order=0)
    AnswerChoice.objects.create(question=q9, text='Нет', order=1)
    AnswerChoice.objects.create(question=q9, text='Только запеченные', order=2)
    AnswerChoice.objects.create(question=q9, text='Только икру', order=3)
    print(f"  ✓ Вопрос 9: {q9.text}")
    
    q10 = Question.objects.create(
        survey=survey,
        text='Ты любишь перец?',
        order=9,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q10, text='Да, любой', order=0)
    AnswerChoice.objects.create(question=q10, text='Нет', order=1)
    AnswerChoice.objects.create(question=q10, text='Только сладкий', order=2)
    AnswerChoice.objects.create(question=q10, text='Только острый', order=3)
    print(f"  ✓ Вопрос 10: {q10.text}")
    
    q11 = Question.objects.create(
        survey=survey,
        text='Ты любишь кабачки?',
        order=10,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q11, text='Да', order=0)
    AnswerChoice.objects.create(question=q11, text='Нет', order=1)
    AnswerChoice.objects.create(question=q11, text='Только жареные', order=2)
    AnswerChoice.objects.create(question=q11, text='Только в рагу', order=3)
    print(f"  ✓ Вопрос 11: {q11.text}")
    
    q12 = Question.objects.create(
        survey=survey,
        text='Ты любишь тыкву?',
        order=11,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q12, text='Да', order=0)
    AnswerChoice.objects.create(question=q12, text='Нет', order=1)
    AnswerChoice.objects.create(question=q12, text='Только суп', order=2)
    AnswerChoice.objects.create(question=q12, text='Только запеченную', order=3)
    print(f"  ✓ Вопрос 12: {q12.text}")
    
    q13 = Question.objects.create(
        survey=survey,
        text='Ты любишь лук?',
        order=12,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q13, text='Да', order=0)
    AnswerChoice.objects.create(question=q13, text='Нет', order=1)
    AnswerChoice.objects.create(question=q13, text='Только в готовых блюдах', order=2)
    AnswerChoice.objects.create(question=q13, text='Только зеленый', order=3)
    print(f"  ✓ Вопрос 13: {q13.text}")
    
    q14 = Question.objects.create(
        survey=survey,
        text='Ты любишь чеснок?',
        order=13,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q14, text='Да', order=0)
    AnswerChoice.objects.create(question=q14, text='Нет', order=1)
    AnswerChoice.objects.create(question=q14, text='Только в блюдах', order=2)
    AnswerChoice.objects.create(question=q14, text='Только молодой', order=3)
    print(f"  ✓ Вопрос 14: {q14.text}")
    
    q15 = Question.objects.create(
        survey=survey,
        text='Как часто ты ешь овощи?',
        order=14,
        question_type='single',
        is_active=True
    )
    
    AnswerChoice.objects.create(question=q15, text='Каждый день', order=0)
    AnswerChoice.objects.create(question=q15, text='Несколько раз в неделю', order=1)
    AnswerChoice.objects.create(question=q15, text='Раз в неделю', order=2)
    AnswerChoice.objects.create(question=q15, text='Редко', order=3)
    AnswerChoice.objects.create(question=q15, text='Никогда', order=4)
    print(f"  ✓ Вопрос 15: {q15.text}")
    
    print(f"\n{'='*60}")
    print(f"✓ Опрос '{survey.title}' успешно создан!")
    print(f"  - ID опроса: {survey.id}")
    print(f"  - Автор: {survey.author.username}")
    print(f"  - Вопросов: {survey.questions.count()}")
    print(f"  - Вариантов ответов: {AnswerChoice.objects.filter(question__survey=survey).count()}")
    print(f"{'='*60}")
    
    return survey


def create_test_user_for_passing_survey():
    """Создать тестового пользователя для прохождения опроса"""
    user, created = User.objects.get_or_create(
        username='test_user',
        defaults={
            'email': 'test@example.com',
            'first_name': 'Тестовый',
            'last_name': 'Пользователь'
        }
    )
    
    if created:
        user.set_password('password123')
        user.save()
        print(f"✓ Создан тестовый пользователь: {user.username}")
    
    return user


def simulate_survey_completion(survey, user):
    """
    Симулировать прохождение опроса пользователем
    """
    from surveys.models import UserSurveyProgress, UserAnswer
    import random
    
    print(f"\nСимуляция прохождения опроса '{survey.title}' пользователем {user.username}...")
    
    # Создать прогресс
    progress = UserSurveyProgress.objects.create(
        user=user,
        survey=survey
    )
    
    # Получить все вопросы
    questions = survey.get_questions_ordered()
    
    # Ответить на все вопросы
    for question in questions:
        answers = question.get_answers_ordered()
        
        if question.question_type == 'single':
            # Выбрать один случайный ответ
            selected_answer = random.choice(list(answers))
            UserAnswer.objects.create(
                user=user,
                progress=progress,
                question=question,
                answer=selected_answer
            )
            print(f"  ✓ Вопрос {question.order + 1}: {selected_answer.text}")
        else:
            # Выбрать несколько случайных ответов
            num_answers = random.randint(1, min(3, len(list(answers))))
            selected_answers = random.sample(list(answers), num_answers)
            for answer in selected_answers:
                UserAnswer.objects.create(
                    user=user,
                    progress=progress,
                    question=question,
                    answer=answer
                )
            print(f"  ✓ Вопрос {question.order + 1}: {', '.join([a.text for a in selected_answers])}")
    
    # Завершить опрос
    progress.mark_completed()
    
    print(f"\n✓ Опрос завершен!")
    print(f"  - Время прохождения: {progress.completion_time:.2f} секунд")
    print(f"  - Ответов дано: {progress.user_answers.count()}")


if __name__ == '__main__':
    # Создать опрос
    survey = create_vegetables_survey()
    
    # Создать тестового пользователя
    user = create_test_user_for_passing_survey()
    
    # Симулировать прохождение
    simulate_survey_completion(survey, user)
    
    print("\n" + "="*60)
    print("ИНФОРМАЦИЯ ДЛЯ ТЕСТИРОВАНИЯ:")
    print("="*60)
    print(f"Автор опроса:")
    print(f"  Логин: survey_author")
    print(f"  Пароль: password123")
    print(f"\nПользователь для прохождения:")
    print(f"  Логин: test_user")
    print(f"  Пароль: password123")
    print(f"\nURL для получения первого вопроса:")
    print(f"  GET /surveys/{survey.id}/question/")
    print(f"\nURL для отправки ответа:")
    print(f"  POST /surveys/{survey.id}/question/<question_id>/answer/")
    print(f"\nURL для статистики (только автор):")
    print(f"  GET /surveys/{survey.id}/statistics/")
    print("="*60)


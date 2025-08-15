# Пример скрипта: добавить тестовые заметки
from app.db import add_note, upsert_user, init_db
init_db()
uid = 123456
upsert_user(uid, name="Аня", tone="тёплый поддерживающий", topics="самочувствие,учёба/работа", boundaries="избегать негативной критики", checkin_hour=9)
add_note(uid, "Сегодня была пара в универе, волнуюсь из-за проекта", mood=3)
add_note(uid, "Хочу вернуться к спорту, но лень", mood=2)
print("Ок")

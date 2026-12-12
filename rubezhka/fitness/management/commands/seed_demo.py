from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from fitness.models import Training

CLIENTS = [
    ("client1", "Анна", "Иванова"),
    ("client2", "Борис", "Петров"),
]
PASSWORD = "client12345"


class Command(BaseCommand):
    help = "Создаёт администратора, двух клиентов и четыре тренировки для демонстрации."

    def handle(self, *args, **options):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "", "admin12345")
            self.stdout.write("Создан администратор admin / admin12345")

        for username, first, last in CLIENTS:
            user, created = User.objects.get_or_create(
                username=username, defaults={"first_name": first, "last_name": last}
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
                self.stdout.write(f"Создан клиент {username} / {PASSWORD}")

        now = timezone.localtime().replace(minute=0, second=0, microsecond=0)
        trainings = [
            # прошедшая
            ("Силовой кроссфит", Training.Direction.CROSSFIT, "Дмитрий Смирнов",
             now - timedelta(days=2), 5),
            # предстоящая с единственным свободным местом
            ("Утренняя йога", Training.Direction.YOGA, "Елена Кузнецова",
             (now + timedelta(days=1)).replace(hour=8), 1),
            ("Вечерняя йога", Training.Direction.YOGA, "Елена Кузнецова",
             (now + timedelta(days=2)).replace(hour=19), 3),
            ("Пилатес для начинающих", Training.Direction.PILATES, "Ольга Соколова",
             (now + timedelta(days=3)).replace(hour=18), 10),
        ]
        for title, direction, trainer, starts_at, slots in trainings:
            _, created = Training.objects.get_or_create(
                title=title,
                defaults={
                    "direction": direction,
                    "trainer_name": trainer,
                    "starts_at": starts_at,
                    "free_slots": slots,
                },
            )
            if created:
                self.stdout.write(f"Создана тренировка «{title}»")

        self.stdout.write(self.style.SUCCESS("Готово."))

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Training(models.Model):
    class Direction(models.TextChoices):
        YOGA = "yoga", "Йога"
        PILATES = "pilates", "Пилатес"
        CROSSFIT = "crossfit", "Кроссфит"
        STRETCHING = "stretching", "Стретчинг"
        BOXING = "boxing", "Бокс"

    title = models.CharField("Название", max_length=200)
    direction = models.CharField("Направление", max_length=20, choices=Direction.choices)
    trainer_name = models.CharField("Тренер", max_length=150)
    starts_at = models.DateTimeField("Дата и время начала")
    free_slots = models.PositiveIntegerField("Свободных мест")

    class Meta:
        ordering = ["starts_at"]
        verbose_name = "Тренировка"
        verbose_name_plural = "Тренировки"

    def __str__(self):
        local = timezone.localtime(self.starts_at)
        return f"{self.title} ({local:%d.%m.%Y %H:%M})"

    def get_absolute_url(self):
        return reverse("training_detail", args=[self.pk])

    @property
    def has_started(self):
        return self.starts_at <= timezone.now()


class Booking(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Активна"
        CANCELLED = "cancelled", "Отменена"

    training = models.ForeignKey(
        Training, on_delete=models.CASCADE, related_name="bookings", verbose_name="Тренировка"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="Клиент",
    )
    comment = models.TextField("Комментарий для тренера", blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    status = models.CharField(
        "Статус", max_length=10, choices=Status.choices, default=Status.ACTIVE
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Запись"
        verbose_name_plural = "Записи"
        constraints = [
            # Не более одной активной записи клиента на одну тренировку.
            models.UniqueConstraint(
                fields=["training", "user"],
                condition=models.Q(status="active"),
                name="unique_active_booking",
            )
        ]

    def __str__(self):
        return f"{self.user} → {self.training} [{self.get_status_display()}]"

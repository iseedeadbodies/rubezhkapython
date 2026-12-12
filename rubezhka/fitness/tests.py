from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Booking, Training


class FitnessTests(TestCase):
    def setUp(self):
        self.u1 = User.objects.create_user("c1", password="p")
        self.u2 = User.objects.create_user("c2", password="p")
        now = timezone.now()
        self.past = Training.objects.create(
            title="Прошедшая", direction="crossfit", trainer_name="Т",
            starts_at=now - timedelta(days=1), free_slots=5)
        self.morning = Training.objects.create(
            title="Утренняя йога", direction="yoga", trainer_name="Е",
            starts_at=now + timedelta(days=1), free_slots=1)
        self.evening = Training.objects.create(
            title="Вечерняя йога", direction="yoga", trainer_name="Е",
            starts_at=now + timedelta(days=2), free_slots=3)
        self.pilates = Training.objects.create(
            title="Пилатес", direction="pilates", trainer_name="О",
            starts_at=now + timedelta(days=3), free_slots=10)

    def book(self, user, training, comment="Впервые на занятии"):
        self.client.force_login(user)
        return self.client.post(
            reverse("training_book", args=[training.pk]), {"comment": comment}, follow=True)

    def test_list_filters_and_summary(self):
        r = self.client.get(reverse("training_list"), {"q": "утренняя", "direction": "yoga"})
        self.assertEqual([t.title for t in r.context["trainings"]], ["Утренняя йога"])

        r = self.client.get(reverse("training_list"), {"direction": "yoga"})
        s = r.context["summary"]
        self.assertEqual((s["total"], s["slots_sum"], s["slots_avg"], s["slots_min"], s["slots_max"]),
                         (2, 4, 2, 1, 3))
        self.assertEqual([t.active_count for t in r.context["trainings"]], [0, 0])

        self.book(self.u1, self.morning)
        r = self.client.get(reverse("training_list"), {"direction": "yoga"})
        self.assertEqual(r.context["summary"]["slots_sum"], 3)
        self.assertEqual(r.context["trainings"][0].active_count, 1)
        self.assertContains(r, "Мест нет")

        r = self.client.get(reverse("training_list"), {"q": "нет такой"})
        self.assertContains(r, "Тренировки не найдены")

        r = self.client.get(reverse("training_list"))
        self.assertNotIn(self.past, r.context["trainings"])

    def test_acceptance_scenario(self):
        self.book(self.u1, self.morning)
        r = self.book(self.u2, self.morning)
        self.assertContains(r, "Свободных мест больше нет")

        b1 = Booking.objects.get(user=self.u1)
        self.client.force_login(self.u1)
        self.client.post(reverse("booking_cancel", args=[b1.pk]))
        self.client.post(reverse("booking_cancel", args=[b1.pk]))  # повторная отмена
        self.morning.refresh_from_db()
        self.assertEqual(self.morning.free_slots, 1)

        r = self.book(self.u2, self.morning)
        self.assertContains(r, "успешно")
        self.morning.refresh_from_db()
        self.assertEqual(self.morning.free_slots, 0)

        self.client.force_login(self.u1)
        r = self.client.get(reverse("my_bookings"))
        self.assertContains(r, "Статус: Отменена")
        self.client.force_login(self.u2)
        r = self.client.get(reverse("my_bookings"))
        self.assertContains(r, "Статус: Активна")

        active = Booking.objects.filter(training=self.morning, status="active")
        self.assertEqual([b.user for b in active], [self.u2])

    def test_rebook_and_duplicate_and_past(self):
        self.book(self.u1, self.evening)
        r = self.book(self.u1, self.evening)
        self.assertContains(r, "уже записаны")
        b = Booking.objects.get(user=self.u1, training=self.evening)
        self.client.post(reverse("booking_cancel", args=[b.pk]))
        r = self.book(self.u1, self.evening)
        self.assertContains(r, "успешно")
        self.assertEqual(Booking.objects.filter(user=self.u1, training=self.evening).count(), 2)

        r = self.book(self.u1, self.past)
        self.assertContains(r, "уже началась")

    def test_guest_sees_login_prompt(self):
        r = self.client.get(reverse("training_detail", args=[self.morning.pk]))
        self.assertContains(r, "Войдите в аккаунт")
        r = self.client.post(reverse("training_book", args=[self.morning.pk]), {"comment": ""})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Booking.objects.count(), 0)

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, F, Max, Min, Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView, ListView

from .forms import BookingForm, TrainingFilterForm
from .models import Booking, Training

ACTIVE_BOOKINGS = Count("bookings", filter=Q(bookings__status=Booking.Status.ACTIVE))


class TrainingListView(ListView):
    model = Training
    template_name = "fitness/training_list.html"
    context_object_name = "trainings"

    def get_filtered_queryset(self):
        qs = Training.objects.filter(starts_at__gt=timezone.now())
        self.filter_form = TrainingFilterForm(self.request.GET or None)
        if self.filter_form.is_valid():
            q = self.filter_form.cleaned_data["q"].strip()
            direction = self.filter_form.cleaned_data["direction"]
            if q:
                qs = qs.filter(title__icontains=q)
            if direction:
                qs = qs.filter(direction=direction)
        return qs

    def get_queryset(self):
        self.filtered = self.get_filtered_queryset()
        return self.filtered.annotate(active_count=ACTIVE_BOOKINGS).order_by("starts_at")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["filter_form"] = self.filter_form
        ctx["summary"] = self.filtered.aggregate(
            total=Count("id"),
            slots_sum=Sum("free_slots"),
            slots_avg=Avg("free_slots"),
            slots_min=Min("free_slots"),
            slots_max=Max("free_slots"),
        )
        return ctx


class TrainingDetailView(DetailView):
    model = Training
    template_name = "fitness/training_detail.html"
    context_object_name = "training"

    def get_queryset(self):
        return Training.objects.annotate(active_count=ACTIVE_BOOKINGS)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_authenticated:
            ctx["form"] = kwargs.get("form") or BookingForm()
            ctx["my_active_booking"] = Booking.objects.filter(
                training=self.object, user=user, status=Booking.Status.ACTIVE
            ).first()
        return ctx


class BookTrainingView(LoginRequiredMixin, View):
    """Запись на тренировку: пользователь — из request.user, тренировка — из URL."""

    def post(self, request, pk):
        training = get_object_or_404(Training, pk=pk)
        form = BookingForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Проверьте комментарий.")
            return redirect(training)

        error = None
        try:
            with transaction.atomic():
                # Блокируем строку тренировки, чтобы параллельные запросы шли по очереди.
                training = Training.objects.select_for_update().get(pk=pk)
                if training.starts_at <= timezone.now():
                    error = "Тренировка уже началась — запись закрыта."
                elif Booking.objects.filter(
                    training=training, user=request.user, status=Booking.Status.ACTIVE
                ).exists():
                    error = "Вы уже записаны на эту тренировку."
                elif training.free_slots <= 0:
                    error = "Свободных мест больше нет"
                else:
                    updated = Training.objects.filter(pk=pk, free_slots__gt=0).update(
                        free_slots=F("free_slots") - 1
                    )
                    if not updated:
                        error = "Свободных мест больше нет"
                    else:
                        booking = form.save(commit=False)
                        booking.training = training
                        booking.user = request.user
                        booking.save()
        except IntegrityError:
            error = "Вы уже записаны на эту тренировку."

        if error:
            messages.error(request, error)
        else:
            messages.success(request, "Вы успешно записались на тренировку!")
        return redirect(training)


class MyBookingsView(LoginRequiredMixin, ListView):
    template_name = "fitness/my_bookings.html"
    context_object_name = "bookings"

    def get_queryset(self):
        return (
            Booking.objects.filter(user=self.request.user)
            .select_related("training")
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["now"] = timezone.now()
        return ctx


class CancelBookingView(LoginRequiredMixin, View):
    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk, user=request.user)
        with transaction.atomic():
            if booking.training.starts_at <= timezone.now():
                messages.error(request, "Нельзя отменить запись на прошедшую тренировку.")
                return redirect("my_bookings")
            # Условное обновление: повторная отмена ничего не изменит и место не вернёт.
            changed = Booking.objects.filter(
                pk=booking.pk, status=Booking.Status.ACTIVE
            ).update(status=Booking.Status.CANCELLED)
            if changed:
                Training.objects.filter(pk=booking.training_id).update(
                    free_slots=F("free_slots") + 1
                )
        if changed:
            messages.success(request, "Запись отменена, место освобождено.")
        else:
            messages.info(request, "Эта запись уже отменена.")
        return redirect("my_bookings")

from django.contrib import admin

from .models import Booking, Training


@admin.register(Training)
class TrainingAdmin(admin.ModelAdmin):
    list_display = ("title", "direction", "trainer_name", "starts_at", "free_slots")
    list_filter = ("direction", "trainer_name")
    search_fields = ("title", "trainer_name")
    ordering = ("starts_at",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("training", "client_name", "comment", "status", "created_at")
    list_filter = ("training", "status")
    search_fields = ("user__username", "user__first_name", "user__last_name", "comment")
    list_select_related = ("training", "user")

    @admin.display(description="Клиент", ordering="user__username")
    def client_name(self, obj):
        return obj.user.get_full_name() or obj.user.username

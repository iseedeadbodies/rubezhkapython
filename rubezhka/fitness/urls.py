from django.urls import path

from . import views

urlpatterns = [
    path("", views.TrainingListView.as_view(), name="training_list"),
    path("trainings/<int:pk>/", views.TrainingDetailView.as_view(), name="training_detail"),
    path("trainings/<int:pk>/book/", views.BookTrainingView.as_view(), name="training_book"),
    path("my/", views.MyBookingsView.as_view(), name="my_bookings"),
    path("bookings/<int:pk>/cancel/", views.CancelBookingView.as_view(), name="booking_cancel"),
]

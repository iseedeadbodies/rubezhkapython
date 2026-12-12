from django import forms

from .models import Booking, Training


class TrainingFilterForm(forms.Form):
    q = forms.CharField(label="Название", required=False)
    direction = forms.ChoiceField(
        label="Направление",
        required=False,
        choices=[("", "Все направления")] + list(Training.Direction.choices),
    )


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["comment"]
        labels = {"comment": "Комментарий для тренера"}
        widgets = {
            "comment": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Например: Впервые на занятии"}
            )
        }

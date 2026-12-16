from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Encargo


class RegistroForm(UserCreationForm):
    email = forms.EmailField(required=True, max_length=254, label='Correo electrónico')

    class Meta(UserCreationForm.Meta):
        fields = ('username', 'first_name', 'email')
        labels = {
            'username': 'Usuario',
            'first_name': 'Nombre',
        }

    def clean_email(self):
        email = self.cleaned_data['email']
        user_model = get_user_model()
        if user_model.objects.filter(email__iexact=email).exists():
            raise ValidationError('Este correo electrónico ya está registrado.')
        return email


class EncargoForm(forms.ModelForm):
    cantidad = forms.IntegerField(
        min_value=1,
        max_value=3,
        widget=forms.NumberInput(attrs={'min': 1, 'max': 3}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['fecha_retiro'].widget.attrs['min'] = timezone.localdate().isoformat()

    class Meta:
        model = Encargo
        fields = ('fecha_retiro', 'cantidad')
        widgets = {
            'fecha_retiro': forms.DateInput(attrs={'type': 'date'}),
        }
        labels = {
            'fecha_retiro': 'Fecha de retiro',
            'cantidad': 'Cantidad',
        }

    def clean_fecha_retiro(self):
        fecha_retiro = self.cleaned_data['fecha_retiro']
        if fecha_retiro < timezone.localdate():
            raise ValidationError('La fecha de retiro no puede ser anterior a hoy.')
        return fecha_retiro

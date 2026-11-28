from django import forms
from django.contrib.auth.models import User


class RegistroAspiranteForm(forms.Form):
    email = forms.EmailField(
        label="Correo electronico institucional o personal",
        max_length=150,
        widget=forms.EmailInput(
            attrs={
                "class": "form-input-gov",
                "placeholder": "aspirante@correo.mx",
                "autocomplete": "email",
                "required": True,
            }
        ),
    )
    username = forms.CharField(
        label="Nombre de usuario para acceso",
        max_length=80,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-input-gov",
                "placeholder": "Dejar vacio para usar su correo como usuario",
                "autocomplete": "username",
            }
        ),
    )
    password = forms.CharField(
        label="Contrasena de resguardo",
        min_length=8,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input-gov",
                "placeholder": "Minimo 8 caracteres alfanumericos",
                "autocomplete": "new-password",
                "required": True,
            }
        ),
    )
    password_confirm = forms.CharField(
        label="Confirmar contrasena",
        min_length=8,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input-gov",
                "placeholder": "Repita su contrasena",
                "autocomplete": "new-password",
                "required": True,
            }
        ),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("Este correo electronico ya cuenta con un expediente registrado. Inicie sesion para retomar su tramite.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email", "")
        username = (cleaned_data.get("username") or "").strip()
        if not username and email:
            username = email
            cleaned_data["username"] = username

        if username and User.objects.filter(username__iexact=username).exists():
            self.add_error("username", "Este nombre de usuario ya esta en uso. Elija otro o inicie sesion.")

        pwd = cleaned_data.get("password")
        pwd2 = cleaned_data.get("password_confirm")
        if pwd and pwd2 and pwd != pwd2:
            self.add_error("password_confirm", "Las contrasenas ingresadas no coinciden.")
        return cleaned_data


class LoginAspiranteForm(forms.Form):
    identificador = forms.CharField(
        label="Usuario o Correo Electronico",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "form-input-gov",
                "placeholder": "usuario o correo@ejemplo.mx",
                "autocomplete": "username",
                "required": True,
            }
        ),
    )
    password = forms.CharField(
        label="Contrasena",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input-gov",
                "placeholder": "Ingrese su contrasena",
                "autocomplete": "current-password",
                "required": True,
            }
        ),
    )

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password

from .models import Profile


User = get_user_model()


class StyledAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="Логин",
        widget=forms.TextInput(
            attrs={"class": "form-input", "placeholder": "Введите логин"}
        ),
    )
    password = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"class": "form-input", "placeholder": "Введите пароль"}
        ),
    )


class BaseRegistrationForm(forms.ModelForm):
    password = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"class": "form-input", "placeholder": "Минимум 8 символов"}
        ),
    )
    password2 = forms.CharField(
        label="Повторите пароль",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"class": "form-input", "placeholder": "Повторите пароль"}
        ),
    )
    address = forms.CharField(
        label="Адрес",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )
    postal_code = forms.CharField(
        label="Почтовый индекс",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )
    city = forms.CharField(
        label="Город",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email"]
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-input"}),
            "first_name": forms.TextInput(attrs={"class": "form-input"}),
            "last_name": forms.TextInput(attrs={"class": "form-input"}),
            "email": forms.EmailInput(attrs={"class": "form-input"}),
        }
        labels = {
            "username": "Логин",
            "first_name": "Имя",
            "last_name": "Фамилия",
            "email": "Email",
        }

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Пользователь с таким логином уже существует.")
        return username

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password, self.instance)
        return password

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password2 = cleaned_data.get("password2")
        if password and password2 and password != password2:
            self.add_error("password2", "Пароли не совпадают.")
        return cleaned_data

    def build_profile_defaults(self):
        return {
            "address": self.cleaned_data.get("address", ""),
            "postal_code": self.cleaned_data.get("postal_code", ""),
            "city": self.cleaned_data.get("city", ""),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
            Profile.objects.update_or_create(
                user=user,
                defaults=self.build_profile_defaults(),
            )
        return user


class UserRegistrationForm(BaseRegistrationForm):
    pass


class SupplierRegistrationForm(BaseRegistrationForm):
    company_name = forms.CharField(
        label="Название компании",
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )
    company_phone = forms.CharField(
        label="Телефон компании",
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )
    company_address = forms.CharField(
        label="Адрес компании",
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )
    tax_id = forms.CharField(
        label="УНП / ИНН",
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )
    contact_person = forms.CharField(
        label="Контактное лицо",
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )

    def build_profile_defaults(self):
        defaults = super().build_profile_defaults()
        defaults.update(
            {
                "is_supplier": True,
                "company_name": self.cleaned_data.get("company_name", ""),
                "company_phone": self.cleaned_data.get("company_phone", ""),
                "company_address": self.cleaned_data.get("company_address", ""),
                "tax_id": self.cleaned_data.get("tax_id", ""),
                "contact_person": self.cleaned_data.get("contact_person", ""),
            }
        )
        return defaults


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(
        label="Имя",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )
    last_name = forms.CharField(
        label="Фамилия",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )
    email = forms.EmailField(
        label="Email",
        required=False,
        widget=forms.EmailInput(attrs={"class": "form-input"}),
    )

    class Meta:
        model = Profile
        fields = [
            "first_name",
            "last_name",
            "email",
            "address",
            "postal_code",
            "city",
            "company_name",
            "company_phone",
            "company_address",
            "tax_id",
            "contact_person",
        ]
        widgets = {
            "address": forms.TextInput(attrs={"class": "form-input"}),
            "postal_code": forms.TextInput(attrs={"class": "form-input"}),
            "city": forms.TextInput(attrs={"class": "form-input"}),
            "company_name": forms.TextInput(attrs={"class": "form-input"}),
            "company_phone": forms.TextInput(attrs={"class": "form-input"}),
            "company_address": forms.TextInput(attrs={"class": "form-input"}),
            "tax_id": forms.TextInput(attrs={"class": "form-input"}),
            "contact_person": forms.TextInput(attrs={"class": "form-input"}),
        }
        labels = {
            "address": "Адрес",
            "postal_code": "Почтовый индекс",
            "city": "Город",
            "company_name": "Название компании",
            "company_phone": "Телефон компании",
            "company_address": "Адрес компании",
            "tax_id": "УНП / ИНН",
            "contact_person": "Контактное лицо",
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user")
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name
        self.fields["email"].initial = user.email
        if not getattr(self.instance, "is_supplier", False):
            for field_name in [
                "company_name",
                "company_phone",
                "company_address",
                "tax_id",
                "contact_person",
            ]:
                self.fields.pop(field_name, None)

    def save(self, commit=True):
        profile = super().save(commit=False)
        self.user.first_name = self.cleaned_data.get("first_name", "")
        self.user.last_name = self.cleaned_data.get("last_name", "")
        self.user.email = self.cleaned_data.get("email", "")
        if commit:
            self.user.save()
            profile.user = self.user
            profile.save()
        return profile

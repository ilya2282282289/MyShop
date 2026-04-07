from django import forms
from django.utils.text import slugify

from .models import Product


class FeedbackForm(forms.Form):
    name = forms.CharField(
        max_length=120,
        label="Ваше имя",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Как к вам обращаться",
            }
        ),
    )
    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(
            attrs={
                "placeholder": "name@example.com",
            }
        ),
    )
    subject = forms.CharField(
        max_length=180,
        label="Тема",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Коротко о вашем вопросе",
            }
        ),
    )
    message = forms.CharField(
        label="Сообщение",
        widget=forms.Textarea(
            attrs={
                "placeholder": "Опишите вопрос или предложение",
                "rows": 6,
            }
        ),
    )


class SupplierProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "category",
            "name",
            "slug",
            "description",
            "price",
            "stock",
            "available",
            "is_popular",
            "image",
        ]
        widgets = {
            "category": forms.Select(attrs={"class": "form-input"}),
            "name": forms.TextInput(attrs={"class": "form-input"}),
            "slug": forms.TextInput(
                attrs={"class": "form-input", "placeholder": "Можно оставить пустым"}
            ),
            "description": forms.Textarea(attrs={"class": "form-input", "rows": 5}),
            "price": forms.NumberInput(attrs={"class": "form-input", "step": "0.01", "min": "0"}),
            "stock": forms.NumberInput(attrs={"class": "form-input", "min": "0"}),
            "available": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
            "is_popular": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-input"}),
        }
        labels = {
            "category": "Категория",
            "name": "Название товара",
            "slug": "Слаг",
            "description": "Описание",
            "price": "Цена",
            "stock": "Остаток",
            "available": "Показывать в каталоге",
            "is_popular": "Показывать как популярный",
            "image": "Изображение",
        }

    def clean_slug(self):
        slug = (self.cleaned_data.get("slug") or "").strip()
        name = self.cleaned_data.get("name") or ""
        return slug or slugify(name)

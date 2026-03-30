from django import forms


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

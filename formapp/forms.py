from django.contrib.auth.hashers import make_password
from django import forms
from .models import Profile, SurveyResponse, Book, BookReview
from formapp.formsCustom import CustomModelForm

class SurveyForm(CustomModelForm):
    class Meta:
        model = SurveyResponse
        fields = ['name', 'rating']
        widgets = {
            'rating': forms.RadioSelect,
        }
        labels = {
            'name': 'Ваше имя',
            'rating': 'Оцените наш сервис',
        }
    def __init__(self, *args, **kwargs):
        super(SurveyForm, self).__init__(*args, **kwargs)
        self.fields['rating'].empty_label = "Выберите вариант"
        self.fields['rating'].required = False


class ProfileForm(CustomModelForm):
    class Meta:
        model = Profile
        fields = '__all__'
        labels = {
            'first_name': 'Имя',
            'last_name': 'Фамилия',
            #'photo': 'Фото',
            'telegram': 'Телеграм',
            'city': 'Город',
            #'profession': 'Профессия',
            'bio': 'О себе',
            'hobbies': 'Хобби',
            'password': 'Пароль',
        }
        sublabels = {
            'first_name': 'Введите Имя',
            'last_name': 'Введите Фамилия',
            'hobbies': 'Введите Хобби'
        }
        widgets = {
            'rating': forms.RadioSelect,
            'hobbies': forms.CheckboxSelectMultiple,
            'password': forms.PasswordInput,
        }
        
    def __init__(self, *args, **kwargs):
        super(ProfileForm, self).__init__(*args, **kwargs)
        self.fields['variant'].empty_label = "Выберите вариант"
        #self.fields['variant'].required = False
        self.fields['rating'].empty_label = "Выберите вариант"
        #self.fields['rating'].required = False

    def save(self, commit=True):
        profile = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            profile.password = make_password(password)
        if commit:
            profile.save()
        return profile

class BookForm(CustomModelForm):
    class Meta:
        model = Book
        fields = ['name', 'description']
        icons = {'name':'fa-solid fa-book'}

class BookReviewForm(CustomModelForm):
    class Meta:
        model = BookReview
        fields = ['book', 'review_text']
        icons = {'book':'fa-solid fa-book', 'review_text':'fa-solid fa-comment'}

    def __init__(self, *args, **kwargs):
        super(BookReviewForm, self).__init__(*args, **kwargs)
        self.fields['book'].empty_label = "Выберете"


            


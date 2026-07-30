from django.db import models

# Create your models here.
class ChoiseVariants(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name

class Hobby(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name

class Profile(models.Model):
    first_name = models.CharField(max_length=20, blank=True, null=True)
    last_name = models.CharField(max_length=20,db_index=True)
    #photo = models.ImageField(upload_to='photos')
    telegram = models.CharField(max_length=20)
    city = models.CharField(max_length=20)
    profession = models.CharField(max_length=50, verbose_name="Pro")
    bio = models.TextField()
    variant = models.ForeignKey(ChoiseVariants, on_delete=models.SET_NULL, null=True, blank=True)
    hobbies = models.ManyToManyField(Hobby, blank=True)
    password = models.CharField(max_length=128, verbose_name="Пароль", null=True, blank=True)
    bool1 = models.BooleanField(default=False, verbose_name="Bool1") # True/False
    bool2 = models.BooleanField(default=True, verbose_name="Bool2", null=True) # True/False
    date1 = models.DateField(auto_now_add=False, verbose_name="Date1", default="2026-03-09") # 2026-03-09
    date2 = models.DateTimeField(auto_now_add=False, verbose_name="Date2", default="2026-03-09 11:03:00") # 2026-03-09 11:03:00
    decimal1 = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Decimal1", null=True) # 10.2
    duration1 = models.DurationField(verbose_name="Duration1", null=True) # 0:00:00
    email1 = models.EmailField(verbose_name="Email1", null=True) # test@test.ru
    upload = models.FileField(upload_to="uploads/", null=True)
    float1 = models.FloatField(verbose_name="Float1", null=True) # 10.2
    # image1 = models.ImageField(upload_to="images/", null=True)
    interger1 = models.IntegerField(verbose_name="Integer1", null=True) # 10
    json1 = models.JSONField(verbose_name="Json1", null=True) # {"key": "value"}
    urlfield1 = models.URLField(verbose_name="Url1", null=True) # https://google.com

    RATING_CHOICES = [
        ('1', 'Очень плохо'),
        ('2', 'Плохо'),
        ('3', 'Удовлетворительно'),
        ('4', 'Хорошо'),
        ('5', 'Отлично'),
    ]
    rating = models.CharField(max_length=20, choices=RATING_CHOICES, verbose_name="Оцените сервис", default='3')



    class Meta:
        ordering = ['id']
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'

    def __str__(self):
        return f"{self.first_name} {self.last_name}, {self.profession}"


class SurveyResponse(models.Model):
    RATING_CHOICES = [
        ('1', 'Очень плохо'),
        ('2', 'Плохо'),
        ('3', 'Удовлетворительно'),
        ('4', 'Хорошо'),
        ('5', 'Отлично'),
    ]
    name = models.CharField(max_length=100, verbose_name="Ваше имя")
    rating = models.CharField(max_length=20, choices=RATING_CHOICES, verbose_name="Оцените сервис", default='3', blank=True, null=True)

    def __str__(self):
        return f"Отзыв от {self.name}"

class Book(models.Model):
    name = models.CharField("Название книги", max_length=255)
    description = models.TextField("Описание")

    def __str__(self):
        return self.name

class BookReview(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reviews', verbose_name="Книга")
    review_text = models.TextField("Текст отзыва")

    def __str__(self):
        return f"Отзыв для {self.book.name}"
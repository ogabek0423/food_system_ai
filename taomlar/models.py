from django.db import models

class Food(models.Model):
    name = models.CharField(max_length=100)  # AI class
    title = models.CharField(max_length=150) # chiroyli
    price = models.IntegerField()
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="foods/", blank=True)

    def __str__(self):
        return self.title
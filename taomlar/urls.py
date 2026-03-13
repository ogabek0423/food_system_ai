from django.urls import path
from . import views

urlpatterns = [
    path("", views.main_page, name="main"),
    path("single/", views.single_price, name="single_price"),
    path("list/", views.create_list, name="create_list"),
    path("clear/", views.clear_cart, name="clear_cart"),
    path("finish/", views.finish_list, name="finish_list"),
]
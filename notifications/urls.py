from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    path('vapid-key/', views.get_vapid_public_key, name='vapid_key'),
    path('subscribe/', views.subscribe_to_push, name='subscribe'),
]
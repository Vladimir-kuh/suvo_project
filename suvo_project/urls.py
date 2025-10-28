# suvo_project/urls.py

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # Главный маршрут для приложения услуг (диспетчерская)
    path('', include('services.urls')),
    path('notifications/', include('notifications.urls')),
]
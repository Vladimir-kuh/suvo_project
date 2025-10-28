from django.http import JsonResponse
from django.conf import settings
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
import json

# Предполагается, что у нас есть способ получить текущего пользователя.
# В реальном проекте здесь будет request.user, если используется аутентификация Django.
# Для простоты пока будем искать пользователя по ID или другому параметру.
from personnel.models import Employee


def get_vapid_public_key(request):
    """
    Возвращает публичный VAPID ключ для фронтенда.
    """
    return JsonResponse({'public_key': settings.VAPID_PUBLIC_KEY})


@csrf_exempt
@require_POST
def subscribe_to_push(request):
    """
    Сохраняет подписку на Push-уведомления для текущего пользователя.
    """
    try:
        data = json.loads(request.body)
        subscription_data = data.get('subscription')
        
        # TODO: Заменить на реальную логику получения пользователя
        # Например, user = request.user
        # Пока что для теста ищем первого попавшегося сотрудника.
        user_profile = Employee.objects.first() 
        
        if not user_profile:
            return JsonResponse({'error': 'User not found'}, status=404)

        # Проверяем, есть ли уже такая подписка
        endpoint = subscription_data.get('endpoint')
        existing_subscriptions = user_profile.webpush_subscriptions or []
        
        is_exists = any(sub.get('endpoint') == endpoint for sub in existing_subscriptions)

        if not is_exists:
            existing_subscriptions.append(subscription_data)
            user_profile.webpush_subscriptions = existing_subscriptions
            user_profile.save()
            
        return JsonResponse({'status': 'ok'})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

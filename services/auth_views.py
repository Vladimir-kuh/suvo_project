from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from django.contrib import messages

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('request_list')
        else:
            messages.error(request, 'Неверное имя пользователя или пароль.')
    # Если GET-запрос или аутентификация не удалась, остаемся на той же странице
    # В нашем случае, форма входа находится на 'request_list', поэтому перенаправляем туда.
    return redirect('request_list')

def logout_view(request):
    logout(request)
    return redirect('request_list')
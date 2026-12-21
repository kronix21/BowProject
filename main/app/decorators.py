from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login


def admin_required(view_func):
    """Доступ только для администратора (role='admin') или суперпользователя."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), 'login')
        profile = getattr(request.user, 'profile', None)
        is_admin = request.user.is_superuser or (profile and profile.role == 'admin')
        if not is_admin:
            messages.error(request, 'Доступ разрешён только администраторам.')
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return _wrapped
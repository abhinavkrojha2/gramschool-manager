from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied


def role_required(*allowed_roles):
    """Restrict a view to users with one of the specified roles (or superusers)."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if (
                request.user.is_superuser
                or request.user.role == 'DIRECTOR'
                or request.user.role in allowed_roles
            ):
                return view_func(request, *args, **kwargs)
            raise PermissionDenied('You do not have permission to access this page.')

        return _wrapped

    return decorator


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Class-based view mixin enforcing allowed user roles."""

    allowed_roles = ()

    def test_func(self) -> bool:
        user = self.request.user
        return user.is_superuser or user.role == 'DIRECTOR' or user.role in self.allowed_roles

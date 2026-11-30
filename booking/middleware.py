"""Ruslan (week 13): a staff account with a temporary password can open only the "new password" page."""
from django.shortcuts import redirect

OPEN = ("/password/", "/logout/", "/static/", "/lang/")


class ForcePasswordChangeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if (user.is_authenticated and not request.path.startswith(OPEN)
                and getattr(getattr(user, "profile", None), "must_change_password", False)):
            return redirect("password_change")
        return self.get_response(request)

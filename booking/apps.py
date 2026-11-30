from django.apps import AppConfig


class BookingConfig(AppConfig):
    name = "booking"
    default_auto_field = "django.db.models.BigAutoField"   # same ids on every Django version

    def ready(self):
        from . import security  # noqa: F401  Bakhyt: connects the login signals (attempts table)

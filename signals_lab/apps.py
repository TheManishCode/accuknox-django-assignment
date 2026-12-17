from django.apps import AppConfig


class SignalsLabConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "signals_lab"

    def ready(self):
        # Receivers live in signals.py and are connected here, which is the
        # place the Django docs recommend: not the app's root module, not
        # models.py.
        from . import signals  # noqa: F401

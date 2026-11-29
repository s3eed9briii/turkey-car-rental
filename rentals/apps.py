from django.apps import AppConfig


class RentalsConfig(AppConfig):
    name = 'rentals'
    verbose_name = 'Marketplace'

    def ready(self):
        from . import checks  # noqa: F401  (registers the deploy checks)

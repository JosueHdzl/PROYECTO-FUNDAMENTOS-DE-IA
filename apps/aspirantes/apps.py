import logging
import sys
from django.apps import AppConfig

logger = logging.getLogger(__name__)


class AspirantesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.aspirantes'
    verbose_name = 'Gestion de Aspirantes e Identidad KYC'

    def ready(self) -> None:
        """
        Inicializacion controlada del Singleton de IA:
        Evita bloquear comandos administrativos como makemigrations, migrate o collectstatic.
        """
        comandos_excluidos = {
            'makemigrations',
            'migrate',
            'collectstatic',
            'preparar_sistema',
            'shell',
            'test',
        }
        if any(cmd in sys.argv for cmd in comandos_excluidos):
            return

        try:
            from ai_engine.loader import get_ai_loader
            loader = get_ai_loader()
            loader.cargar_modelos_joblib()
        except Exception as exc:
            logger.warning("Inicializacion diferida del motor IA: %s", exc)

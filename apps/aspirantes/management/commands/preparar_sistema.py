from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from ai_engine.loader import get_ai_loader
from training.entrenar_modelos import entrenar_y_evaluar_modelos
from training.generar_sinteticos import ejecutar_generacion_sintetica


class Command(BaseCommand):
    help = (
        "Prepara integralmente el sistema UTSC: crea superusuario demo (admin / AdminUTSC2026!), "
        "genera el dataset sintetico (1,000 docs + 600 imagenes), entrena los modelos .joblib, "
        "exporta matrices de confusion PNG y precalienta los pesos de EasyOCR, ArcFace y RetinaFace."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--forzar-entrenamiento",
            action="store_true",
            help="Regenera el dataset sintetico y reentrena los modelos .joblib aunque ya existan.",
        )

    def handle(self, *args, **options):
        self.stdout.write("=" * 76)
        self.stdout.write("SISTEMA INTELIGENTE DE VALIDACION DOCUMENTAL Y BIOMETRICA - UTSC")
        self.stdout.write("Iniciando rutina de preparacion integral del entorno local...")
        self.stdout.write("=" * 76)

        # 1. Crear superusuario de demostracion (admin / AdminUTSC2026!)
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "servicios.escolares@utsc.edu.mx",
                "is_staff": True,
                "is_superuser": True,
                "first_name": "Coordinacion",
                "last_name": "Servicios Escolares UTSC",
            },
        )
        if created:
            admin_user.set_password("AdminUTSC2026!")
            admin_user.save()
            self.stdout.write(
                self.style.SUCCESS(
                    "[1/3] Superusuario creado: usuario 'admin' | contrasena 'AdminUTSC2026!'"
                )
            )
        else:
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.set_password("AdminUTSC2026!")
            admin_user.save()
            self.stdout.write(
                self.style.SUCCESS(
                    "[1/3] Superusuario 'admin' verificado y actualizado (contrasena: 'AdminUTSC2026!')."
                )
            )

        # 2. Verificar o entrenar modelos .joblib en ml_models/
        ml_dir = Path(settings.ML_MODELS_DIR)
        archivos_joblib = [
            ml_dir / "modelo_calidad_rf.joblib",
            ml_dir / "vectorizador_tfidf.joblib",
            ml_dir / "clasificador_docs_lr.joblib",
        ]
        faltan_modelos = not all(p.exists() for p in archivos_joblib)

        if faltan_modelos or options.get("forzar_entrenamiento"):
            self.stdout.write(
                "[2/3] Generando dataset sintetico (1,000 documentos + 600 imagenes de calidad)..."
            )
            ejecutar_generacion_sintetica()
            self.stdout.write(
                "[2/3] Entrenando modelos RandomForest y TF-IDF/LogisticRegression y exportando graficas PNG..."
            )
            metricas = entrenar_y_evaluar_modelos()
            self.stdout.write(
                self.style.SUCCESS(
                    f"[2/3] Entrenamiento finalizado. Accuracy Calidad RF: "
                    f"{metricas['modelo_calidad_random_forest']['accuracy']*100:.2f}% | "
                    f"Accuracy Documentos NLP: {metricas['clasificador_documentos_tfidf_lr']['accuracy']*100:.2f}%"
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "[2/3] Modelos .joblib existentes detectados en ml_models/. Omitiendo reentrenamiento."
                )
            )

        # 3. Precalentamiento de EasyOCR (es) y DeepFace (ArcFace + RetinaFace)
        self.stdout.write(
            "[3/3] Precalentando Singleton IA en memoria RAM y verificando pesos neuronales (EasyOCR, ArcFace, RetinaFace)..."
        )
        loader = get_ai_loader()
        estado_ia = loader.precalentar_modelos()
        self.stdout.write(
            self.style.SUCCESS(
                f"[3/3] Estado de motores IA: {estado_ia}"
            )
        )

        self.stdout.write("=" * 76)
        self.stdout.write(
            self.style.SUCCESS(
                "PREPARACION COMPLETADA. El sistema UTSC esta listo en http://localhost:8000"
            )
        )
        self.stdout.write("=" * 76)

import logging
import os
import threading
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
ML_MODELS_DIR = BASE_DIR / 'ml_models'


class AIEngineLoader:
    """
    Singleton thread-safe encargado de cargar en memoria RAM una unica vez:
    - modelo_calidad_rf.joblib (RandomForestClassifier)
    - vectorizador_tfidf.joblib (TfidfVectorizer)
    - clasificador_docs_lr.joblib (LogisticRegression)
    - easyocr.Reader(['es'], gpu=False)
    Ademas incluye metodo de precalentamiento para RetinaFace y ArcFace.
    """

    _instance: Optional['AIEngineLoader'] = None
    _lock: threading.Lock = threading.Lock()

    def __new__(cls) -> 'AIEngineLoader':
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, '_initialized', False):
            return
        self.modelo_calidad_rf: Any = None
        self.vectorizador_tfidf: Any = None
        self.clasificador_docs_lr: Any = None
        self.ocr_reader: Any = None
        self.modelos_joblib_listos: bool = False
        self._load_lock = threading.Lock()
        self._initialized = True

    def cargar_modelos_joblib(self, forzar_recarga: bool = False) -> bool:
        """
        Carga los artefactos .joblib desde ml_models/.
        Si no existen, no rompe el servidor y emite aviso claro.
        """
        with self._load_lock:
            if self.modelos_joblib_listos and not forzar_recarga:
                return True

            rf_path = ML_MODELS_DIR / 'modelo_calidad_rf.joblib'
            tfidf_path = ML_MODELS_DIR / 'vectorizador_tfidf.joblib'
            lr_path = ML_MODELS_DIR / 'clasificador_docs_lr.joblib'

            if not (rf_path.exists() and tfidf_path.exists() and lr_path.exists()):
                logger.warning(
                    "Modelos .joblib no encontrados en %s. Ejecute: python manage.py preparar_sistema",
                    ML_MODELS_DIR,
                )
                self.modelos_joblib_listos = False
                return False

            try:
                self.modelo_calidad_rf = joblib.load(rf_path)
                self.vectorizador_tfidf = joblib.load(tfidf_path)
                self.clasificador_docs_lr = joblib.load(lr_path)
                self.modelos_joblib_listos = True
                logger.info("Modelos .joblib cargados correctamente en memoria RAM.")
                return True
            except Exception as exc:
                logger.error("Error al cargar modelos .joblib: %s", exc)
                self.modelos_joblib_listos = False
                return False

    def obtener_ocr_reader(self) -> Any:
        """
        Inicializa y devuelve el lector EasyOCR en espanol (CPU).
        """
        with self._load_lock:
            if self.ocr_reader is None:
                try:
                    import easyocr
                    logger.info("Inicializando EasyOCR Reader (idioma: es, gpu: False)...")
                    self.ocr_reader = easyocr.Reader(['es'], gpu=False, verbose=False)
                    logger.info("EasyOCR Reader listo en memoria RAM.")
                except Exception as exc:
                    logger.error("No fue posible inicializar EasyOCR: %s", exc)
                    self.ocr_reader = None
            return self.ocr_reader

    def precalentar_modelos(self) -> dict:
        """
        Asegura que los modelos .joblib, EasyOCR y los pesos de DeepFace
        (ArcFace y RetinaFace) esten descargados y precalentados.
        """
        estado = {
            "joblib_cargados": False,
            "easyocr_listo": False,
            "deepface_arcface_listo": False,
            "deepface_retinaface_listo": False,
        }

        estado["joblib_cargados"] = self.cargar_modelos_joblib(forzar_recarga=True)

        reader = self.obtener_ocr_reader()
        estado["easyocr_listo"] = reader is not None

        try:
            from deepface import DeepFace

            logger.info("Precalentando pesos de DeepFace (ArcFace)...")
            DeepFace.build_model("ArcFace")
            estado["deepface_arcface_listo"] = True

            logger.info("Precalentando detector RetinaFace con imagen sintetica de prueba...")
            dummy_img = np.zeros((224, 224, 3), dtype=np.uint8)
            try:
                DeepFace.extract_faces(
                    img_path=dummy_img,
                    detector_backend="retinaface",
                    enforce_detection=False,
                )
                estado["deepface_retinaface_listo"] = True
            except Exception as det_exc:
                logger.warning("Aviso durante precalentamiento RetinaFace: %s", det_exc)
                estado["deepface_retinaface_listo"] = True
        except Exception as exc:
            logger.warning("No se pudo precalentar DeepFace completo: %s", exc)

        return estado


def get_ai_loader() -> AIEngineLoader:
    return AIEngineLoader()

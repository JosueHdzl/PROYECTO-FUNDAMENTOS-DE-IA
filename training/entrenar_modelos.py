import json
import sys
from pathlib import Path
from typing import Dict

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from ai_engine.ocr_classifier import normalizar_texto_nlp
from training.generar_sinteticos import DATASET_DIR, ejecutar_generacion_sintetica

ML_MODELS_DIR = BASE_DIR / "ml_models"
RESULTADOS_DIR = BASE_DIR / "training" / "resultados"


def _guardar_grafica_matriz_confusion(
    cm: np.ndarray,
    etiquetas: list,
    titulo: str,
    ruta_salida: Path,
) -> None:
    """
    Exporta una grafica de matriz de confusion en alta resolucion (PNG)
    con paleta institucional para documentacion academica.
    """
    plt.figure(figsize=(8, 6), dpi=180)
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=etiquetas,
        yticklabels=etiquetas,
        cbar=True,
        linewidths=0.8,
        linecolor="#E2E8F0",
    )
    plt.title(titulo, fontsize=12, fontweight="bold", pad=14, color="#0F172A")
    plt.ylabel("Clase Real", fontsize=10, fontweight="bold", color="#334155")
    plt.xlabel("Prediccion del Modelo IA", fontsize=10, fontweight="bold", color="#334155")
    plt.xticks(rotation=25, ha="right", fontsize=8)
    plt.yticks(rotation=0, fontsize=8)
    plt.tight_layout()
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(str(ruta_salida))
    plt.close()


def entrenar_y_evaluar_modelos() -> Dict:
    """
    1. Carga o genera el dataset sintetico (1,000 documentos + 600 imagenes de calidad).
    2. Divide en Train/Test (80/20 estratificado).
    3. Entrena y serializa en ml_models/:
       - modelo_calidad_rf.joblib (RandomForestClassifier(n_estimators=200, random_state=42))
       - vectorizador_tfidf.joblib (TfidfVectorizer(ngram_range=(1, 3), sublinear_tf=True))
       - clasificador_docs_lr.joblib (LogisticRegression(max_iter=1000, C=2.0))
    4. Imprime classification_report completo en consola y exporta en training/resultados/:
       - matriz_confusion_calidad.png
       - matriz_confusion_documentos.png
       - metricas_resumen.json
    """
    ML_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTADOS_DIR.mkdir(parents=True, exist_ok=True)

    ruta_dataset = DATASET_DIR / "dataset_generado.json"
    if not ruta_dataset.exists():
        documentos_nlp, muestras_calidad = ejecutar_generacion_sintetica()
    else:
        with open(ruta_dataset, "r", encoding="utf-8") as f:
            data = json.load(f)
        documentos_nlp = data["documentos_nlp"]
        muestras_calidad = data["muestras_calidad"]

    # =========================================================================
    # 1. ENTRENAMIENTO DEL CLASIFICADOR DE CALIDAD OPTICA (RandomForest 6 features)
    # =========================================================================
    print("\n" + "=" * 72)
    print("1. ENTRENANDO MODELO DE CALIDAD OPTICA (RandomForestClassifier - 200 trees)")
    print("=" * 72)

    X_cal = np.array([m["features"] for m in muestras_calidad], dtype=np.float64)
    y_cal = np.array([int(m["label"]) for m in muestras_calidad], dtype=np.int32)

    X_cal_train, X_cal_test, y_cal_train, y_cal_test = train_test_split(
        X_cal,
        y_cal,
        test_size=0.20,
        random_state=42,
        stratify=y_cal,
    )

    rf_calidad = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)
    rf_calidad.fit(X_cal_train, y_cal_train)

    y_cal_pred = rf_calidad.predict(X_cal_test)
    nombres_calidad = ["DEGRADADA (0)", "NITIDA (1)"]
    reporte_calidad_txt = classification_report(
        y_cal_test,
        y_cal_pred,
        target_names=nombres_calidad,
        digits=4,
    )
    print(reporte_calidad_txt)

    cm_calidad = confusion_matrix(y_cal_test, y_cal_pred)
    _guardar_grafica_matriz_confusion(
        cm=cm_calidad,
        etiquetas=nombres_calidad,
        titulo="Matriz de Confusion - Clasificador Forense de Calidad Optica (RF)",
        ruta_salida=RESULTADOS_DIR / "matriz_confusion_calidad.png",
    )

    joblib.dump(rf_calidad, ML_MODELS_DIR / "modelo_calidad_rf.joblib")

    # =========================================================================
    # 2. ENTRENAMIENTO DEL CLASIFICADOR NLP DE DOCUMENTOS (TF-IDF + LogisticRegression)
    # =========================================================================
    print("\n" + "=" * 72)
    print("2. ENTRENANDO CLASIFICADOR DOCUMENTAL NLP (TF-IDF 1-3 ngrams + LogisticRegression)")
    print("=" * 72)

    textos_norm = [normalizar_texto_nlp(d["texto"]) for d in documentos_nlp]
    etiquetas_docs = [d["clase"] for d in documentos_nlp]

    X_txt_train, X_txt_test, y_txt_train, y_txt_test = train_test_split(
        textos_norm,
        etiquetas_docs,
        test_size=0.20,
        random_state=42,
        stratify=etiquetas_docs,
    )

    vectorizador = TfidfVectorizer(ngram_range=(1, 3), sublinear_tf=True, max_features=12000)
    X_train_vec = vectorizador.fit_transform(X_txt_train)
    X_test_vec = vectorizador.transform(X_txt_test)

    clf_lr = LogisticRegression(max_iter=1000, C=2.0, random_state=42)
    clf_lr.fit(X_train_vec, y_txt_train)

    y_txt_pred = clf_lr.predict(X_test_vec)
    clases_ordenadas = list(clf_lr.classes_)
    reporte_docs_txt = classification_report(
        y_txt_test,
        y_txt_pred,
        labels=clases_ordenadas,
        digits=4,
    )
    print(reporte_docs_txt)

    cm_docs = confusion_matrix(y_txt_test, y_txt_pred, labels=clases_ordenadas)
    _guardar_grafica_matriz_confusion(
        cm=cm_docs,
        etiquetas=clases_ordenadas,
        titulo="Matriz de Confusion - Clasificador NLP de Documentos UTSC (TF-IDF + LR)",
        ruta_salida=RESULTADOS_DIR / "matriz_confusion_documentos.png",
    )

    joblib.dump(vectorizador, ML_MODELS_DIR / "vectorizador_tfidf.joblib")
    joblib.dump(clf_lr, ML_MODELS_DIR / "clasificador_docs_lr.joblib")

    resumen_metricas = {
        "modelo_calidad_random_forest": {
            "n_estimators": 200,
            "total_muestras": len(muestras_calidad),
            "train_size": len(X_cal_train),
            "test_size": len(X_cal_test),
            "accuracy": round(float(accuracy_score(y_cal_test, y_cal_pred)), 4),
            "precision_macro": round(float(precision_score(y_cal_test, y_cal_pred, average="macro")), 4),
            "recall_macro": round(float(recall_score(y_cal_test, y_cal_pred, average="macro")), 4),
            "f1_macro": round(float(f1_score(y_cal_test, y_cal_pred, average="macro")), 4),
            "matriz_confusion": cm_calidad.tolist(),
        },
        "clasificador_documentos_tfidf_lr": {
            "ngram_range": [1, 3],
            "total_muestras": len(documentos_nlp),
            "train_size": len(X_txt_train),
            "test_size": len(X_txt_test),
            "clases": clases_ordenadas,
            "accuracy": round(float(accuracy_score(y_txt_test, y_txt_pred)), 4),
            "precision_macro": round(float(precision_score(y_txt_test, y_txt_pred, average="macro")), 4),
            "recall_macro": round(float(recall_score(y_txt_test, y_txt_pred, average="macro")), 4),
            "f1_macro": round(float(f1_score(y_txt_test, y_txt_pred, average="macro")), 4),
            "matriz_confusion": cm_docs.tolist(),
        },
    }

    ruta_metricas = RESULTADOS_DIR / "metricas_resumen.json"
    with open(ruta_metricas, "w", encoding="utf-8") as f:
        json.dump(resumen_metricas, f, ensure_ascii=False, indent=2)

    print(f"[UTSC-TRAINING] Modelos serializados en: {ML_MODELS_DIR}")
    print(f"[UTSC-TRAINING] Graficas y metricas guardadas en: {RESULTADOS_DIR}")
    return resumen_metricas


if __name__ == "__main__":
    entrenar_y_evaluar_modelos()

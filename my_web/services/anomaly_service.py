"""Сервис поиска аномалий через Isolation Forest."""

from __future__ import annotations
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from time import perf_counter


def detect_anomalies(df: pd.DataFrame, col_x: str, col_y: str, contamination: float = 0.01) -> dict:
    """
    Ищет аномалии в двумерном пространстве (col_x, col_y).
    contamination — ожидаемая доля аномалий (например, 0.01 = 1%).
    """

    if col_x == col_y:
        raise ValueError("Выберите две разные колонки для осей X и Y")

    # 1. Готовим данные
    clean_df = df[[col_x, col_y]].dropna().copy()
    if len(clean_df) < 100:
        raise ValueError("Слишком мало данных для поиска аномалий")

    X = clean_df[[col_x, col_y]].to_numpy(dtype=float)

    # 2. Обучаем Isolation Forest
    start = perf_counter()
    model = IsolationForest(contamination=contamination, random_state=42, n_jobs=-1)
    # Метка: 1 = норма, -1 = аномалия
    labels = model.fit_predict(X)
    # Оценка аномальности (чем меньше, тем аномальнее)
    scores = model.decision_function(X)
    elapsed_ms = (perf_counter() - start) * 1000

    # 3. Формируем результат
    clean_df['is_anomaly'] = labels == -1
    clean_df['anomaly_score'] = scores

    # Для визуализации (если точек много, сэмплируем для графика)
    # Но аномалии показываем все
    sample_size = min(1000, len(clean_df))
    sample_df = clean_df.sample(sample_size, random_state=42).copy()

    # Принудительно добавляем все аномалии в выборку для графика
    anomalies = clean_df[clean_df['is_anomaly']]
    plot_df = pd.concat([sample_df, anomalies]).drop_duplicates()

    # Данные для графика: используем plot_df (сэмпл нормы + ВСЕ аномалии)
    points = [
        {
            "x": float(row[col_x]),
            "y": float(row[col_y]),
            "anomaly": bool(row["is_anomaly"]),
        }
        for _, row in plot_df.iterrows()
    ]

    # Берём ровно 10 самых низких (аномальных) score
    top_anomalies = anomalies.nsmallest(10, 'anomaly_score')

    top_anomalies_data = [
        {
            "x": float(row[col_x]),
            "y": float(row[col_y]),
            "score": float(row["anomaly_score"]),
        }
        for _, row in top_anomalies.iterrows()
    ]

    return {
        "total_points": len(clean_df),
        "anomalies_found": int(len(anomalies)),
        "elapsed_ms": elapsed_ms,
        "col_x": col_x,
        "col_y": col_y,
        "plot_points": points,
        "top_anomalies": top_anomalies_data
    }
"""API для поиска аномалий."""

from __future__ import annotations
from fastapi import APIRouter, HTTPException
from api.schemas import AnomalyRequest, AnomalyResponse
from services.state import state
from services.anomaly_service import detect_anomalies

router = APIRouter(prefix="/api/anomaly", tags=["anomaly"])

@router.post("/detect", response_model=AnomalyResponse)
def find_anomalies(req: AnomalyRequest) -> AnomalyResponse:
    if not state.is_df_ready:
        raise HTTPException(status_code=503, detail="Датасет не загружен")

    try:
        result = detect_anomalies(state.df, req.col_x, req.col_y)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка модели: {str(e)}")

    return AnomalyResponse(**result)
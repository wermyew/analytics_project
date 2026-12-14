"""Страница поиска аномалий."""

from __future__ import annotations
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from pages.templates import templates
from services.state import state

router = APIRouter(tags=["pages"])

@router.get("/anomaly", response_class=HTMLResponse)
def anomaly_page(request: Request):
    # Достаем все числовые колонки из текущего датасета
    numeric_cols = []
    if state.is_df_ready:
        numeric_cols = state.df.select_dtypes(include=['number']).columns.tolist()

    return templates.TemplateResponse(
        request=request,
        name="anomaly.html",
        context={"page": "anomaly", "numeric_cols": numeric_cols},
    )
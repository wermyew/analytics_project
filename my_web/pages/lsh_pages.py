"""Страница поиска похожих пользователей (MinHash + LSH)."""

from __future__ import annotations
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from pages.templates import templates


router = APIRouter(tags=["pages"])


@router.get("/lsh", response_class=HTMLResponse)
def lsh_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="lsh.html",
        context={"page": "lsh"},
    )
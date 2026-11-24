"""API для поиска похожих пользователей через MinHash + LSH."""

from __future__ import annotations
from fastapi import APIRouter, HTTPException

from api.schemas import (
    LSHSearchRequest,
    LSHSearchResponse,
    LSHUserResult,
    LSHBenchmarkRow,
    LSHBenchmarkResponse,
)
from services.state import state
from services.lsh_service import run_lsh_analysis, run_lsh_benchmark

router = APIRouter(prefix="/api/lsh", tags=["lsh"])


@router.post("/search", response_model=LSHSearchResponse)
def search_similar_users(req: LSHSearchRequest) -> LSHSearchResponse:
    """Ищет пользователей с похожими корзинами (покупками)."""

    if not state.is_df_ready:
        raise HTTPException(status_code=503, detail="Датасет не загружен")

    user_col = state.fields["target"]
    item_col = state.fields["source"]

    try:
        result = run_lsh_analysis(
            df=state.df,
            user_col=user_col,
            item_col=item_col,
            target_user=str(req.target_user),
            num_perm=128,
            width=4,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка LSH: {str(e)}")

    return LSHSearchResponse(
        target_user=str(result["target_user"]),
        candidates_found=result["candidates_found"],
        elapsed_ms=result["elapsed_ms"],
        results=[LSHUserResult(**r).model_dump() for r in result["results"]],
    )


@router.post("/benchmark", response_model=LSHBenchmarkResponse)
def benchmark_lsh(req: LSHSearchRequest) -> LSHBenchmarkResponse:
    """Сравнивает скорость и число кандидатов при разной ширине полосы."""
    if not state.is_df_ready:
        raise HTTPException(status_code=503, detail="Датасет не загружен")

    user_col = state.fields["target"]
    item_col = state.fields["source"]

    try:
        res = run_lsh_benchmark(
            df=state.df,
            user_col=user_col,
            item_col=item_col,
            target_user=str(req.target_user),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка LSH: {str(e)}")

    rows = [LSHBenchmarkRow(**r) for r in res]

    return LSHBenchmarkResponse(
        target_user=str(req.target_user),
        results=rows,
    )
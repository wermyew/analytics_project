"""MinHash + LSH: поиск похожих пользователей по их корзинам."""

from __future__ import annotations
import random
import pandas as pd
from time import perf_counter
from collections import defaultdict

# Глобальное простое число для хеш-функций (больше любого возможного ID товара)
_LARGE_PRIME = 1_000_003
_NUM_HASHES = 128

# Фиксированный seed для воспроизводимости (как в ноутбуке)
_RNG = random.Random(42)


def _generate_hash_params(num_perm: int = _NUM_HASHES, prime: int = _LARGE_PRIME):
    """Генерирует пары (a, b) для формулы h(x) = (a * x + b) % prime."""
    params = []
    for _ in range(num_perm):
        a = _RNG.randint(1, prime - 1)
        b = _RNG.randint(0, prime - 1)
        params.append((a, b))
    return params


def get_user_profiles(df: pd.DataFrame, user_col: str, item_col: str) -> dict[str, set[int]]:
    """Строит профили: user_id -> множество item_id (числовых)."""
    # Оставляем только нужные колонки, убираем NaN
    clean = df[[user_col, item_col]].dropna().drop_duplicates()

    # Превращаем уникальные item_id в числа (ID)
    unique_items = clean[item_col].astype('category').cat.codes.astype(int)
    clean = clean.assign(item_id=unique_items)

    # Группируем: какие товары купил каждый юзер
    profiles = clean.groupby(user_col)['item_id'].agg(set).to_dict()

    # Оставляем только тех, у кого >= 2 товаров
    return {str(u): items for u, items in profiles.items() if len(items) >= 2}


def compute_minhash(profiles: dict[str, set[int]], num_perm: int = _NUM_HASHES) -> dict[str, tuple[int]]:
    """Считает MinHash-подписи для всех профилей."""
    params = _generate_hash_params(num_perm)
    signatures = {}

    for user, items in profiles.items():
        if not items:
            signatures[user] = tuple([_LARGE_PRIME] * num_perm)
            continue

        # Принудительно делаем из items обычные Python-int
        py_items = [int(x) for x in items]

        sig = []
        for a, b in params:
            # Считаем хеш и берем минимум
            min_hash = min((a * x + b) % _LARGE_PRIME for x in py_items)
            sig.append(int(min_hash))
        signatures[user] = tuple(sig)

    return signatures


def build_lsh_index(signatures: dict[str, tuple[int]], width: int = 4) -> dict:
    """Строит LSH-индекс: (номер_полосы, хеш_полосы) -> множество юзеров."""
    index = defaultdict(set)
    for user, sig in signatures.items():
        # Режем подпись на полосы
        for band_idx in range(0, len(sig), width):
            band = sig[band_idx: band_idx + width]
            if len(band) == width:
                index[(band_idx // width, band)].add(user)
    return index


def find_lsh_candidates(user: str, signatures: dict[str, tuple[int]], index: dict, width: int = 4) -> set[str]:
    """Ищет кандидатов для пользователя, используя его полосы."""
    if user not in signatures:
        return set()

    candidates = set()
    sig = signatures[user]
    for band_idx in range(0, len(sig), width):
        band = sig[band_idx: band_idx + width]
        if len(band) == width:
            candidates.update(index[(band_idx // width, band)])

    candidates.discard(user)
    return candidates


def exact_jaccard(set1: set, set2: set) -> float:
    """Точное сходство Жаккара."""
    if not set1 and not set2:
        return 1.0
    return len(set1 & set2) / len(set1 | set2)


def run_lsh_analysis(
        df: pd.DataFrame,
        user_col: str,
        item_col: str,
        target_user: str,
        num_perm: int = 128,
        width: int = 4
) -> dict:
    """Полный пайплайн: от данных до списка похожих."""
    start = perf_counter()

    profiles = get_user_profiles(df, user_col, item_col)
    if target_user not in profiles:
        raise ValueError(f"Пользователь {target_user} не найден (или у него < 2 покупок)")

    signatures = compute_minhash(profiles, num_perm)
    index = build_lsh_index(signatures, width)
    candidates = find_lsh_candidates(target_user, signatures, index, width)

    target_items = profiles[target_user]
    target_sig = signatures[target_user]

    results = []
    for cand in candidates:
        # 1. Точный Жаккар
        jac = exact_jaccard(target_items, profiles[cand])

        # 2. Оценка по MinHash (доля совпавших чисел в подписи)
        cand_sig = signatures[cand]
        if len(target_sig) > 0:
            matches = sum(1 for x, y in zip(target_sig, cand_sig) if x == y)
            minhash_est = matches / len(target_sig)
        else:
            minhash_est = 0.0

        # Если вдруг получился NaN, ставим 0
        if minhash_est != minhash_est:  # проверка на NaN
            minhash_est = 0.0

        results.append({
            "user": cand,
            "jaccard": round(jac, 4),
            "minhash_est": round(minhash_est, 4)  # Добавили
        })

    results.sort(key=lambda x: x["jaccard"], reverse=True)
    elapsed_ms = (perf_counter() - start) * 1000

    return {
        "target_user": target_user,
        "candidates_found": len(candidates),
        "elapsed_ms": elapsed_ms,
        "results": results[:20]
    }


def run_lsh_benchmark(
        df: pd.DataFrame,
        user_col: str,
        item_col: str,
        target_user: str
) -> list[dict]:
    """Эксперимент Б: прогоняет LSH с разной длиной подписи (64, 128, 256)."""

    profiles = get_user_profiles(df, user_col, item_col)
    if target_user not in profiles:
        raise ValueError(f"Пользователь {target_user} не найден")

    results = []
    width = 4  # Фиксируем ширину полосы

    for num_perm in [64, 128, 256]:
        # Замеряем время только на создание подписей и поиск
        start = perf_counter()
        signatures = compute_minhash(profiles, num_perm)
        index = build_lsh_index(signatures, width)
        candidates = find_lsh_candidates(target_user, signatures, index, width)
        elapsed_ms = (perf_counter() - start) * 1000

        results.append({
            "num_perm": num_perm,
            "bands": num_perm // width,
            "candidates": len(candidates),
            "time_ms": round(elapsed_ms, 2)
        })

    return results
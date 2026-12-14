// Поиск похожих пользователей через MinHash + LSH.

const runBtn = document.getElementById("run-lsh");
const userInput = document.getElementById("target-user");
const resultBox = document.getElementById("lsh-result");
const errorBox = document.getElementById("lsh-error");

const benchBtn = document.getElementById("run-bench");
const benchResult = document.getElementById("bench-result");
const benchError = document.getElementById("bench-error");

// ---------------- Основной поиск ----------------

function showError(msg) {
    errorBox.style.display = "block";
    errorBox.textContent = msg;
    errorBox.classList.remove("hidden");
    resultBox.classList.add("hidden");
}

function hideError() {
    errorBox.style.display = "none";
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
}

runBtn.addEventListener("click", async () => {
    hideError();
    benchError.classList.add("hidden");
    benchError.textContent = "";

    if (!targetUser) {
        showError("Введите ID пользователя");
        return;
    }

    runBtn.disabled = true;
    runBtn.innerHTML = `<span class="spinner"></span>Ищу (это займет ~2 сек)...`;

    try {
        const r = await fetch("/api/lsh/search", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ target_user: targetUser })
        });

        const data = await r.json();
        if (!r.ok) {
            throw new Error(data.detail || `HTTP ${r.status}`);
        }

        if (data.results.length === 0) {
            resultBox.classList.remove("hidden");
            resultBox.innerHTML = `
                <p>Для пользователя <strong>${data.target_user}</strong> не найдено похожих.
                Возможно, у него слишком уникальная корзина.</p>
                <p class="muted">Время: ${data.elapsed_ms.toFixed(0)} ms</p>
            `;
            return;
        }

        // Рендер таблицы с тремя колонками
        const rows = data.results.map(u => `
            <tr>
                <td><strong>${u.user}</strong></td>
                <td>${(u.jaccard * 100).toFixed(1)}%</td>
                <td>${u.minhash_est != null && !isNaN(u.minhash_est) ? (u.minhash_est * 100).toFixed(1) + "%" : "—"}</td>
            </tr>
        `).join("");

        resultBox.classList.remove("hidden");
        resultBox.innerHTML = `
            <p>Для пользователя <strong>${data.target_user}</strong> найдено кандидатов:
               <strong>${data.candidates_found}</strong> (из всех пользователей).</p>

            <table class="table" style="margin-top: 15px; max-width: 550px;">
                <thead>
                    <tr>
                        <th>Похожий пользователь</th>
                        <th>Точный Жаккар</th>
                        <th>Оценка MinHash</th>
                    </tr>
                </thead>
                <tbody>
                    ${rows}
                </tbody>
            </table>

            <div class="metric-row">
                <div class="metric">
                    <span class="metric-label">Время работы</span>
                    <span class="metric-value">${data.elapsed_ms.toFixed(0)} ms</span>
                </div>
            </div>
        `;
    } catch (e) {
        showError("Ошибка: " + e.message);
    } finally {
        runBtn.disabled = false;
        runBtn.textContent = "Искать";
    }
});


// ---------------- Бенчмарк ----------------

benchBtn.addEventListener("click", async () => {
    benchError.classList.add("hidden");
    errorBox.classList.add("hidden");
    errorBox.textContent = "";

    if (!targetUser) {
        benchError.textContent = "Введите ID пользователя";
        benchError.classList.remove("hidden");
        return;
    }

    benchBtn.disabled = true;
    benchBtn.innerHTML = `<span class="spinner"></span>Считаю (может занять пару секунд)...`;

    try {
        const r = await fetch("/api/lsh/benchmark", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ target_user: targetUser })
        });
        const data = await r.json();
        if (!r.ok) throw new Error(data.detail || `HTTP ${r.status}`);

        const rows = data.results.map(row => `
            <tr>
                <td>${row.num_perm}</td>
                <td>${row.bands}</td>
                <td>${row.candidates}</td>
                <td>${row.time_ms.toFixed(2)} ms</td>
            </tr>
        `).join("");

        benchResult.classList.remove("hidden");
        benchResult.innerHTML = `
            <p>Результаты для пользователя <strong>${data.target_user}</strong> (Эксперимент Б):</p>
            <table class="table" style="max-width: 600px;">
                <thead>
                    <tr>
                        <th>Длина подписи (хешей)</th>
                        <th>Кол-во полос</th>
                        <th>Найдено кандидатов</th>
                        <th>Время работы</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
            <p class="muted" style="margin-top: 10px;">
                Чем больше хешей (256), тем точнее MinHash предсказывает Жаккара,
                но тем дольше строятся подписи.
            </p>
        `;
    } catch (e) {
        benchError.textContent = "Ошибка: " + e.message;
        benchError.classList.remove("hidden");
        benchResult.classList.add("hidden");
    } finally {
        benchBtn.disabled = false;
        benchBtn.textContent = "Запустить бенчмарк";
    }
});
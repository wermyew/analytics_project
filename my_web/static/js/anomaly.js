const runBtn = document.getElementById("run-anomaly");
const colX = document.getElementById("col-x");
const colY = document.getElementById("col-y");
const resultBox = document.getElementById("anomaly-result");
const errorBox = document.getElementById("anomaly-error");

function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove("hidden");
    resultBox.classList.add("hidden");
}

runBtn.addEventListener("click", async () => {
    errorBox.classList.add("hidden");
    errorBox.textContent = "";          // очищаем старый текст
    runBtn.disabled = true;
    runBtn.innerHTML = `<span class="spinner"></span>Считаю...`;

    try {
        const r = await fetch("/api/anomaly/detect", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ col_x: colX.value, col_y: colY.value })
        });
        const data = await r.json();
        if (!r.ok) throw new Error(data.detail || `HTTP ${r.status}`);

        // Готовим данные для Plotly
        const normals = data.plot_points.filter(p => !p.anomaly);
        const anomalies = data.plot_points.filter(p => p.anomaly);

        const traceNormals = {
            x: normals.map(p => p.x),
            y: normals.map(p => p.y),
            mode: 'markers',
            type: 'scatter',
            name: 'Норма',
            marker: { color: '#1f77b4', size: 5, opacity: 0.5 }
        };

        const traceAnomalies = {
            x: anomalies.map(p => p.x),
            y: anomalies.map(p => p.y),
            mode: 'markers',
            type: 'scatter',
            name: 'Аномалии',
            marker: { color: '#d62728', size: 8, symbol: 'x' }
        };

        const layout = {
            title: `Найдено аномалий: ${data.anomalies_found} из ${data.total_points} (${data.elapsed_ms.toFixed(0)} ms)`,
            xaxis: { title: data.col_x },
            yaxis: { title: data.col_y },
            hovermode: 'closest',
            height: 500
        };

        resultBox.classList.remove("hidden");

        // Создаем div для графика
        resultBox.innerHTML = `<div id="plot-div"></div>
            <h3 style="margin-top:20px;">Топ-10 самых аномальных точек</h3>
            <table class="table" style="max-width: 500px;">
                <thead><tr><th>${data.col_x}</th><th>${data.col_y}</th><th>Оценка аномальности</th></tr></thead>
                <tbody>
                    ${data.top_anomalies.map(a => `
                        <tr>
                            <td>${a.x.toFixed(2)}</td>
                            <td>${a.y.toFixed(2)}</td>
                            <td style="color: #d62728;">${a.score.toFixed(4)}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;

        Plotly.newPlot('plot-div', [traceNormals, traceAnomalies], layout);

    } catch (e) {
        showError("Ошибка: " + e.message);
    } finally {
        runBtn.disabled = false;
        runBtn.textContent = "Найти аномалии";
    }
});
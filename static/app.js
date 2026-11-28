let colors = ["#4f46e5", "#0ea5e9", "#10b981", "#f59e0b",
               "#f43f5e", "#8b5cf6", "#14b8a6", "#eab308"];

let loginModal = document.getElementById("login-modal");
let signupModal = document.getElementById("signup-modal");

function openModal(m) { m.classList.add("open"); }
function closeModal(m) { m.classList.remove("open"); }

function money(n) {
    return Math.round(n).toLocaleString("en-IN");
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>\"']/g, ch => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[ch]));
}

function trustClass(t) {
    if (t >= 90) return "trust-good";
    if (t >= 70) return "trust-ok";
    return "trust-bad";
}

function drawCharts(d) {
    Chart.defaults.font.family = "'Segoe UI', Arial, sans-serif";
    Chart.defaults.color = "#5b6478";

    new Chart(document.getElementById("ch-category"), {
        type: "bar",
        data: {
            labels: d.by_category.labels,
            datasets: [{
                data: d.by_category.values,
                backgroundColor: colors,
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true } }
        }
    });

    new Chart(document.getElementById("ch-location"), {
        type: "doughnut",
        data: {
            labels: d.by_location.labels,
            datasets: [{
                data: d.by_location.values,
                backgroundColor: colors,
                borderWidth: 3,
                borderColor: "#ffffff"
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "55%",
            plugins: { legend: { position: "bottom" } }
        }
    });

    new Chart(document.getElementById("ch-trend"), {
        type: "line",
        data: {
            labels: d.trend.labels,
            datasets: [{
                data: d.trend.values,
                borderColor: "#4f46e5",
                backgroundColor: "rgba(79, 70, 229, 0.12)",
                fill: true,
                tension: 0.35,
                pointRadius: 3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true } }
        }
    });

    new Chart(document.getElementById("ch-products"), {
        type: "bar",
        data: {
            labels: d.top_products.labels,
            datasets: [{
                data: d.top_products.values,
                backgroundColor: "#10b981",
                borderRadius: 8
            }]
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { x: { beginAtZero: true } }
        }
    });
}

function fillQuality(files) {
    let body = document.getElementById("quality-rows");
    let notice = document.getElementById("file-mode-notice");
    body.innerHTML = "";

    if (files.length === 0) {
        body.innerHTML = '<tr><td colspan="7" class="empty">No files uploaded yet.</td></tr>';
        notice.style.display = "none";
        document.getElementById("clear-files-btn").disabled = true;
        return;
    }

    document.getElementById("clear-files-btn").disabled = false;
    let genericFiles = files.filter(f => f.mode === "generic");
    if (genericFiles.length) {
        notice.style.display = "block";
        notice.textContent = genericFiles.map(f =>
            f.name + " used Generic Cleaner. Missing retail columns: " +
            ((f.missing_columns || []).join(", ") || "none") +
            ". Retail revenue and sales charts are not generated for this file."
        ).join(" ");
    } else {
        notice.style.display = "none";
        notice.textContent = "";
    }

    for (let f of files) {
        let tr = document.createElement("tr");
        tr.innerHTML =
            "<td>" + escapeHTML(f.name) + "</td>" +
            '<td><span class="mode-pill ' + (f.mode === "generic" ? "generic" : "") + '">' +
            escapeHTML(f.mode || "unknown") + "</span></td>" +
            "<td>" + f.total + "</td>" +
            "<td>" + f.clean + "</td>" +
            "<td>" + f.rejected + "</td>" +
            '<td class="' + trustClass(f.trust) + '">' + f.trust + "%</td>" +
            '<td><button type="button" class="btn-delete-file" data-filename="' +
            escapeHTML(f.name) + '">Delete</button></td>';
        body.appendChild(tr);
    }

    body.querySelectorAll(".btn-delete-file").forEach(button => {
        button.addEventListener("click", async () => {
            const filename = button.dataset.filename;
            if (!confirm('Delete "' + filename + '" and all of its generated outputs?')) return;
            button.disabled = true;
            try {
                const response = await fetch("/api/files/" + encodeURIComponent(filename), {
                    method: "DELETE"
                });
                const result = await response.json();
                if (!response.ok || !result.ok) throw new Error(result.message || "Delete failed.");
                window.location.reload();
            } catch (error) {
                alert(error.message || "Could not delete this file.");
                button.disabled = false;
            }
        });
    });
}

function fillInsights(list) {
    Chart.defaults.font.family = "'Segoe UI', Arial, sans-serif";
    Chart.defaults.color = "#5b6478";

    let sec = document.getElementById("sec-insights");
    let box = document.getElementById("insights-rows");
    box.innerHTML = "";

    // No non-retail files: hide the whole section.
    if (!list || list.length === 0) {
        sec.style.display = "none";
        return;
    }
    sec.style.display = "";

    list.forEach((g, fi) => {
        let html = '<h3 style="margin:18px 0 6px">' + escapeHTML(g.filename) + "</h3>";
        html += '<p style="color:#8a93a8;font-size:13px">' +
            g.rows + " rows · " + g.columns.length + " columns: " +
            g.columns.map(escapeHTML).join(", ") + "</p>";

        // Numeric columns: min / max / average table + grouped bar chart.
        let nums = Object.keys(g.numeric || {});
        if (nums.length) {
            html += '<table class="qtable"><thead><tr>' +
                "<th>Numeric column</th><th>Min</th><th>Max</th><th>Average</th>" +
                "</tr></thead><tbody>";
            for (let c of nums) {
                let n = g.numeric[c];
                html += "<tr><td>" + c + "</td><td>" + n.min +
                    "</td><td>" + n.max + "</td><td>" + n.avg + "</td></tr>";
            }
            html += "</tbody></table>";
            html += '<div class="chart-box"><canvas id="ins-num-' +
                fi + '"></canvas></div>';
        }

        // Text columns: top-8 values table + bar chart for each.
        let tops = Object.keys(g.tops || {});
        tops.forEach((c, ti) => {
            html += '<h4 style="margin:14px 0 4px">Top values: ' + escapeHTML(c) + "</h4>";
            html += '<div class="chart-box"><canvas id="ins-top-' +
                fi + "-" + ti + '"></canvas></div>';
            html += '<table class="qtable"><thead><tr>' +
                "<th>Value</th><th>Count</th></tr></thead><tbody>";
            for (let item of g.tops[c]) {
                html += "<tr><td>" + escapeHTML(item.value) + "</td><td>" +
                    item.count + "</td></tr>";
            }
            html += "</tbody></table>";
        });

        let div = document.createElement("div");
        div.innerHTML = html;
        box.appendChild(div);

        // Charts are created AFTER their canvas is in the page.
        if (nums.length) {
            new Chart(document.getElementById("ins-num-" + fi), {
                type: "bar",
                data: {
                    labels: nums,
                    datasets: [
                        { label: "Min", data: nums.map(c => g.numeric[c].min),
                          backgroundColor: "#0ea5e9", borderRadius: 6 },
                        { label: "Average", data: nums.map(c => g.numeric[c].avg),
                          backgroundColor: "#4f46e5", borderRadius: 6 },
                        { label: "Max", data: nums.map(c => g.numeric[c].max),
                          backgroundColor: "#f59e0b", borderRadius: 6 }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { position: "bottom" } },
                    scales: { y: { beginAtZero: true } }
                }
            });
        }
        tops.forEach((c, ti) => {
            new Chart(document.getElementById("ins-top-" + fi + "-" + ti), {
                type: "bar",
                data: {
                    labels: g.tops[c].map(x => x.value),
                    datasets: [{
                        data: g.tops[c].map(x => x.count),
                        backgroundColor: colors,
                        borderRadius: 8
                    }]
                },
                options: {
                    indexAxis: "y",
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: { x: { beginAtZero: true } }
                }
            });
        });
    });
}

async function loadDashboard() {
    let res = await fetch("/api/dashboard");
    let d = await res.json();

    document.getElementById("kpi-revenue").innerText = money(d.kpis.revenue);
    document.getElementById("kpi-records").innerText = money(d.kpis.records);
    document.getElementById("kpi-files").innerText = d.kpis.files;
    document.getElementById("kpi-trust").innerText = d.kpis.trust + "%";

    document.getElementById("trust-num").textContent = d.kpis.trust + "%";
    document.getElementById("trust-arc").style.strokeDashoffset =
        326.7 - (326.7 * d.kpis.trust / 100);

    document.getElementById("badge-files").innerText =
        d.kpis.files + (d.kpis.files === 1 ? " file" : " files");
    document.getElementById("badge-source").innerText =
        d.files.length ? "Live: " + d.files[d.files.length - 1].name : "No data yet";

    let raw = 0, bronze = 0, silver = 0;
    for (let f of d.files) {
        raw += f.total;
        bronze += f.total;
        silver += f.clean;
    }
    document.getElementById("step-raw").innerText = money(raw);
    document.getElementById("step-bronze").innerText = money(bronze);
    document.getElementById("step-silver").innerText = money(silver);
    document.getElementById("step-gold").innerText = money(silver);

    fillQuality(d.files);
    fillInsights(d.generic_files);
    drawCharts(d);
}

async function refreshAuth() {
    let authArea = document.getElementById("auth-area");
    let userChip = document.getElementById("user-chip");

    try {
        let res = await fetch("/api/me");
        let data = await res.json();

        if (res.ok && data.user) {
            authArea.style.display = "none";
            userChip.style.display = "flex";
            document.getElementById("user-name").innerText = data.user;
            document.getElementById("user-avatar").innerText =
                data.user.charAt(0).toUpperCase();
        } else {
            authArea.style.display = "inline";
            userChip.style.display = "none";
        }
    } catch (err) {
        authArea.style.display = "inline";
        userChip.style.display = "none";
    }
}

document.getElementById("login_btn").addEventListener("click", () => {
    closeModal(signupModal);
    openModal(loginModal);
});

document.getElementById("signup_btn").addEventListener("click", () => {
    closeModal(loginModal);
    openModal(signupModal);
});

document.getElementById("to-signup").addEventListener("click", () => {
    closeModal(loginModal);
    openModal(signupModal);
});

document.getElementById("to-login").addEventListener("click", () => {
    closeModal(signupModal);
    openModal(loginModal);
});

for (let m of [loginModal, signupModal]) {
    m.addEventListener("click", (e) => {
        if (e.target === m) closeModal(m);
    });
}

document.getElementById("login-go").addEventListener("click", async () => {
    let id = document.getElementById("login-id").value;
    let pass = document.getElementById("login-pass").value;
    let err = document.getElementById("login-error");

    let res = await fetch("/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: id, password: pass })
    });

    let data = await res.json();

    if (data.ok) {
        err.innerText = "";
        closeModal(loginModal);
        refreshAuth();
    } else {
        err.innerText = data.message;
    }
});

document.getElementById("signup-go").addEventListener("click", async () => {
    let id = document.getElementById("signup-id").value;
    let pass = document.getElementById("signup-pass").value;
    let err = document.getElementById("signup-error");

    let res = await fetch("/api/signup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: id, password: pass })
    });

    let data = await res.json();

    if (data.ok) {
        err.innerText = "";
        closeModal(signupModal);
        openModal(loginModal);
    } else {
        err.innerText = data.message;
    }
});

document.getElementById("logout_btn").addEventListener("click", async () => {
    await fetch("/api/logout", { method: "POST" });
    window.location.reload();
});

document.querySelectorAll(".pill").forEach((p) => {
    p.addEventListener("click", () => {
        document.querySelectorAll(".pill").forEach((x) => x.classList.remove("active"));
        p.classList.add("active");
    });
});

document.getElementById("clear-files-btn").addEventListener("click", async () => {
    if (!confirm("Delete ALL uploaded CSV files and their generated pipeline outputs? This cannot be undone.")) return;
    const button = document.getElementById("clear-files-btn");
    button.disabled = true;
    try {
        const response = await fetch("/api/files/clear", { method: "POST" });
        const result = await response.json();
        if (!response.ok || !result.ok) throw new Error(result.message || "Could not clear uploads.");
        window.location.reload();
    } catch (error) {
        alert(error.message || "Could not clear uploads.");
        button.disabled = false;
    }
});

loadDashboard();
refreshAuth();

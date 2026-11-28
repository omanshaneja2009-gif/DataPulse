let fileInput = document.getElementById("csvFileInput");
let dropBox = document.getElementById("dropBox");
let picked = document.getElementById("picked");
let report = document.getElementById("report");

document.getElementById("chooseBtn").addEventListener("click", () => {
    fileInput.click();
});

fileInput.addEventListener("change", showPicked);

function showPicked() {
    if (fileInput.files.length === 0) {
        picked.innerText = "";
        return;
    }

    let names = [];
    for (let f of fileInput.files) names.push(f.name);
    picked.innerText = names.join(", ");
}

dropBox.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropBox.classList.add("drag");
});

dropBox.addEventListener("dragleave", () => {
    dropBox.classList.remove("drag");
});

dropBox.addEventListener("drop", (e) => {
    e.preventDefault();
    dropBox.classList.remove("drag");
    fileInput.files = e.dataTransfer.files;
    showPicked();
});

document.getElementById("uploadBtn").addEventListener("click", async () => {
    if (fileInput.files.length === 0) {
        report.innerHTML = '<p class="rep-error">Please select at least one CSV file.</p>';
        return;
    }

    let formData = new FormData();
    for (let f of fileInput.files) formData.append("files", f);

    report.innerHTML = '<p class="rep-wait">Processing files through Bronze → Silver → Gold...</p>';

    try {
        let res = await fetch("/api/upload", { method: "POST", body: formData });
        let data = await res.json();

        if (!data.ok) {
            report.innerHTML = '<p class="rep-error">' + data.message + "</p>";
            return;
        }

        let html = '<div class="rep-card"><h2>✅ ' + data.message + "</h2>";
        html += '<table class="qtable"><thead><tr><th>File</th><th>Mode</th><th>Total</th>' +
                "<th>Clean</th><th>Rejected</th><th>Trust</th></tr></thead><tbody>";

        for (let f of data.files) {
            let modeNote = f.mode === "generic" ?
                "<br><small>Missing retail columns: " + (f.missing_columns || []).join(", ") + "</small>" : "";
            html += "<tr><td>" + f.filename + "</td><td>" + f.mode + modeNote + "</td><td>" + f.total + "</td><td>" +
                    f.clean + "</td><td>" + f.rejected + "</td><td><b>" +
                    f.trust + "%</b></td></tr>";
        }

        html += '</tbody></table><a href="/" class="btn-upload big" ' +
                'style="display:inline-block;text-decoration:none;margin-top:14px">' +
                "See Dashboard →</a></div>";

        report.innerHTML = html;
        fileInput.value = "";
        picked.innerText = "";
    } catch (err) {
        report.innerHTML = '<p class="rep-error">Error connecting to server.</p>';
    }
});

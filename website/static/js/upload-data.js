const dropZone = document.getElementById("drop_zone");
const dropText = dropZone.querySelector(".drop-text");
const fileInput = document.getElementById("upload_excel"); // drag-and-drop input
const normalInput = document.getElementById("upload_excel_normal");
const normalDisplay = document.getElementById("normal-file-display");
const normalBtn = document.getElementById("normal-file-btn");
const previewContainer = document.getElementById("preview-container");
const previewTable = document.getElementById("csv-preview");
const progressWrapper = document.getElementById("upload-progress");
const progressBar = document.getElementById("progress-bar");
const changeFileBtn = document.getElementById("change-file-btn");
const confirmBtn = document.getElementById("confirm-upload-btn");
const uploadMessage = document.getElementById("upload-message"); // inline messages

let selectedFile = null;

// Show inline message instead of alert()
function showMessage(type, text) {
    const alertType = type === "error" ? "danger" : type;
    uploadMessage.innerHTML = `
        <div class="alert alert-${alertType} alert-dismissible fade show" role="alert">
            ${text}
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
        </div>
    `;
}

// Handle file upload
function handleFile(file) {
    if (file.type !== "text/csv" && !file.name.endsWith(".csv")) {
        showMessage("danger", "<i class='fas fa-exclamation-circle'></i> Please upload a CSV file.");
        return;
    }

    selectedFile = file; // store reference
    uploadMessage.innerHTML = ""; // clear any old messages

    // Update file display
    normalDisplay.value = file.name;
    dropText.textContent = `Selected file: ${file.name}`;

    // Show progress bar
    progressWrapper.style.display = "block";
    progressBar.style.width = "0%";

    let progress = 0;
    const interval = setInterval(() => {
        if (progress < 100) {
            progress += 10;
            progressBar.style.width = progress + "%";
        } else {
            clearInterval(interval);

            // Read CSV file
            const reader = new FileReader();
            reader.onload = function(e) {
                previewCSV(e.target.result);

                // Hide progress bar after upload
                progressWrapper.style.display = "none";

                // Enable confirm button
                confirmBtn.disabled = false;
            };
            reader.readAsText(file);
        }
    }, 30); // 30ms interval
}

// Display CSV preview
function previewCSV(csvText) {
    const rows = csvText.trim().split("\n").map(r => r.split(","));
    previewTable.innerHTML = "";
    rows.slice(0, 5).forEach((row, rowIndex) => {
        const tr = document.createElement("tr");
        row.forEach(cell => {
            const td = document.createElement(rowIndex === 0 ? "th" : "td");
            td.textContent = cell.trim();
            tr.appendChild(td);
        });
        previewTable.appendChild(tr);
    });

    dropZone.style.display = "none";
    previewContainer.style.display = "block";
}

// Drag & Drop Events
dropZone.addEventListener("click", () => fileInput.click());
dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
});
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
});

// File input (drag-and-drop)
fileInput.addEventListener("change", () => {
    if (fileInput.files.length) handleFile(fileInput.files[0]);
});

// Normal file input
normalBtn.addEventListener("click", () => normalInput.click());
normalInput.addEventListener("change", () => {
    if (normalInput.files.length) handleFile(normalInput.files[0]);
});

// Change File button
changeFileBtn.addEventListener("click", () => {
    previewContainer.style.display = "none";
    dropZone.style.display = "block";
    progressWrapper.style.display = "none";
    progressBar.style.width = "0%";
    dropText.textContent = "Drag & drop your CSV file here";
    normalDisplay.value = "";
    fileInput.value = "";
    normalInput.value = "";
    confirmBtn.disabled = true;
    selectedFile = null;
    uploadMessage.innerHTML = "";
});

// Confirm button — submits form
confirmBtn.addEventListener("click", () => {
    if (!selectedFile) {
        showMessage("danger", "<i class='fas fa-ban'></i> No file selected!");
        return;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);

    // Show progress bar and reset
    progressWrapper.style.display = "block";
    progressBar.style.width = "0%";
    let progress = 0;
    const interval = setInterval(() => {
        if (progress < 90) {  // fill up to 90% while waiting
            progress += 5;
            progressBar.style.width = progress + "%";
        } else {
            clearInterval(interval);
        }
    }, 200); // adjust speed as you like

    fetch("/upload", {
        method: "POST",
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        // Complete progress bar
        progressBar.style.width = "100%";
        setTimeout(() => progressWrapper.style.display = "none", 300);

        if (data.success) {
            showMessage("success", "<i class='fas fa-check-circle'></i> Upload & validation successful!");
        } else {
            showMessage("danger", `<i class='fas fa-times-circle'></i> ${data.error || "Upload failed!"}`);
        }
    })
    .catch(err => {
        console.error(err);
        progressBar.style.width = "100%";
        setTimeout(() => progressWrapper.style.display = "none", 300);
        showMessage("danger", "<i class='fas fa-times-circle'></i> Upload failed due to a server error.");
    });
});

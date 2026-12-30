
const statusMessage = document.getElementById("statusMessage");
const resultCard = document.getElementById("resultCard");

export function showStatus(message, type = "info") {
    statusMessage.className = `status-message visible ${type}`;
    statusMessage.replaceChildren();

    const icon = document.createElement("i");
    icon.setAttribute(
        "data-lucide",
        type === "error" ? "alert-circle" : "info"
    );

    const text = document.createElement("span");
    text.textContent = message;

    statusMessage.append(icon, text);
    window.lucide.createIcons();
}

export function hideStatus() {
    statusMessage.className = "status-message";
    statusMessage.textContent = "";
}

export function displayResult(data) {
    const confidence = Number(data.confiance);

    if (
        typeof data.diagnostic !== "string" ||
        typeof data.description !== "string" ||
        typeof data.est_malade !== "boolean" ||
        !Number.isFinite(confidence) ||
        confidence < 0 ||
        confidence > 100
    ) {
        throw new Error("Le format de la réponse du serveur est invalide.");
    }

    const diagnosticName = document.getElementById("diagnosticName");
    const confidenceValue = document.getElementById("confidenceValue");
    const confidenceBar = document.getElementById("confidenceBar");
    const confidenceTrack = document.getElementById("confidenceTrack");
    const descriptionText = document.getElementById("descriptionText");
    const resultStatusIcon = document.getElementById("resultStatusIcon");

    const diagnosticNames = {
        pyriculariose: "Pyriculariose detected",
        saine: "Healthy leaf"
    };

    diagnosticName.textContent =
        diagnosticNames[data.diagnostic] || data.diagnostic;

    confidenceValue.textContent = `${confidence.toFixed(2)}%`;
    confidenceBar.style.width = `${confidence}%`;
    confidenceTrack.setAttribute("aria-valuenow", confidence.toFixed(2));

    descriptionText.textContent = data.description;

    resultStatusIcon.className = data.est_malade
        ? "result-status-icon diseased"
        : "result-status-icon healthy";

    resultStatusIcon.replaceChildren();

    const icon = document.createElement("i");
    icon.setAttribute(
        "data-lucide",
        data.est_malade ? "alert-triangle" : "check-circle"
    );

    resultStatusIcon.append(icon);
    resultCard.classList.add("visible");

    window.lucide.createIcons();

    resultCard.scrollIntoView({
        behavior: "smooth",
        block: "nearest"
    });
}

export function hideResult() {
    resultCard.classList.remove("visible");
}

export function setLoading(isLoading) {
    const analyzeBtn = document.getElementById("analyzeBtn");

    analyzeBtn.disabled = isLoading;

    if (isLoading) {
        analyzeBtn.innerHTML = '<span class="spinner"></span> Analyzing image...';
    } else {
        analyzeBtn.innerHTML =
            '<i data-lucide="scan-search"></i> Analyze image';
        window.lucide.createIcons();
    }
}

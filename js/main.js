
import { sendImageToApi } from "./api.js";

import {
    showStatus,
    hideStatus,
    displayResult,
    hideResult,
    setLoading
} from "./results.js";

import { initUpload } from "./upload.js";

let selectedFile = null;
let isAnalyzing = false;

const analyzeBtn = document.getElementById("analyzeBtn");

initUpload((file) => {
    selectedFile = file;
});

async function analyzeImage() {
    if (!selectedFile || isAnalyzing) return;

    isAnalyzing = true;
    setLoading(true);
    hideResult();
    hideStatus();

    const controller = new AbortController();

    const timeout = setTimeout(() => {
        controller.abort();
    }, 120000);

    try {
        showStatus(
            "Votre image est en cours d'analyse. Veuillez patienter.",
            "info"
        );

        const data = await sendImageToApi(
            selectedFile,
            controller.signal
        );

        hideStatus();
        displayResult(data);

    } catch (error) {
        console.error("Erreur lors de l'analyse :", error);

        if (error.name === "AbortError") {
            showStatus(
                "Le délai d'analyse est dépassé. Veuillez réessayer.",
                "error"
            );
        } else if (error instanceof TypeError) {
            showStatus(
                "Impossible de contacter le serveur. Vérifiez votre connexion ou réessayez plus tard.",
                "error"
            );
        } else {
            showStatus(
                error.message || "Une erreur inattendue est survenue.",
                "error"
            );
        }

    } finally {
        clearTimeout(timeout);
        isAnalyzing = false;
        setLoading(false);
        analyzeBtn.disabled = !selectedFile;
    }
}

analyzeBtn.addEventListener("click", analyzeImage);

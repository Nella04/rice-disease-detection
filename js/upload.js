
import { showStatus, hideStatus, hideResult } from "./results.js";

const imageInput = document.getElementById("imageInput");
const dropZone = document.getElementById("dropZone");
const previewContainer = document.getElementById("previewContainer");
const previewImage = document.getElementById("previewImage");
const fileName = document.getElementById("fileName");
const analyzeBtn = document.getElementById("analyzeBtn");
const removeBtn = document.getElementById("removeBtn");
const resetBtn = document.getElementById("resetBtn");

const MAX_FILE_SIZE = 10 * 1024 * 1024;

const ALLOWED_TYPES = [
    "image/jpeg",
    "image/png",
    "image/webp"
];

let selectedFile = null;
let previewUrl = null;

function clearSelection() {
    selectedFile = null;

    if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
        previewUrl = null;
    }

    previewImage.removeAttribute("src");
    fileName.textContent = "";
    imageInput.value = "";

    previewContainer.classList.remove("visible");
    analyzeBtn.disabled = true;

    hideStatus();
    hideResult();
}

function selectFile(file, onFileSelected) {
    if (!file) return;

    hideStatus();
    hideResult();

    if (!ALLOWED_TYPES.includes(file.type)) {
        clearSelection();

        showStatus(
            "Format non accepté. Veuillez choisir une image JPG, PNG ou WEBP.",
            "error"
        );
        return;
    }

    if (file.size > MAX_FILE_SIZE) {
        clearSelection();

        showStatus(
            "L'image est trop volumineuse. La taille maximale est de 10 MB.",
            "error"
        );
        return;
    }

    if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
    }

    selectedFile = file;
    previewUrl = URL.createObjectURL(file);

    previewImage.src = previewUrl;
    fileName.textContent = file.name;

    previewContainer.classList.add("visible");
    analyzeBtn.disabled = false;

    window.lucide.createIcons();

    onFileSelected(selectedFile);
}

export function initUpload(onFileSelected) {
    dropZone.addEventListener("click", () => {
        imageInput.click();
    });

    dropZone.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            imageInput.click();
        }
    });

    imageInput.addEventListener("change", (event) => {
        const file = event.target.files[0];
        selectFile(file, onFileSelected);
    });

    dropZone.addEventListener("dragover", (event) => {
        event.preventDefault();
        dropZone.classList.add("dragover");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("dragover");
    });

    dropZone.addEventListener("drop", (event) => {
        event.preventDefault();
        dropZone.classList.remove("dragover");

        const file = event.dataTransfer.files[0];
        selectFile(file, onFileSelected);
    });

    document.addEventListener("dragover", (event) => {
        event.preventDefault();
    });

    document.addEventListener("drop", (event) => {
        if (!dropZone.contains(event.target)) {
            event.preventDefault();
        }
    });

    removeBtn.addEventListener("click", () => {
        clearSelection();
        onFileSelected(null);
    });

    resetBtn.addEventListener("click", () => {
        clearSelection();
        onFileSelected(null);
        imageInput.click();
    });

    window.addEventListener("beforeunload", () => {
        if (previewUrl) {
            URL.revokeObjectURL(previewUrl);
        }
    });

    return {
        getSelectedFile: () => selectedFile,
        clearSelection: () => {
            clearSelection();
            onFileSelected(null);
        }
    };
}

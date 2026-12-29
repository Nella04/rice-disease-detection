
const API_URL = "https://rice-disease-detection-y5v7.onrender.com/predict";

export async function sendImageToApi(file, signal) {
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch(API_URL, {
        method: "POST",
        body: formData,
        signal
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Une erreur est survenue pendant l'analyse.");
    }

    return data;
}

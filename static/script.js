/**
 * script.js — Frontend logic for the Customer Churn Predictor.
 *
 * 1. Listens for form submission
 * 2. Collects all field values into a JSON payload
 * 3. Sends a POST request to the Flask /predict endpoint
 * 4. Displays the prediction + probability with colour indicators
 */

// ---- DOM references ----
const form        = document.getElementById("churn-form");
const submitBtn   = document.getElementById("submit-btn");
const resultCard  = document.getElementById("result-card");
const resultDiv   = document.getElementById("result-content");
const loadingDiv  = document.getElementById("loading");
const badge       = document.getElementById("prediction-badge");
const probValue   = document.getElementById("probability-value");
const probBarFill = document.getElementById("probability-bar-fill");
const detailsDiv  = document.getElementById("result-details");
const errorToast  = document.getElementById("error-toast");
const errorMsg    = document.getElementById("error-message");

// ---- Helper: parse numeric fields properly ----
function parseNumeric(val) {
    const num = parseFloat(val);
    return isNaN(num) ? 0 : num;
}

// ---- Helper: show error toast ----
function showError(message) {
    errorMsg.textContent = message;
    errorToast.style.display = "flex";
    // Auto-hide after 5 seconds
    setTimeout(hideError, 5000);
}

function hideError() {
    errorToast.style.display = "none";
}

// ---- Show the result card with a loading spinner ----
function showLoading() {
    resultCard.style.display = "block";
    loadingDiv.style.display = "block";
    resultDiv.style.display = "none";

    // Smooth scroll the result card into view
    resultCard.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ---- Populate and display results ----
function showResults(prediction, probability) {
    const pct       = (probability * 100).toFixed(1);
    const isChurn   = prediction === "Churn";

    // 1. Badge
    badge.textContent = isChurn ? "Churn Detected" : "No Churn";
    badge.className   = "prediction-badge " + (isChurn ? "churn" : "safe");

    // 2. Probability value
    probValue.textContent = pct + "%";

    // 3. Bar fill width & colour (gradient from green -> red)
    probBarFill.style.width = pct + "%";
    if (isChurn) {
        probBarFill.style.background = "var(--churn)";
    } else {
        probBarFill.style.background = "var(--safe)";
    }

    // 4. Supporting text
    const riskLevel = isChurn
        ? "This customer is at risk of leaving."
        : "This customer is likely to stay.";
    detailsDiv.textContent = riskLevel;

    // 5. Swap loading → results
    loadingDiv.style.display  = "none";
    resultDiv.style.display   = "block";
}

// ---- Form submission handler ----
form.addEventListener("submit", async function (e) {
    e.preventDefault();  // prevent page reload

    // Disable the submit button while fetching
    submitBtn.disabled  = true;
    submitBtn.textContent = "Predicting...";

    // Build the payload from all form fields
    const formData = new FormData(form);
    const payload  = {};

    for (const [key, value] of formData.entries()) {
        // Numeric fields must be sent as numbers, not strings
        if (["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges"].includes(key)) {
            payload[key] = parseNumeric(value);
        } else {
            payload[key] = value;
        }
    }

    // Show card + spinner
    showLoading();

    try {
        // POST to Flask /predict endpoint
        const response = await fetch("/predict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });

        const data = await response.json();

        if (!response.ok) {
            showError(data.error || "Something went wrong. Please try again.");
            // Show empty result card briefly so user sees something
            loadingDiv.style.display  = "none";
            resultDiv.style.display   = "none";
            return;
        }

        // Show the results
        showResults(data.prediction, data.probability);
    } catch (err) {
        console.error("Fetch error:", err);
        showError("Could not connect to the server. Make sure Flask is running.");
        loadingDiv.style.display  = "none";
        resultDiv.style.display   = "none";
    } finally {
        // Re-enable button
        submitBtn.disabled    = false;
        submitBtn.textContent = "Predict Churn";
    }
});

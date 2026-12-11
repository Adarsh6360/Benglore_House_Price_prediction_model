const form = document.getElementById("predict-form");
const locationSelect = document.getElementById("location");
const submitBtn = document.getElementById("submit-btn");
const btnText = document.getElementById("btn-text");
const resultBox = document.getElementById("result");
const resultValue = document.getElementById("result-value");
const resultSub = document.getElementById("result-sub");
const errorBox = document.getElementById("error");

function formatINR(rupees) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(rupees);
}

async function loadLocations() {
  try {
    const res = await fetch("/api/locations");
    const data = await res.json();
    data.locations.forEach((loc) => {
      const opt = document.createElement("option");
      opt.value = loc;
      opt.textContent = loc;
      locationSelect.appendChild(opt);
    });
  } catch (err) {
    showError("Could not load the list of locations from the server.");
  }
}

async function loadRangesAsPlaceholders() {
  try {
    const res = await fetch("/api/ranges");
    const r = await res.json();
    document.getElementById("total_sqft").placeholder =
      `e.g. ${Math.round(r.total_sqft.default)} (typical ${Math.round(r.total_sqft.min)}-${Math.round(r.total_sqft.max)})`;
    document.getElementById("bhk").placeholder = `e.g. ${r.BHK.default}`;
    document.getElementById("bath").placeholder = `e.g. ${r.bath.default}`;
    document.getElementById("balcony").placeholder = `e.g. ${r.balcony.default}`;
  } catch (err) {
    // Non-critical: placeholders are a nice-to-have.
  }
}

function showError(message) {
  errorBox.textContent = message;
  errorBox.classList.remove("hidden");
  resultBox.classList.add("hidden");
}

function clearError() {
  errorBox.classList.add("hidden");
  errorBox.textContent = "";
}

function showResult(data) {
  resultValue.textContent = `₹${data.price_lakhs} Lakhs`;
  resultSub.textContent = `≈ ${formatINR(data.price_rupees)}` +
    (data.location_recognized ? "" : " — location wasn't in the training set, estimate uses a generic fallback");
  resultBox.classList.remove("hidden");
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearError();

  const payload = {
    location: locationSelect.value,
    total_sqft: document.getElementById("total_sqft").value,
    bhk: document.getElementById("bhk").value,
    bath: document.getElementById("bath").value,
    balcony: document.getElementById("balcony").value,
  };

  if (!payload.location) {
    showError("Please select a location.");
    return;
  }

  submitBtn.disabled = true;
  btnText.textContent = "Predicting…";

  try {
    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (!res.ok) {
      showError(data.error || "Something went wrong while predicting.");
    } else {
      showResult(data);
    }
  } catch (err) {
    showError("Could not reach the prediction server. Is it running?");
  } finally {
    submitBtn.disabled = false;
    btnText.textContent = "Predict Price";
  }
});

loadLocations();
loadRangesAsPlaceholders();

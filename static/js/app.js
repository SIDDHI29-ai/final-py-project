const STORAGE_KEY = "carbon-footprint-studio-history";

const form = document.getElementById("calculator-form");
const errorNode = document.getElementById("form-error");
const clearHistoryBtn = document.getElementById("clear-history-btn");

const outputs = {
  hero: document.getElementById("hero-score"),
  score: document.getElementById("score-output"),
  scoreRing: document.getElementById("score-ring"),
  travel: document.getElementById("travel-output"),
  electricity: document.getElementById("electricity-output"),
  total: document.getElementById("total-output"),
  monthly: document.getElementById("monthly-output"),
  yearly: document.getElementById("yearly-output"),
  travelShare: document.getElementById("travel-share-output"),
  electricityShare: document.getElementById("electricity-share-output"),
  travelShareBar: document.getElementById("travel-share-bar"),
  electricityShareBar: document.getElementById("electricity-share-bar"),
  status: document.getElementById("status-pill"),
  label: document.getElementById("classification-label"),
  tone: document.getElementById("classification-tone"),
  suggestions: document.getElementById("suggestions-list"),
  scenarios: document.getElementById("scenario-list"),
  scenarioSummary: document.getElementById("scenario-summary"),
  equivalencies: document.getElementById("equivalency-list"),
  history: document.getElementById("history-list"),
};

function formatKg(value) {
  return Number(value).toFixed(2);
}

function createSuggestionCard(item) {
  return `
    <article class="suggestion">
      <div class="suggestion-head">
        <strong>${item.title}</strong>
        <span class="impact-badge">Save ${item.impact.toFixed(2)} kg/day</span>
      </div>
      <p>${item.description}</p>
    </article>
  `;
}

function createScenarioCard(item, maxValue) {
  const width = maxValue === 0 ? 0 : (item.daily_total / maxValue) * 100;
  return `
    <article class="scenario-card">
      <div class="scenario-head">
        <strong>${item.label}</strong>
        <span class="history-badge">${formatKg(item.daily_total)} kg/day</span>
      </div>
      <div class="scenario-bar" style="--bar-color: ${item.accent}">
        <span style="width: ${width}%"></span>
      </div>
      <p class="scenario-caption">Same electricity use, different travel mode.</p>
    </article>
  `;
}

function createEquivalencyCard(item) {
  return `
    <article class="equivalency-card">
      <span>${item.label}</span>
      <strong>${item.value}</strong>
      <small>${item.unit}</small>
    </article>
  `;
}

function getHistory() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
  } catch {
    return [];
  }
}

function saveHistoryItem(result) {
  const history = getHistory();
  history.unshift({
    date: new Date().toLocaleString(),
    transport: result.transport.label,
    total: result.breakdown.total_daily,
    score: result.score,
    distance: result.inputs.distance,
    electricity: result.inputs.electricity_usage,
  });
  localStorage.setItem(STORAGE_KEY, JSON.stringify(history.slice(0, 5)));
}

function renderHistory() {
  const history = getHistory();
  if (!history.length) {
    outputs.history.innerHTML = `
      <div class="empty-state">
        Your latest reports will appear here so you can show progress over time.
      </div>
    `;
    return;
  }

  outputs.history.innerHTML = history
    .map(
      (item) => `
        <article class="history-item">
          <div class="history-head">
            <strong>${item.transport} | Score ${item.score}</strong>
            <span class="history-badge">${formatKg(item.total)} kg/day</span>
          </div>
          <p>${item.distance} km travel, ${item.electricity} kWh electricity</p>
          <small>${item.date}</small>
        </article>
      `,
    )
    .join("");
}

function renderSuggestions(items) {
  if (!items.length) {
    outputs.suggestions.innerHTML = `
      <article class="suggestion">
        <strong>Already efficient</strong>
        <p>Your current inputs are already quite climate-friendly. Try keeping electricity low and active travel high.</p>
      </article>
    `;
    return;
  }

  outputs.suggestions.innerHTML = items.map(createSuggestionCard).join("");
}

function renderScenarios(items, reductionGap) {
  const maxValue = Math.max(...items.map((item) => item.daily_total), 0);
  outputs.scenarios.innerHTML = items.map((item) => createScenarioCard(item, maxValue)).join("");
  outputs.scenarioSummary.textContent =
    reductionGap > 0
      ? `Choosing the cleanest mode for this same trip could avoid about ${formatKg(reductionGap)} kgCO2e per day in this India-based model.`
      : "Your selected mode is already the lowest-emission option in this calculator.";
}

function renderEquivalencies(items) {
  outputs.equivalencies.innerHTML = items.map(createEquivalencyCard).join("");
}

function updateScoreRing(score) {
  outputs.hero.textContent = score;
  outputs.score.textContent = score;
  outputs.scoreRing.style.setProperty("--score", score);
}

function renderResult(result) {
  updateScoreRing(result.score);
  outputs.travel.textContent = formatKg(result.breakdown.travel);
  outputs.electricity.textContent = formatKg(result.breakdown.electricity);
  outputs.total.textContent = formatKg(result.breakdown.total_daily);
  outputs.monthly.textContent = `${formatKg(result.breakdown.total_monthly)} kgCO2e`;
  outputs.yearly.textContent = `${formatKg(result.breakdown.total_yearly)} kgCO2e`;
  outputs.travelShare.textContent = `${result.breakdown.travel_share.toFixed(1)}%`;
  outputs.electricityShare.textContent = `${result.breakdown.electricity_share.toFixed(1)}%`;
  outputs.travelShareBar.style.width = `${result.breakdown.travel_share}%`;
  outputs.electricityShareBar.style.width = `${result.breakdown.electricity_share}%`;
  outputs.status.textContent = result.classification.label;
  outputs.label.textContent = result.classification.label;
  outputs.tone.textContent = result.classification.tone;
  renderSuggestions(result.suggestions);
  renderScenarios(result.scenarios, result.reduction_gap);
  renderEquivalencies(result.equivalencies);
  saveHistoryItem(result);
  renderHistory();
}

async function submitForm(event) {
  event.preventDefault();
  errorNode.textContent = "";

  const formData = new FormData(form);
  const payload = Object.fromEntries(formData.entries());

  try {
    const response = await fetch("/api/calculate", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.error || "Unable to calculate emissions.");
    }

    renderResult(result);
  } catch (error) {
    errorNode.textContent = error.message;
  }
}

clearHistoryBtn.addEventListener("click", () => {
  localStorage.removeItem(STORAGE_KEY);
  renderHistory();
});

form.addEventListener("submit", submitForm);
renderHistory();
form.requestSubmit();

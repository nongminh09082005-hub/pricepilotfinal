from flask import Flask, request, render_template_string, redirect, url_for, session
import pandas as pd
import plotly.express as px
import plotly.io as pio
import numpy as np

app = Flask(__name__)
app.secret_key = "pricepilot-secret-key"

MATERIAL_PRICE = {
    "Thép": 29825172,
    "Inox": 84000000,
    "Nhôm": 93255906,
    "Đồng": 358625259
}

BUTTON_CSS = """
button, .btn {
    background: linear-gradient(135deg, #008735, #00b84a);
    color: white;
    border: none;
    padding: 15px 42px;
    font-size: 18px;
    font-weight: 700;
    border-radius: 14px;
    cursor: pointer;
    text-decoration: none;
    box-shadow: 0 8px 20px rgba(0, 204, 102, 0.28);
    transition: all 0.25s ease;
    display: inline-block;
}

button:hover, .btn:hover {
    background: linear-gradient(135deg, #00cc66, #00e676);
    transform: translateY(-3px);
    box-shadow: 0 12px 28px rgba(0, 204, 102, 0.45);
}

button:active, .btn:active {
    transform: translateY(0);
}

.detail {
    box-shadow: none !important;
}

.detail:hover {
    box-shadow: 0 8px 22px rgba(255,255,255,0.18) !important;
}
"""

INTRO_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>PricePilot</title>
<style>
body {
    margin: 0;
    font-family: Poppins, Arial, sans-serif;
    background: linear-gradient(rgba(15,23,42,.78), rgba(15,23,42,.88)),
                url('https://images.unsplash.com/photo-1486406146926-c627a92ad1ab');
    background-size: cover;
    background-position: center;
    color: white;
    min-height: 100vh;
}

.header {
    padding: 28px 60px;
    font-size: 28px;
    font-weight: 800;
}

.hero {
    min-height: calc(100vh - 100px);
    display: flex;
    justify-content: center;
    align-items: center;
    text-align: center;
    flex-direction: column;
    padding: 40px;
}

.hero h1 {
    font-size: 76px;
    margin-bottom: 18px;
}

.hero p {
    font-size: 21px;
    max-width: 900px;
    line-height: 1.7;
    color: #e5e7eb;
}

.buttons {
    margin-top: 38px;
    display: flex;
    gap: 25px;
}

""" + BUTTON_CSS + """

.detail {
    background: transparent;
    border: 2px solid rgba(255,255,255,.8);
}

.detail:hover {
    background: white;
    color: #008735;
}

.modal {
    display: none;
    position: fixed;
    inset: 0;
    background: rgba(0,0,0,.75);
    justify-content: center;
    align-items: center;
    z-index: 9999;
}

.modal-content {
    background: #111827;
    color: white;
    width: 72%;
    max-height: 80vh;
    overflow-y: auto;
    padding: 38px;
    border-radius: 18px;
    line-height: 1.75;
    border: 1px solid rgba(255,255,255,.12);
    box-shadow: 0 25px 70px rgba(0,0,0,.45);
}

.modal-content h2 {
    margin-top: 0;
    font-size: 32px;
}

.modal-content h3 {
    color: #00cc66;
    margin-top: 26px;
}

.close {
    float: right;
    font-size: 30px;
    cursor: pointer;
    font-weight: bold;
}

@media (max-width: 768px) {
    .hero h1 { font-size: 48px; }
    .buttons { flex-direction: column; }
    .modal-content { width: 86%; }
}
</style>
</head>

<body>
<div class="header">PricePilot</div>

<section class="hero">
    <h1>PricePilot</h1>
    <p>
        PricePilot supports SME mechanical manufacturing businesses in pricing decisions.
        The tool uses historical price-demand data to calculate fixed elasticity, then applies
        Monte Carlo simulation to estimate demand, cost, profit, and risk under different price increases.
    </p>

    <div class="buttons">
        <a class="btn" href="/input">Start</a>
        <button class="detail" onclick="openModal()">Detail</button>
    </div>
</section>

<div class="modal" id="detailModal">
    <div class="modal-content">
        <span class="close" onclick="closeModal()">&times;</span>

        <h2>How PricePilot Works</h2>

        <p>
        PricePilot uses an <b>elasticity-based demand model</b>. Price increase is the firm's decision variable,
        elasticity is calculated from historical price-demand data, and market conditions are simulated as uncertain variables.
        </p>

        <h3>1. Cost Structure</h3>
        <p>
        The system calculates monthly material cost, waste-adjusted material cost,
        labor cost, electricity/rent, maintenance, depreciation, and total monthly cost.
        </p>

        <h3>2. Fixed Elasticity from Historical Data</h3>
        <p>
        Elasticity is calculated as the absolute percentage change in demand divided by the absolute percentage change in price.
        This means the model does not randomly guess elasticity. It is estimated from the firm's own historical data.
        </p>

        <h3>3. Monte Carlo Simulation</h3>
        <p>
        For each candidate price increase, Monte Carlo randomizes market growth, customer budget pressure,
        material shock impact, and material inflation. The system then estimates new demand, new cost per order,
        profit, and risk.
        </p>
    </div>
</div>

<script>
function openModal() {
    document.getElementById("detailModal").style.display = "flex";
}
function closeModal() {
    document.getElementById("detailModal").style.display = "none";
}
</script>

</body>
</html>
"""

INPUT_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>PricePilot Input</title>
<style>
body {
    font-family: Poppins, Arial, sans-serif;
    margin: 0;
    background: linear-gradient(135deg, #0f172a, #111827);
    color: white;
    min-height: 100vh;
}

.container {
    max-width: 1000px;
    margin: auto;
    padding: 45px 30px;
}

.back {
    color: #00cc66;
    text-decoration: none;
    font-weight: 700;
}

.card {
    background: rgba(255,255,255,0.06);
    padding: 35px;
    border-radius: 22px;
    margin: 30px 0;
    box-shadow: 0 20px 45px rgba(0,0,0,0.25);
    border: 1px solid rgba(255,255,255,0.1);
    backdrop-filter: blur(12px);
}

h1 {
    font-size: 42px;
    margin-bottom: 8px;
}

.subtitle {
    color: #cbd5e1;
    margin-bottom: 30px;
}

.form-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 22px;
}

.section-title {
    grid-column: 1 / -1;
    color: #00cc66;
    font-size: 22px;
    font-weight: 800;
    margin-top: 18px;
    padding-bottom: 8px;
    border-bottom: 1px solid rgba(255,255,255,0.15);
}

.form-group {
    display: flex;
    flex-direction: column;
}

label {
    font-weight: 600;
    margin-bottom: 8px;
}

input, select {
    padding: 13px 15px;
    border-radius: 12px;
    border: 1px solid rgba(255,255,255,0.14);
    background: rgba(255,255,255,0.08);
    color: white;
    font-size: 15px;
    outline: none;
}

select {
    appearance: none;
    background:
        linear-gradient(45deg, transparent 50%, #e5e7eb 50%),
        linear-gradient(135deg, #e5e7eb 50%, transparent 50%),
        rgba(255,255,255,0.08);
    background-position:
        calc(100% - 22px) calc(50% - 3px),
        calc(100% - 16px) calc(50% - 3px),
        0 0;
    background-size:
        6px 6px,
        6px 6px,
        100% 100%;
    background-repeat: no-repeat;
}

select option {
    background: #1f2937;
    color: white;
    padding: 14px;
}

input[type="number"]::-webkit-inner-spin-button,
input[type="number"]::-webkit-outer-spin-button {
    -webkit-appearance: none;
    margin: 0;
}

input[type="number"] {
    appearance: textfield;
    -moz-appearance: textfield;
}

input[type="range"] {
    accent-color: #00cc66;
    padding: 0;
    cursor: pointer;
}

.money-input {
    text-align: left;
}

.range-value {
    color: #00cc66;
    font-weight: 800;
    margin-top: 8px;
}

small {
    color: #cbd5e1;
    margin-top: 8px;
    line-height: 1.5;
}

.range-card {
    background: rgba(255,255,255,0.055);
    padding: 18px 18px 16px;
    border-radius: 16px;
    border: 1px solid rgba(255,255,255,0.12);
}

.dual-slider {
    position: relative;
    height: 42px;
    margin-top: 12px;
}

.slider-track-bg {
    position: absolute;
    top: 18px;
    left: 0;
    right: 0;
    height: 5px;
    border-radius: 999px;
    background: rgba(255,255,255,0.25);
}

.slider-track-fill {
    position: absolute;
    top: 18px;
    height: 5px;
    border-radius: 999px;
    background: linear-gradient(90deg, #00cc66, #7dd3fc);
}

.dual-slider input[type="range"] {
    position: absolute;
    top: 8px;
    left: 0;
    width: 100%;
    height: 24px;
    background: none;
    pointer-events: none;
    appearance: none;
    -webkit-appearance: none;
}

.dual-slider input[type="range"]::-webkit-slider-runnable-track {
    height: 5px;
    background: transparent;
}

.dual-slider input[type="range"]::-webkit-slider-thumb {
    pointer-events: auto;
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background: #f8fafc;
    border: 3px solid #7dd3fc;
    box-shadow: 0 0 0 4px rgba(125,211,252,0.18), 0 6px 18px rgba(0,0,0,0.35);
    cursor: pointer;
    appearance: none;
    -webkit-appearance: none;
    margin-top: -8px;
}

.dual-slider input[type="range"]::-moz-range-thumb {
    pointer-events: auto;
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background: #f8fafc;
    border: 3px solid #7dd3fc;
    box-shadow: 0 0 0 4px rgba(125,211,252,0.18), 0 6px 18px rgba(0,0,0,0.35);
    cursor: pointer;
}

.dual-label-row {
    display: flex;
    justify-content: space-between;
    margin-top: 4px;
    color: #e5e7eb;
    font-weight: 800;
}

.dual-label-row span {
    color: #00cc66;
    font-size: 18px;
}

.dual-label-row small {
    display: block;
    color: #cbd5e1;
    font-size: 13px;
    margin-top: 2px;
}

.button-wrap {
    text-align: center;
    margin-top: 35px;
}

""" + BUTTON_CSS + """

@media (max-width: 768px) {
    .form-grid {
        grid-template-columns: 1fr;
    }
}
</style>
</head>

<body>
<div class="container">

<a class="back" href="/">← Back to intro</a>

<div class="card">
    <h1>PricePilot Input</h1>
    <p class="subtitle">
        Enter cost data, current demand, historical price-demand data, and market uncertainty ranges to run Monte Carlo simulation.
    </p>

    <form method="POST" action="/run">
        <div class="form-grid">

            <div class="section-title">1. Monthly Cost Inputs</div>

            <div class="form-group">
                <label>Material type</label>
                <select name="material">
                    <option value="Thép">Steel - 29,825,172 VND/ton</option>
                    <option value="Inox">Stainless steel - 84,000,000 VND/ton</option>
                    <option value="Nhôm">Aluminum - 93,255,906 VND/ton</option>
                    <option value="Đồng">Copper - 358,625,259 VND/ton</option>
                </select>
            </div>

            <div class="form-group">
                <label>Tons per month</label>
                <input type="number" name="tons" value="120">
            </div>

            <div class="form-group">
                <label>Waste rate %</label>
                <input type="range" name="waste_rate" min="0" max="20" value="5" oninput="wasteVal.innerText=this.value">
                <span class="range-value"><span id="wasteVal">5</span>%</span>
            </div>

            <div class="form-group">
                <label>Number of workers</label>
                <input type="number" name="workers" value="25">
            </div>

            <div class="form-group">
                <label>Monthly salary per worker VND</label>
                <input class="money-input" type="text" name="salary" value="9,000,000">
            </div>

            <div class="form-group">
                <label>Electricity and rent per year VND</label>
                <input class="money-input" type="text" name="electricity_year" value="600,000,000">
            </div>

            <div class="form-group">
                <label>Maintenance cost per year VND</label>
                <input class="money-input" type="text" name="maintenance_year" value="300,000,000">
            </div>

            <div class="form-group">
                <label>Machine value VND</label>
                <input class="money-input" type="text" name="machine_value" value="3,000,000,000">
            </div>

            <div class="form-group">
                <label>Machine life years</label>
                <input type="number" name="machine_life" value="8">
            </div>

            <div class="section-title">2. Business Baseline Inputs</div>

            <div class="form-group">
                <label>Base demand / current monthly orders</label>
                <input type="number" name="base_demand" value="45">
                <small>Current average monthly orders used as the baseline demand.</small>
            </div>

            <div class="form-group">
                <label>Target margin %</label>
                <input type="range" name="margin" min="0" max="50" value="20" oninput="marginVal.innerText=this.value">
                <span class="range-value"><span id="marginVal">20</span>%</span>
            </div>

            <div class="section-title">3. Historical Data for Fixed Elasticity</div>

            <div class="form-group">
                <label>Old selling price VND/order</label>
                <input class="money-input" type="text" name="old_price" value="100,000,000">
                <small>Historical selling price before the price change.</small>
            </div>

            <div class="form-group">
                <label>New selling price VND/order</label>
                <input class="money-input" type="text" name="new_price_history" value="110,000,000">
                <small>Historical selling price after the price change.</small>
            </div>

            <div class="form-group">
                <label>Old demand / orders</label>
                <input type="number" name="old_demand" value="50">
                <small>Monthly demand before the historical price change.</small>
            </div>

            <div class="form-group">
                <label>New demand / orders</label>
                <input type="number" name="new_demand_history" value="42">
                <small>Monthly demand after the historical price change.</small>
            </div>

            <div class="section-title">4. Market Uncertainty Ranges</div>

            <div class="form-group range-card">
                <label>Market growth range %</label>
                <input type="hidden" name="market_growth_min" id="market_growth_min" value="0">
                <input type="hidden" name="market_growth_max" id="market_growth_max" value="5">

                <div class="dual-slider">
                    <div class="slider-track-bg"></div>
                    <div class="slider-track-fill" id="market_growth_fill"></div>

                    <input type="range" id="market_growth_low" min="-10" max="15" value="0"
                           oninput="updateDualRange('market_growth', '%', this)">
                    <input type="range" id="market_growth_high" min="-10" max="15" value="5"
                           oninput="updateDualRange('market_growth', '%', this)">
                </div>

                <div class="dual-label-row">
                    <div>
                        <small>Min</small>
                        <span id="market_growth_low_label">0%</span>
                    </div>
                    <div>
                        <small>Max</small>
                        <span id="market_growth_high_label">5%</span>
                    </div>
                </div>

                <small>Positive demand change from market or industry growth.</small>
            </div>

            <div class="form-group range-card">
                <label>Customer budget pressure range %</label>
                <input type="hidden" name="budget_pressure_min" id="budget_pressure_min" value="1">
                <input type="hidden" name="budget_pressure_max" id="budget_pressure_max" value="5">

                <div class="dual-slider">
                    <div class="slider-track-bg"></div>
                    <div class="slider-track-fill" id="budget_pressure_fill"></div>

                    <input type="range" id="budget_pressure_low" min="0" max="20" value="1"
                           oninput="updateDualRange('budget_pressure', '%', this)">
                    <input type="range" id="budget_pressure_high" min="0" max="20" value="5"
                           oninput="updateDualRange('budget_pressure', '%', this)">
                </div>

                <div class="dual-label-row">
                    <div>
                        <small>Min</small>
                        <span id="budget_pressure_low_label">1%</span>
                    </div>
                    <div>
                        <small>Max</small>
                        <span id="budget_pressure_high_label">5%</span>
                    </div>
                </div>

                <small>Negative demand pressure caused by tighter customer budgets.</small>
            </div>

            <div class="form-group range-card">
                <label>Material shock impact range %</label>
                <input type="hidden" name="material_shock_min" id="material_shock_min" value="1">
                <input type="hidden" name="material_shock_max" id="material_shock_max" value="4">

                <div class="dual-slider">
                    <div class="slider-track-bg"></div>
                    <div class="slider-track-fill" id="material_shock_fill"></div>

                    <input type="range" id="material_shock_low" min="0" max="20" value="1"
                           oninput="updateDualRange('material_shock', '%', this)">
                    <input type="range" id="material_shock_high" min="0" max="20" value="4"
                           oninput="updateDualRange('material_shock', '%', this)">
                </div>

                <div class="dual-label-row">
                    <div>
                        <small>Min</small>
                        <span id="material_shock_low_label">1%</span>
                    </div>
                    <div>
                        <small>Max</small>
                        <span id="material_shock_high_label">4%</span>
                    </div>
                </div>

                <small>Demand reduction caused by material price volatility or customer delay.</small>
            </div>

            <div class="form-group range-card">
                <label>Material inflation range %</label>
                <input type="hidden" name="material_inflation_min" id="material_inflation_min" value="3">
                <input type="hidden" name="material_inflation_max" id="material_inflation_max" value="10">

                <div class="dual-slider">
                    <div class="slider-track-bg"></div>
                    <div class="slider-track-fill" id="material_inflation_fill"></div>

                    <input type="range" id="material_inflation_low" min="0" max="20" value="3"
                           oninput="updateDualRange('material_inflation', '%', this)">
                    <input type="range" id="material_inflation_high" min="0" max="20" value="10"
                           oninput="updateDualRange('material_inflation', '%', this)">
                </div>

                <div class="dual-label-row">
                    <div>
                        <small>Min</small>
                        <span id="material_inflation_low_label">3%</span>
                    </div>
                    <div>
                        <small>Max</small>
                        <span id="material_inflation_high_label">10%</span>
                    </div>
                </div>

                <small>Cost increase from material price inflation.</small>
            </div>

            <div class="section-title">5. Price Decision and Simulation Settings</div>

            <div class="form-group">
                <label>Maximum price increase to test %</label>
                <input type="range" name="max_price_increase" min="1" max="30" value="20" oninput="maxIncVal.innerText=this.value">
                <span class="range-value"><span id="maxIncVal">20</span>%</span>
                <small>Price increase is a decision variable. It is tested across the selected range, not randomized.</small>
            </div>

            <div class="form-group">
                <label>Monte Carlo simulations per price level</label>
                <select name="n_simulations">
                    <option value="500">500 simulations</option>
                    <option value="1000" selected>1,000 simulations</option>
                    <option value="3000">3,000 simulations</option>
                </select>
            </div>

        </div>

        <div class="button-wrap">
            <button type="submit">Run</button>
        </div>
    </form>
</div>

</div>

<script>
function formatNumberWithCommas(value) {
    value = value.replace(/,/g, "");
    if (value === "" || isNaN(value)) return "";
    return Number(value).toLocaleString("en-US");
}

document.querySelectorAll(".money-input").forEach(function(input) {
    input.addEventListener("input", function() {
        const cursorPosition = input.selectionStart;
        const oldLength = input.value.length;

        input.value = formatNumberWithCommas(input.value);

        const newLength = input.value.length;
        const newPosition = Math.max(0, cursorPosition + (newLength - oldLength));
        input.setSelectionRange(newPosition, newPosition);
    });
});

document.querySelector("form").addEventListener("submit", function() {
    document.querySelectorAll(".money-input").forEach(function(input) {
        input.value = input.value.replace(/,/g, "");
    });
});

function updateDualRange(prefix, suffix, activeInput) {
    const low = document.getElementById(prefix + "_low");
    const high = document.getElementById(prefix + "_high");
    const fill = document.getElementById(prefix + "_fill");

    const min = Number(low.min);
    const max = Number(low.max);

    let lowVal = Number(low.value);
    let highVal = Number(high.value);

    if (lowVal > highVal) {
        if (activeInput && activeInput.id.endsWith("_low")) {
            low.value = highVal;
            lowVal = highVal;
        } else {
            high.value = lowVal;
            highVal = lowVal;
        }
    }

    const leftPercent = ((lowVal - min) / (max - min)) * 100;
    const rightPercent = ((highVal - min) / (max - min)) * 100;

    fill.style.left = leftPercent + "%";
    fill.style.width = (rightPercent - leftPercent) + "%";

    document.getElementById(prefix + "_min").value = lowVal;
    document.getElementById(prefix + "_max").value = highVal;

    document.getElementById(prefix + "_low_label").innerText = lowVal + suffix;
    document.getElementById(prefix + "_high_label").innerText = highVal + suffix;
}

window.addEventListener("load", function() {
    updateDualRange("market_growth", "%");
    updateDualRange("budget_pressure", "%");
    updateDualRange("material_shock", "%");
    updateDualRange("material_inflation", "%");
});
</script>

</body>
</html>
"""

LOADING_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Loading...</title>
<style>
body {
    margin: 0;
    font-family: Poppins, Arial, sans-serif;
    background: #0f172a;
    color: white;
    height: 100vh;
    display: flex;
    justify-content: center;
    align-items: center;
    flex-direction: column;
}

.loader {
    width: 90px;
    height: 90px;
    border: 10px solid rgba(255,255,255,.2);
    border-top: 10px solid #00cc66;
    border-radius: 50%;
    animation: spin 1s linear infinite;
}

@keyframes spin {
    to { transform: rotate(360deg); }
}

h1 {
    margin-top: 30px;
}

.progress {
    margin-top: 25px;
    width: 380px;
    height: 12px;
    background: rgba(255,255,255,.2);
    border-radius: 20px;
    overflow: hidden;
}

.bar {
    height: 100%;
    width: 0;
    background: #00cc66;
    animation: loading 5s forwards;
}

@keyframes loading {
    to { width: 100%; }
}
</style>
</head>

<body>

<div class="loader"></div>
<h1>Running elasticity-based Monte Carlo simulation...</h1>
<p>Randomizing market conditions and estimating demand, cost, profit, and risk...</p>

<div class="progress">
    <div class="bar"></div>
</div>

<script>
setTimeout(function() {
    window.location.href = "/result";
}, 5000);
</script>

</body>
</html>
"""

RESULT_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>PricePilot Result</title>
<script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
<style>
body {
    font-family: Poppins, Arial, sans-serif;
    margin: 0;
    background: linear-gradient(135deg, #0f172a, #111827);
    color: white;
    min-height: 100vh;
}

.container {
    max-width: 1150px;
    margin: auto;
    padding: 40px;
}

h1 {
    text-align: center;
    font-size: 42px;
}

.card {
    background: rgba(255,255,255,0.06);
    padding: 25px;
    border-radius: 18px;
    margin: 20px 0;
    box-shadow: 0 20px 45px rgba(0,0,0,0.25);
    border: 1px solid rgba(255,255,255,0.1);
}

.grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 20px;
}

.metric {
    background: rgba(255,255,255,0.08);
    padding: 20px;
    border-radius: 14px;
    text-align: center;
}

.metric p {
    color: #00cc66;
    font-size: 22px;
    font-weight: 800;
}

.result-summary {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 18px;
    margin-top: 22px;
}

.result-summary .metric {
    min-height: 120px;
}

.chart-note {
    color: #cbd5e1;
    font-size: 14px;
    line-height: 1.6;
    margin-top: -8px;
    margin-bottom: 22px;
    background: rgba(255,255,255,0.045);
    padding: 14px 16px;
    border-radius: 12px;
    border-left: 4px solid #00cc66;
}

.strategy-card {
    min-height: 250px;
}

.insight-box {
    display: none;
    margin-top: 25px;
    line-height: 1.75;
    color: #e5e7eb;
}

.insight-box h2 {
    color: white;
}

.insight-box h3 {
    color: #00cc66;
}

.try-again-wrap {
    text-align: center;
    margin-top: 30px;
}

.btn-danger {
    background: linear-gradient(135deg, #dc2626, #ef4444) !important;
    box-shadow: 0 8px 20px rgba(239, 68, 68, 0.28) !important;
}

.btn-danger:hover {
    background: linear-gradient(135deg, #ef4444, #f87171) !important;
    box-shadow: 0 12px 28px rgba(239, 68, 68, 0.45) !important;
}

""" + BUTTON_CSS + """

@media (max-width: 900px) {
    .result-summary {
        grid-template-columns: repeat(2, 1fr);
    }
}

@media (max-width: 768px) {
    .grid,
    .result-summary {
        grid-template-columns: 1fr;
    }
}
</style>
</head>

<body>
<div class="container">

<h1>PricePilot Result</h1>

<div class="card">
    <h2>Pricing Recommendation Summary</h2>

    <div class="result-summary">
        <div class="metric">
            <h3>Current Base Price</h3>
            <p>{{ result.base_price }} VND</p>
        </div>

        <div class="metric">
            <h3>Current Expected Profit</h3>
            <p>{{ result.current_profit }} VND</p>
        </div>

        <div class="metric">
            <h3>Recommended Range</h3>
            <p>{{ result.recommended_range }}</p>
        </div>

        <div class="metric">
            <h3>Expected Profit</h3>
            <p>{{ result.recommended_profit }} VND</p>
        </div>
    </div>

    <div class="result-summary">
        <div class="metric">
            <h3>Best Single Increase</h3>
            <p>{{ result.recommended_increase }}</p>
        </div>

        <div class="metric">
            <h3>Probability of Lower Profit</h3>
            <p>{{ result.recommended_loss_probability }}</p>
        </div>

        <div class="metric">
            <h3>Average Demand</h3>
            <p>{{ result.recommended_average_demand }} orders</p>
        </div>

        <div class="metric">
            <h3>Average Demand Loss</h3>
            <p>{{ result.recommended_demand_loss }}</p>
        </div>
    </div>
</div>

<div class="card">
    <h2>Expected Profit by Price Increase</h2>
    {{ profit_chart | safe }}
    <div class="chart-note">
        This chart shows the average expected profit for each tested price increase level.
        Each point is calculated from many Monte Carlo simulations under different market conditions.
        The highest point does not automatically mean the safest strategy, because it may also involve higher demand loss or downside risk.
    </div>

    <h2>Average Demand by Price Increase</h2>
    {{ demand_chart | safe }}
    <div class="chart-note">
        This chart shows how expected monthly demand changes as price increases.
        Demand decreases because the model applies price elasticity, customer budget pressure, and material shock impact.
        This helps explain why increasing price too much may reduce total orders.
    </div>

    <h2>Profit Distribution at Recommended Increase</h2>
    {{ dist_chart | safe }}
    <div class="chart-note">
        This histogram shows the range of possible profit outcomes at the recommended price increase.
        It is not displayed only for the maximum price increase; it is based on the recommended balanced scenario.
        The distribution helps show risk: if the bars are widely spread, profit is more uncertain.
    </div>
</div>

<div class="grid">
    <div class="card strategy-card">
        <h3>🔴 Aggressive Strategy</h3>
        <p><b>{{ result.aggressive_range }}</b></p>
        <p>
        This strategy focuses on maximizing expected profit. It is suitable when the business is willing to accept
        stronger demand reduction in exchange for a higher margin per order.
        </p>
        <p>
        However, this option should be used carefully because a high price increase may reduce demand significantly,
        increase fixed cost per order, and create higher downside risk if market conditions turn unfavorable.
        </p>
    </div>

    <div class="card strategy-card">
        <h3>🟡 Balanced Strategy</h3>
        <p><b>{{ result.balanced_range }}</b></p>
        <p>
        This is the recommended strategy for the MVP. It balances expected profit with demand retention and risk control.
        The system selects this range by looking for a good profit outcome while keeping demand loss and probability of lower profit at acceptable levels.
        </p>
        <p>
        This option is usually more practical for SME mechanical manufacturing businesses because it avoids relying only on maximum profit.
        </p>
    </div>

    <div class="card strategy-card">
        <h3>🟢 Conservative Strategy</h3>
        <p><b>{{ result.conservative_range }}</b></p>
        <p>
        This strategy prioritizes demand stability and lower downside risk. It is suitable when the firm wants to protect customer volume,
        avoid sudden order loss, or maintain long-term relationships.
        </p>
        <p>
        The expected profit may be lower than the aggressive option, but the business is less exposed to demand uncertainty.
        </p>
    </div>
</div>

<div class="card">
    <button onclick="toggleInsight()">View detailed insight</button>

    <div id="insightBox" class="insight-box">
        <h2>Detailed Insight</h2>

        <h3>1. How the system calculates the current baseline</h3>
        <p>
        First, PricePilot calculates the firm's monthly production cost. This includes material cost,
        waste-adjusted material cost, labor cost, electricity and rent, maintenance, and machine depreciation.
        Then the system divides total monthly cost by current demand to estimate current cost per order.
        The current base price is calculated from cost per order and target margin.
        </p>

        <h3>2. How elasticity is used</h3>
        <p>
        Elasticity is calculated from historical price-demand data. It measures how strongly demand changed
        when price changed in the past. In this model, elasticity is fixed after being calculated.
        It is not randomly guessed by Monte Carlo.
        </p>

        <h3>3. How demand changes in the simulation</h3>
        <p>
        For each tested price increase, the system estimates demand change using this logic:
        market growth increases demand, while customer budget pressure, material shock impact,
        and the elasticity effect of price increase reduce demand.
        </p>

        <p>
        Demand change = market growth − customer budget pressure − material shock impact − elasticity × price increase.
        </p>

        <h3>4. What Monte Carlo randomizes</h3>
        <p>
        Monte Carlo randomizes uncertain market conditions, not the price decision itself.
        The randomized variables are market growth, customer budget pressure, material shock impact,
        and material inflation. This allows the system to test how the same price increase performs under many possible market situations.
        </p>

        <h3>5. Why profit may fall even when price increases</h3>
        <p>
        Increasing price raises revenue per order, but it can also reduce demand.
        When demand decreases, fixed costs are spread across fewer orders, so fixed cost per order increases.
        Therefore, a high price increase may look attractive at first but can reduce profit if demand falls too much.
        </p>

        <h3>6. Final business interpretation</h3>
        <p>
        PricePilot should be used as a decision-support tool, not as an automatic pricing rule.
        The recommended range shows where profit, demand, and risk appear most balanced under simulated market conditions.
        Final pricing should still consider customer contracts, competitor quotations, production capacity,
        customer relationships, and material price volatility.
        </p>
    </div>
</div>

<div class="try-again-wrap">
    <a class="btn btn-danger" href="/input">Try Again</a>
</div>

</div>

<script>
function toggleInsight() {
    const box = document.getElementById("insightBox");
    box.style.display = box.style.display === "none" ? "block" : "none";
}
</script>

</body>
</html>
"""


@app.route("/")
def intro():
    return render_template_string(INTRO_HTML)


@app.route("/input")
def input_page():
    return render_template_string(INPUT_HTML)


@app.route("/run", methods=["POST"])
def run_simulation():
    session["form"] = dict(request.form)
    return redirect(url_for("loading"))


@app.route("/loading")
def loading():
    return render_template_string(LOADING_HTML)


def parse_number(value):
    return float(str(value).replace(",", ""))


def swap_if_needed(a, b):
    if a > b:
        return b, a
    return a, b


def format_range_label(left, right):
    return f"{left:.0f}%–{right:.0f}%"


@app.route("/result")
def result_page():
    form = session.get("form")

    if not form:
        return redirect(url_for("input_page"))

    material = form["material"]

    tons = float(form["tons"])
    waste_rate = float(form["waste_rate"]) / 100

    workers = float(form["workers"])
    salary = parse_number(form["salary"])

    electricity_year = parse_number(form["electricity_year"])
    maintenance_year = parse_number(form["maintenance_year"])
    machine_value = parse_number(form["machine_value"])
    machine_life = float(form["machine_life"])

    base_demand = float(form["base_demand"])
    margin = float(form["margin"]) / 100

    old_price = parse_number(form["old_price"])
    new_price_history = parse_number(form["new_price_history"])
    old_demand = float(form["old_demand"])
    new_demand_history = float(form["new_demand_history"])

    price_change_pct = (new_price_history - old_price) / max(old_price, 1)
    demand_change_pct = (new_demand_history - old_demand) / max(old_demand, 1)

    if abs(price_change_pct) < 0.0001:
        elasticity = 1.0
    else:
        elasticity = abs(demand_change_pct) / abs(price_change_pct)

    elasticity = max(min(elasticity, 3.0), 0.1)

    market_growth_min = float(form["market_growth_min"]) / 100
    market_growth_max = float(form["market_growth_max"]) / 100

    budget_pressure_min = float(form["budget_pressure_min"]) / 100
    budget_pressure_max = float(form["budget_pressure_max"]) / 100

    material_shock_min = float(form["material_shock_min"]) / 100
    material_shock_max = float(form["material_shock_max"]) / 100

    material_inflation_min = float(form["material_inflation_min"]) / 100
    material_inflation_max = float(form["material_inflation_max"]) / 100

    max_price_increase = float(form["max_price_increase"])
    n_simulations = int(form["n_simulations"])

    market_growth_min, market_growth_max = swap_if_needed(market_growth_min, market_growth_max)
    budget_pressure_min, budget_pressure_max = swap_if_needed(budget_pressure_min, budget_pressure_max)
    material_shock_min, material_shock_max = swap_if_needed(material_shock_min, material_shock_max)
    material_inflation_min, material_inflation_max = swap_if_needed(material_inflation_min, material_inflation_max)

    safe_base_demand = max(base_demand, 1)

    material_unit_cost = MATERIAL_PRICE[material]

    monthly_material_cost = material_unit_cost * tons
    adjusted_material_cost = monthly_material_cost * (1 + waste_rate)

    monthly_labor_cost = workers * salary

    monthly_electricity_rent = electricity_year / 12
    monthly_maintenance = maintenance_year / 12
    monthly_depreciation = machine_value / (machine_life * 12)

    fixed_cost = monthly_electricity_rent + monthly_maintenance + monthly_depreciation
    total_monthly_cost = adjusted_material_cost + monthly_labor_cost + fixed_cost

    variable_cost_per_order = (adjusted_material_cost + monthly_labor_cost) / safe_base_demand
    fixed_cost_per_order = fixed_cost / safe_base_demand
    current_cost_per_order = variable_cost_per_order + fixed_cost_per_order

    base_price = current_cost_per_order / max(1 - margin, 0.01)
    current_profit = (base_price - current_cost_per_order) * safe_base_demand

    rows = []
    simulation_rows = []

    price_grid = np.arange(0, max_price_increase + 0.001, 0.5)

    for inc in price_grid:
        inc_rate = inc / 100

        profits = []
        demands = []
        demand_changes = []
        costs = []

        for sim in range(n_simulations):
            market_growth_sim = np.random.uniform(market_growth_min, market_growth_max)
            budget_pressure_sim = np.random.uniform(budget_pressure_min, budget_pressure_max)
            material_shock_sim = np.random.uniform(material_shock_min, material_shock_max)
            material_inflation_sim = np.random.uniform(material_inflation_min, material_inflation_max)

            total_demand_change = (
                market_growth_sim
                - budget_pressure_sim
                - material_shock_sim
                - elasticity * inc_rate
            )

            new_demand = base_demand * (1 + total_demand_change)
            new_demand = max(new_demand, 0.1)

            new_selling_price = base_price * (1 + inc_rate)

            new_variable_cost_per_order = variable_cost_per_order * (1 + material_inflation_sim)
            new_fixed_cost_per_order = fixed_cost / max(new_demand, 1)
            new_cost_per_order = new_variable_cost_per_order + new_fixed_cost_per_order

            expected_profit = (new_selling_price - new_cost_per_order) * new_demand

            profits.append(expected_profit)
            demands.append(new_demand)
            demand_changes.append(total_demand_change)
            costs.append(new_cost_per_order)

            simulation_rows.append({
                "Increase %": inc,
                "Simulation": sim + 1,
                "Elasticity": elasticity,
                "Market Growth %": market_growth_sim * 100,
                "Budget Pressure %": budget_pressure_sim * 100,
                "Material Shock Impact %": material_shock_sim * 100,
                "Material Inflation %": material_inflation_sim * 100,
                "Demand Change %": total_demand_change * 100,
                "Demand": new_demand,
                "New Cost per Order": new_cost_per_order,
                "Profit": expected_profit
            })

        profits_array = np.array(profits)
        demands_array = np.array(demands)
        demand_changes_array = np.array(demand_changes)
        costs_array = np.array(costs)

        rows.append({
            "Increase %": inc,
            "Expected Profit": profits_array.mean(),
            "Min Profit": profits_array.min(),
            "Max Profit": profits_array.max(),
            "Probability of Lower Profit": np.mean(profits_array < current_profit),
            "Average Demand": demands_array.mean(),
            "Average Demand Change %": demand_changes_array.mean() * 100,
            "Average Demand Loss %": max((base_demand - demands_array.mean()) / max(base_demand, 1) * 100, 0),
            "Average Cost per Order": costs_array.mean()
        })

    df = pd.DataFrame(rows)
    simulation_df = pd.DataFrame(simulation_rows)

    best = df.loc[df["Expected Profit"].idxmax()]
    best_inc = float(best["Increase %"])

    bin_edges = np.arange(0, max_price_increase + 2.001, 2)
    if bin_edges[-1] < max_price_increase:
        bin_edges = np.append(bin_edges, max_price_increase)

    labels = []
    for i in range(len(bin_edges) - 1):
        labels.append(format_range_label(bin_edges[i], bin_edges[i + 1]))

    df["Price Range"] = pd.cut(
        df["Increase %"],
        bins=bin_edges,
        labels=labels,
        include_lowest=True,
        right=True
    )

    range_summary = df.groupby("Price Range", observed=False).agg({
        "Expected Profit": "mean",
        "Probability of Lower Profit": "mean",
        "Average Demand": "mean",
        "Average Demand Loss %": "mean"
    }).reset_index()

    aggressive_row = range_summary.loc[range_summary["Expected Profit"].idxmax()]
    aggressive_range = str(aggressive_row["Price Range"])

    balanced_candidates = range_summary[
        (range_summary["Average Demand"] >= base_demand * 0.75) &
        (range_summary["Probability of Lower Profit"] <= 0.35)
    ]

    if balanced_candidates.empty:
        balanced_candidates = range_summary[
            range_summary["Average Demand"] >= base_demand * 0.65
        ]

    if balanced_candidates.empty:
        balanced_candidates = range_summary

    balanced_row = balanced_candidates.loc[balanced_candidates["Expected Profit"].idxmax()]
    balanced_range = str(balanced_row["Price Range"])

    conservative_candidates = range_summary[
        (range_summary["Average Demand"] >= base_demand * 0.90) &
        (range_summary["Probability of Lower Profit"] <= 0.25)
    ]

    if conservative_candidates.empty:
        conservative_candidates = range_summary[
            range_summary["Average Demand"] >= base_demand * 0.85
        ]

    if conservative_candidates.empty:
        conservative_candidates = range_summary

    conservative_row = conservative_candidates.loc[conservative_candidates["Probability of Lower Profit"].idxmin()]
    conservative_range = str(conservative_row["Price Range"])

    balanced_points = df[df["Price Range"].astype(str) == balanced_range]

    if balanced_points.empty:
        recommended_single = best
    else:
        recommended_single = balanced_points.loc[balanced_points["Expected Profit"].idxmax()]

    recommended_inc = float(recommended_single["Increase %"])

    fig_profit = px.line(
        df,
        x="Increase %",
        y="Expected Profit",
        markers=True,
        title="Expected Profit by Price Increase"
    )
    fig_profit.update_layout(
        paper_bgcolor="#111827",
        plot_bgcolor="#111827",
        font_color="white"
    )
    profit_chart = pio.to_html(fig_profit, full_html=False)

    fig_demand = px.line(
        df,
        x="Increase %",
        y="Average Demand",
        markers=True,
        title="Average Demand by Price Increase"
    )
    fig_demand.update_layout(
        paper_bgcolor="#111827",
        plot_bgcolor="#111827",
        font_color="white"
    )
    demand_chart = pio.to_html(fig_demand, full_html=False)

    dist_df = simulation_df[np.isclose(simulation_df["Increase %"], recommended_inc)]

    fig_dist = px.histogram(
        dist_df,
        x="Profit",
        nbins=40,
        title=f"Profit Distribution at Recommended {recommended_inc:.1f}% Price Increase"
    )
    fig_dist.update_layout(
        paper_bgcolor="#111827",
        plot_bgcolor="#111827",
        font_color="white"
    )
    dist_chart = pio.to_html(fig_dist, full_html=False)

    result = {
        "base_price": f"{base_price:,.0f}",
        "current_profit": f"{current_profit:,.0f}",

        "aggressive_range": aggressive_range,
        "balanced_range": balanced_range,
        "conservative_range": conservative_range,

        "recommended_range": balanced_range,
        "recommended_increase": f"{recommended_inc:.1f}%",
        "recommended_profit": f"{recommended_single['Expected Profit']:,.0f}",
        "recommended_loss_probability": f"{recommended_single['Probability of Lower Profit'] * 100:.1f}%",
        "recommended_average_demand": f"{recommended_single['Average Demand']:.1f}",
        "recommended_demand_loss": f"{recommended_single['Average Demand Loss %']:.1f}%",

        "n_simulations": n_simulations
    }

    return render_template_string(
        RESULT_HTML,
        result=result,
        profit_chart=profit_chart,
        demand_chart=demand_chart,
        dist_chart=dist_chart
    )


if __name__ == "__main__":
    app.run(debug=False)

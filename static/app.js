const $ = (id) => document.getElementById(id);
let apiBase = localStorage.getItem("novatrade_api") || "http://127.0.0.1:8000";
let currentCandles = [];
let currentSignal = null;
let currentPrice = null;
let positions = [];
let demoBalance = 10000;
let closedPnl = 0;
let chart = null;

const symbols = {
  crypto: ["BTC/USDT", "ETH/USDT"],
  forex: ["EURUSD=X", "GBPUSD=X", "USDJPY=X"],
  stocks: ["AAPL", "MSFT", "NVDA"]
};

function setMessage(message, error = false) {
  $("apiMessage").textContent = message;
  $("apiMessage").style.color = error ? "#ff8798" : "#8394ad";
}
function setConnection(ok) {
  $("connectionText").textContent = ok ? "API server ulandi" : "API server ulanmagan";
  document.querySelector(".connection-dot").style.background = ok ? "#30d69a" : "#e3aa52";
}
function money(value) {
  return new Intl.NumberFormat("en-US", {style:"currency",currency:"USD"}).format(value);
}
function selectedSymbol() { return $("symbol").value; }
function selectedMarket() { return $("market").value; }
function selectedTimeframe() { return $("timeframe").value; }

function refreshSymbolOptions() {
  const list = symbols[selectedMarket()];
  $("symbol").innerHTML = list.map(s => `<option value="${s}">${s}</option>`).join("");
}
async function api(path) {
  const response = await fetch(apiBase.replace(/\/$/, "") + path);
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || "API so‘rovi bajarilmadi");
  return body;
}
function renderChart(candles) {
  const ctx = $("priceChart").getContext("2d");
  const labels = candles.map(c => new Date(c.time).toLocaleString());
  const values = candles.map(c => Number(c.close));
  $("chartEmpty").style.display = "none";
  if (chart) chart.destroy();
  chart = new Chart(ctx, {
    type:"line",
    data:{labels,datasets:[{data:values,borderColor:"#6c9bff",backgroundColor:"rgba(91,140,255,.12)",fill:true,tension:.28,pointRadius:0,borderWidth:2}]},
    options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false},tooltip:{mode:"index",intersect:false}},scales:{x:{ticks:{color:"#74849d",maxTicksLimit:6},grid:{display:false}},y:{ticks:{color:"#74849d"},grid:{color:"rgba(120,145,180,.12)"}}}}
  });
}
function showSignal(signal) {
  currentSignal = signal;
  const action = signal.action || "HOLD";
  $("signalResult").textContent = action === "BUY" ? "BUY SIGNAL" : action === "SELL" ? "SELL SIGNAL" : "HOLD / KUZATISH";
  $("signalResult").style.color = action === "BUY" ? "#30d69a" : action === "SELL" ? "#ff7185" : "#e3c27d";
  $("signalExplanation").textContent = signal.explanation || "Signal mavjud emas.";
  $("rsiValue").textContent = signal.rsi_14 ?? "—";
  $("smaFast").textContent = signal.sma_9 ?? "—";
  $("smaSlow").textContent = signal.sma_21 ?? "—";
  $("signalStatus").textContent = action;
}
async function loadMarket() {
  const market = selectedMarket();
  const symbol = selectedSymbol();
  const timeframe = selectedTimeframe();
  $("loadBtn").disabled = true;
  setMessage("Bozor ma’lumotlari yuklanmoqda…");
  try {
    const quote = await api(`/quote/${encodeURIComponent(market)}/${encodeURIComponent(symbol)}?timeframe=${encodeURIComponent(timeframe)}`);
    currentCandles = quote.candles || [];
    currentPrice = Number(quote.latest.close);
    $("lastPrice").textContent = currentPrice.toLocaleString("en-US",{maximumFractionDigits:6});
    $("priceCaption").textContent = symbol + " · " + market.toUpperCase();
    $("tradePrice").value = currentPrice;
    $("buyBtn").disabled = false;
    $("sellBtn").disabled = false;
    renderChart(currentCandles);
    setConnection(true);
    setMessage("Bozor ma’lumotlari muvaffaqiyatli olindi.");
    await loadSignal();
  } catch (error) {
    setConnection(false);
    $("chartEmpty").style.display = "grid";
    $("chartEmpty").textContent = error.message + " — API manzilini ⚙ orqali tekshiring.";
    setMessage(error.message, true);
  } finally {
    $("loadBtn").disabled = false;
  }
}
async function loadSignal() {
  try {
    const market = encodeURIComponent(selectedMarket());
    const symbol = encodeURIComponent(selectedSymbol());
    const timeframe = encodeURIComponent(selectedTimeframe());
    const [signal, analysis] = await Promise.all([
      api(`/signal/${market}/${symbol}?timeframe=${timeframe}`),
      api(`/analysis/${market}/${symbol}?timeframe=${timeframe}`)
    ]);
    showSignal(signal);
    const trendLabel = analysis.trend === "UPTREND" ? "O'SISH TRENDI" : analysis.trend === "DOWNTREND" ? "PASAYISH TRENDI" : "YONLAMA / NOANIQ";
    $("signalExplanation").textContent =
      `${trendLabel}. O'sish ehtimoli bo'yicha indikator bahosi: ${analysis.bullish_probability_estimate}%, pasayish: ${analysis.bearish_probability_estimate}%. ${analysis.momentum_note} Qo'llab-quvvatlash: ${analysis.support_20_candles}; qarshilik: ${analysis.resistance_20_candles}. Bu aniq prognoz emas.`;
    $("signalStatus").textContent = trendLabel;
  } catch (error) {
    $("signalResult").textContent = "TAHLIL MAVJUD EMAS";
    $("signalExplanation").textContent = error.message;
    $("signalStatus").textContent = "Xatolik";
  }
}
function updatePortfolio() {
  $("balance").textContent = money(demoBalance);
  $("openPositions").textContent = positions.length;
  $("pnl").textContent = money(closedPnl);
  $("pnl").style.color = closedPnl >= 0 ? "#30d69a" : "#ff7185";
  $("positionsBody").innerHTML = positions.length ? positions.map((p,i)=>`<tr><td>${p.symbol}</td><td>${p.side}</td><td>${money(p.amount)}</td><td><button class="text-btn" data-close="${i}">Yopish</button></td></tr>`).join("") : '<tr><td colspan="4" class="empty-row">Hozircha demo pozitsiya yo‘q.</td></tr>';
  document.querySelectorAll("[data-close]").forEach(btn=>btn.addEventListener("click",()=>closePosition(Number(btn.dataset.close))));
}
function openPosition(side) {
  const amount = Number($("tradeAmount").value);
  if (!currentPrice || !Number.isFinite(amount) || amount <= 0 || amount > demoBalance) {
    $("tradeMessage").textContent = "Miqdorni tekshiring. Demo balans yetarli bo‘lishi kerak.";
    return;
  }
  const units = amount / currentPrice;
  demoBalance -= amount;
  positions.push({symbol:selectedSymbol(),side,amount,entry:currentPrice,units});
  $("tradeMessage").textContent = `Demo ${side} pozitsiya ochildi. Birjaga buyurtma yuborilmadi.`;
  updatePortfolio();
}
function closePosition(index) {
  const p = positions[index];
  if (!p || !currentPrice) return;
  const value = p.units * currentPrice;
  const profit = p.side === "BUY" ? value - p.amount : p.amount - value;
  demoBalance += p.amount + profit;
  closedPnl += profit;
  positions.splice(index,1);
  $("tradeMessage").textContent = "Demo pozitsiya yopildi. Natija: " + money(profit);
  updatePortfolio();
}
$("market").addEventListener("change",()=>{refreshSymbolOptions();});
$("loadBtn").addEventListener("click",loadMarket);
$("signalBtn").addEventListener("click",loadSignal);
$("buyBtn").addEventListener("click",()=>openPosition("BUY"));
$("sellBtn").addEventListener("click",()=>openPosition("SELL"));
$("resetBtn").addEventListener("click",()=>{
  if(!confirm("Demo hisobni boshlang‘ich holatga qaytarasizmi?")) return;
  demoBalance=10000;closedPnl=0;positions=[];updatePortfolio();
  $("tradeMessage").textContent="Demo hisob qayta tiklandi.";
});
$("settingsBtn").addEventListener("click",()=>{$("apiUrl").value=apiBase;$("settingsDialog").showModal();});
$("saveSettings").addEventListener("click",(event)=>{
  event.preventDefault();
  const value=$("apiUrl").value.trim().replace(/\/$/,"");
  if(!value) return;
  apiBase=value;localStorage.setItem("novatrade_api",apiBase);$("settingsDialog").close();loadMarket();
});
$("localDate").textContent = new Date().toLocaleDateString("uz-UZ",{day:"numeric",month:"long",year:"numeric"});
refreshSymbolOptions();
updatePortfolio();
api("/health").then(()=>setConnection(true)).catch(()=>setConnection(false));

async function runMarketScan() {
  const button = $("scanBtn");
  const status = $("scanStatus");
  const resultsBox = $("scanResults");
  button.disabled = true;
  status.textContent = "Barcha tanlangan instrumentlar tekshirilmoqda. Bu biroz vaqt olishi mumkin...";
  resultsBox.innerHTML = "";
  try {
    const scope = encodeURIComponent($("scanMarket").value);
    const result = await api("/scan?market=" + scope);
    status.textContent = "Tekshirildi: " + result.symbols_checked + "/" + result.symbols_requested +
      " · Signallar: " + result.alerts_count + " · Ma'lumot yo'q: " + result.unavailable;
    if (!result.alerts || result.alerts.length === 0) {
      resultsBox.innerHTML = '<div class="empty-row">Hozircha kuchli erta ogohlantirish signali topilmadi.</div>';
    } else {
      resultsBox.innerHTML = result.alerts.map(item => {
        const up = item.status === "WATCH_UP";
        const reasons = (item.reasons || []).join(", ");
        return '<div class="scan-row"><div><b>' + item.symbol + '</b><small>' + item.market.toUpperCase() + ' · kuch ' + item.setup_strength + '</small></div><strong class="' + (up ? 'scan-up' : 'scan-down') + '">' + item.direction + '</strong><small>' + reasons + '</small></div>';
      }).join("");
    }
    status.title = result.scan_note || "";
  } catch (error) {
    status.textContent = "Skanerlash xatosi: " + error.message;
  } finally {
    button.disabled = false;
  }
}
$("scanBtn").addEventListener("click", runMarketScan);

const $ = (id) => document.getElementById(id);
let apiBase = localStorage.getItem("novatrade_api") || window.location.origin;
let chart = null;
let selectedLists = {crypto:["BTC/USDT","ETH/USDT"],forex:["EURUSD=X","GBPUSD=X"],stocks:["AAPL","MSFT","NVDA"],gold:["XAUUSD=X","GC=F"]};
function market(){return $("market").value}
function symbol(){return $("symbol").value}
function timeframe(){return $("timeframe").value}
function message(text,error=false){$("apiMessage").textContent=text;$("apiMessage").style.color=error?"#ff8798":"#8394ad"}
function connection(ok){$("connectionText").textContent=ok?"API server ulandi":"API server ulanmagan";document.querySelector(".connection-dot").style.background=ok?"#30d69a":"#e3aa52"}
async function api(path){const r=await fetch(apiBase.replace(/\/$/,"")+path);const data=await r.json().catch(()=>({}));if(!r.ok)throw new Error(data.detail||"API xatosi");return data}
function fillSymbols(){const items=selectedLists[market()]||[];$("symbol").innerHTML=items.map(x=>'<option value="'+x+'">'+(x==="XAUUSD=X"?"Oltin — XAU/USD (Forex)":x==="GC=F"?"Oltin — GC (COMEX fyuchers)":x)+'</option>').join("");}
async function loadUniverse(){try{const data=await api("/markets");for(const key of ["crypto","forex","stocks","gold"]){if(Array.isArray(data[key])&&data[key].length)selectedLists[key]=data[key];}fillSymbols();$("symbolCount").textContent=selectedLists[market()].length+" ta instrument mavjud";}catch(e){fillSymbols();$("symbolCount").textContent="Standart instrumentlar ro‘yxati";}}
function drawChart(candles,trend="SIDEWAYS"){
  $("chartEmpty").style.display="none";
  if(chart){chart.remove();chart=null;}
  const container=$("priceChart");
  const toSeconds=value=>{
    if(typeof value==="number") return value>1e12?Math.floor(value/1000):Math.floor(value);
    const parsed=Date.parse(value);
    return Number.isFinite(parsed)?Math.floor(parsed/1000):null;
  };
  const data=(candles||[]).map(c=>({
    time:toSeconds(c.time),
    open:Number(c.open),high:Number(c.high),low:Number(c.low),close:Number(c.close)
  })).filter(c=>c.time!==null&&[c.open,c.high,c.low,c.close].every(Number.isFinite))
    .sort((a,b)=>a.time-b.time);
  if(!data.length) throw new Error("Shamchali grafik uchun OHLC ma’lumotlari topilmadi.");
  chart=LightweightCharts.createChart(container,{
    width:container.clientWidth,height:container.clientHeight,
    layout:{background:{type:"solid",color:"#101a2b"},textColor:"#8190a8"},
    grid:{vertLines:{color:"rgba(120,145,180,.08)"},horzLines:{color:"rgba(120,145,180,.12)"}},
    rightPriceScale:{borderColor:"#293b55"},
    timeScale:{borderColor:"#293b55",timeVisible:true,secondsVisible:false},
    crosshair:{mode:LightweightCharts.CrosshairMode.Normal}
  });
  const series=chart.addCandlestickSeries({
    upColor:"#30d69a",downColor:"#ff7185",
    borderUpColor:"#30d69a",borderDownColor:"#ff7185",
    wickUpColor:"#30d69a",wickDownColor:"#ff7185"
  });
  series.setData(data);
  const isBuy=trend==="UPTREND",isSell=trend==="DOWNTREND";
  series.setMarkers([{time:data[data.length-1].time,position:isBuy?"belowBar":"aboveBar",color:isBuy?"#30d69a":isSell?"#ff7185":"#e3c27d",shape:isBuy?"arrowUp":isSell?"arrowDown":"circle",text:isBuy?"BUY":isSell?"SELL":"WAIT"}]);
  chart.timeScale().fitContent();
  if(window.ResizeObserver){
    const observer=new ResizeObserver(()=>{if(chart)chart.applyOptions({width:container.clientWidth,height:container.clientHeight});});
    observer.observe(container);
    chart._resizeObserver=observer;
  }
}
function renderAnalysis(a){const up=a.trend==="UPTREND";const down=a.trend==="DOWNTREND";const label=up?"BUY — SOTIB OLISH":down?"SELL — SOTISH":"WAIT — KUTISH";$("signalResult").textContent=label;$("signalResult").style.color=up?"#30d69a":down?"#ff7185":"#e3c27d";const bull=Number(a.bullish_probability_estimate??50);const bear=Number(a.bearish_probability_estimate??50);$("signalExplanation").textContent=(a.outlook||"Yo‘nalish noaniq")+". O‘sish taxmini: "+bull+"%, tushish taxmini: "+bear+"%. "+(a.probability_note||"Bu kafolat emas.");$("rsiValue").textContent=a.rsi_14;$("smaFast").textContent=a.sma_20;$("smaSlow").textContent=a.sma_50;const fmt=v=>v==null?"—":Number(v).toLocaleString("en-US",{maximumFractionDigits:8});$("signalStrength").textContent=(a.signal_strength_estimate_percent??"—")+"% (taxmin)";$("entryPrice").textContent=fmt(a.entry_price_estimate);$("stopLoss").textContent=fmt(a.stop_loss_estimate);$("takeProfit1").textContent=fmt(a.take_profit_1_estimate);$("takeProfit2").textContent=fmt(a.take_profit_2_estimate);$("riskNote").textContent=a.risk_level_note||"Darajalar taxminiy, kafolat emas.";}
function renderWarning(w){const up=w.status==="WATCH_UP",down=w.status==="WATCH_DOWN";const label=up?"BUY":down?"SELL":"WAIT";const fmt=n=>Number(n).toLocaleString("en-US",{maximumFractionDigits:8});$("warningResult").textContent=label;$("warningResult").style.color=up?"#30d69a":down?"#ff7185":"#e3c27d";$("warningDetails").textContent=label==="WAIT"?"Hozircha aniq yo‘nalish yo‘q; narx diapazoni ikki tomonga hisoblandi.":(up?"Ko‘tarilish ehtimoli bor. ":"Tushish ehtimoli bor. ")+"Bu kafolat emas.";$("forecast5m").textContent="±"+Number(w.estimated_change_5m_percent||0).toFixed(4)+"%";$("forecast15m").textContent="±"+Number(w.estimated_change_15m_percent||0).toFixed(4)+"%";$("forecastRange").textContent=fmt(w.estimated_price_low_15m)+" – "+fmt(w.estimated_price_high_15m);$("forecastConfidence").textContent=Number(w.confidence_estimate_percent||50)+"% (taxminiy)";$("warningNote").textContent=w.warning||"Taxminiy hisob, kafolat emas.";}
async function analyze(){const btn=$("analyzeBtn");btn.disabled=true;message("Tanlangan instrument tahlil qilinmoqda…");$("warningResult").textContent="TAHLIL KUTILMOQDA";try{const m=encodeURIComponent(market()),s=encodeURIComponent(symbol()),tf=encodeURIComponent(timeframe());const [q,a,w]=await Promise.all([api("/quote/"+m+"/"+s+"?timeframe="+tf),api("/analysis/"+m+"/"+s+"?timeframe="+tf),api("/early-warning/"+m+"/"+s)]);$("lastPrice").textContent=Number(q.latest.close).toLocaleString("en-US",{maximumFractionDigits:8});$("priceCaption").textContent=symbol()+" · "+market().toUpperCase();drawChart(q.candles||[],a.trend);renderAnalysis(a);renderWarning(w);connection(true);message("Tahlil yangilandi: "+new Date().toLocaleTimeString());}catch(e){connection(false);message(e.message,true);$("chartEmpty").style.display="grid";$("chartEmpty").textContent=e.message;$("signalResult").textContent="TAHLIL MAVJUD EMAS";$("warningResult").textContent="MA’LUMOT TOPILMADI";}finally{btn.disabled=false;}}
$("market").addEventListener("change",()=>{fillSymbols();$("symbolCount").textContent=selectedLists[market()].length+" ta instrument";});
$("analyzeBtn").addEventListener("click",analyze);
$("settingsBtn").addEventListener("click",()=>{$("apiUrl").value=apiBase;$("settingsDialog").showModal();});
$("saveSettings").addEventListener("click",e=>{e.preventDefault();const v=$("apiUrl").value.trim().replace(/\/$/,"");if(!v)return;apiBase=v;localStorage.setItem("novatrade_api",v);$("settingsDialog").close();loadUniverse().then(analyze);});
$("localDate").textContent=new Date().toLocaleDateString("uz-UZ",{day:"numeric",month:"long",year:"numeric"});
loadUniverse().then(()=>api("/health").then(()=>{connection(true);analyze()}).catch(()=>connection(false)));
setInterval(()=>{if(document.visibilityState==="visible")analyze()},60000);

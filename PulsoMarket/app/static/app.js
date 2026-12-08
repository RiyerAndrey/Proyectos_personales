const $ = (selector) => document.querySelector(selector);
const money = (value) => value == null ? '—' : new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2}).format(value);
const percent = (value) => `${value>=0?'+':''}${Number(value).toFixed(2)}%`;
let activeSymbol='AAPL',currentStock=null,chartRange='3M';
function toast(message){const el=$('#toast');el.textContent=message;el.style.display='block';clearTimeout(toast.timer);toast.timer=setTimeout(()=>el.style.display='none',3200)}
async function api(url){const response=await fetch(url),data=await response.json();if(!response.ok)throw new Error(data.detail||'No se pudo consultar el servicio.');return data}
function setMode(mode){const el=$('#dataMode'),labels={demo:'Datos de demostración',daily:'Histórico · cierre diario',provider:'Proveedor conectado',mixed:'Fuentes combinadas'};el.innerHTML=`<i></i>${labels[mode]||'Fuente de datos'}`;el.className=`data-chip ${mode}`}
function renderOverview(data){const labels={SPY:'SPY · S&P 500 ETF',QQQ:'QQQ · Nasdaq 100 ETF',AAPL:'AAPL · Apple',NVDA:'NVDA · NVIDIA'};$('.market-strip').innerHTML=data.items.map(item=>`<article class="market-card"><span>${labels[item.symbol]||`${item.symbol} · ${item.name}`}</span><strong>${money(item.price)}</strong><small class="${item.change_pct<0?'negative':''}">${percent(item.change_pct)}</small></article>`).join('');setMode(data.mode)}
function drawLineChart(canvas,bars){
 const ctx=canvas.getContext('2d'),rect=canvas.getBoundingClientRect(),dpr=window.devicePixelRatio||1;
 canvas.width=Math.max(1,Math.floor(rect.width*dpr));canvas.height=Math.max(1,Math.floor(rect.height*dpr));ctx.setTransform(dpr,0,0,dpr,0,0);
 const width=rect.width,height=rect.height;ctx.clearRect(0,0,width,height);if(!bars.length)return;
 const prices=bars.map(x=>x.close),smaValues=bars.map(x=>x.sma20).filter(x=>x!=null),allValues=prices.concat(smaValues);
 const min=Math.min(...allValues)*.985,max=Math.max(...allValues)*1.015,left=48,right=12,top=12,bottom=24,chartW=width-left-right,chartH=height-top-bottom;
 ctx.font='10px DM Sans';ctx.fillStyle='#9aa5b4';ctx.strokeStyle='#edf1f6';ctx.lineWidth=1;
 for(let i=0;i<5;i++){const yy=top+chartH*i/4;ctx.beginPath();ctx.moveTo(left,yy);ctx.lineTo(width-right,yy);ctx.stroke();ctx.fillText((max-(max-min)*i/4).toFixed(0),2,yy+3)}
 const x=i=>left+chartW*i/Math.max(1,bars.length-1),y=v=>top+chartH*(max-v)/(max-min||1);
 ctx.beginPath();bars.forEach((bar,i)=>{if(i===0)ctx.moveTo(x(i),y(bar.close));else ctx.lineTo(x(i),y(bar.close))});ctx.lineTo(x(bars.length-1),top+chartH);ctx.lineTo(x(0),top+chartH);ctx.closePath();
 const gradient=ctx.createLinearGradient(0,top,0,top+chartH);gradient.addColorStop(0,'rgba(66,108,230,.16)');gradient.addColorStop(1,'rgba(66,108,230,0)');ctx.fillStyle=gradient;ctx.fill();
 ctx.beginPath();ctx.strokeStyle='#416ce8';ctx.lineWidth=2.2;ctx.lineJoin='round';bars.forEach((bar,i)=>{if(i===0)ctx.moveTo(x(i),y(bar.close));else ctx.lineTo(x(i),y(bar.close))});ctx.stroke();
 const smaBars=bars.map((bar,i)=>({i,value:bar.sma20})).filter(point=>point.value!=null);
 if(smaBars.length>1){ctx.beginPath();ctx.strokeStyle='#9aaedb';ctx.lineWidth=1.5;ctx.setLineDash([4,3]);smaBars.forEach((point,index)=>{if(index===0)ctx.moveTo(x(point.i),y(point.value));else ctx.lineTo(x(point.i),y(point.value))});ctx.stroke();ctx.setLineDash([])}
 ctx.fillStyle='#8f9bad';ctx.font='9px DM Sans';[0,Math.floor((bars.length-1)/2),bars.length-1].forEach(i=>{if(bars[i])ctx.fillText(bars[i].date,Math.max(left,x(i)-24),height-5)});
}
function visibleBars(bars){const counts={'1M':22,'3M':66,'6M':130,'1A':250};return bars.slice(-Math.min(counts[chartRange]||66,bars.length))}
function renderStock(data){
 currentStock=data;const q=data.quote,ind=data.indicators;$('#companyName').innerHTML=`${data.company} <span class="ticker-pill">${data.symbol}</span>`;
 $('#lastPrice').textContent=money(q.price);$('#priceChange').textContent=`${money(Math.abs(q.change))} (${percent(q.change_pct)})`;$('#priceChange').className=`change ${q.change_pct<0?'negative':''}`;
 $('#dayHigh').textContent=money(q.high);$('#dayLow').textContent=money(q.low);$('#dayOpen').textContent=money(q.open);$('#previousClose').textContent=money(q.previous_close);
 $('#rsiValue').textContent=ind.rsi14==null?'—':ind.rsi14.toFixed(1);$('#rsiLabel').textContent=ind.rsi14==null?'Sin datos':ind.rsi14>=70?'Zona alta':ind.rsi14<=30?'Zona baja':'Intermedio';
 $('#sma20Value').textContent=money(ind.sma20);$('#sma50Value').textContent=money(ind.sma50);$('#macdValue').textContent=ind.macd==null?'—':ind.macd.toFixed(3);$('#macdLabel').textContent=ind.macd_signal==null?'—':ind.macd>=ind.macd_signal?'Sobre señal':'Bajo señal';
 $('#chartAsOf').textContent=`Fuente: ${data.source} · ${data.as_of||'fecha no indicada'}`;const bars=visibleBars(data.history);$('#chartEmpty').hidden=bars.length>0;drawLineChart($('#priceChart'),bars);setMode(data.mode);
}
async function loadStock(symbol){activeSymbol=symbol.toUpperCase();try{const data=await api(`/api/stocks/${encodeURIComponent(activeSymbol)}`);renderStock(data);await loadNews(activeSymbol)}catch(error){toast(error.message)}}
async function loadOverview(){try{renderOverview(await api('/api/market/overview'))}catch(error){toast(`Mercado: ${error.message}`)}}
async function loadNews(symbol){
 const host=$('#newsList');host.innerHTML='<div class="loading-row">Consultando noticias…</div>';
 try{const data=await api(`/api/news?symbol=${encodeURIComponent(symbol)}`);if(!data.items.length){host.innerHTML=`<div class="empty-news">${data.message||'No hay noticias disponibles para este símbolo.'}</div>`;return}
 host.innerHTML=data.items.map(item=>{const date=item.datetime?new Date(item.datetime*1000).toLocaleString('es-CO',{dateStyle:'medium',timeStyle:'short'}):'',url=safeExternalUrl(item.url),headline=escapeHtml(item.headline),title=url?`<a href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${headline}</a>`:`<span>${headline}</span>`;return `<article class="news-item">${title}<div class="news-meta">${escapeHtml(item.source)} ${date?`· ${date}`:''}</div></article>`}).join('');
 }catch(error){host.innerHTML=`<div class="empty-news">No se pudieron cargar las noticias: ${escapeHtml(error.message)}</div>`}
}
function escapeHtml(value){return String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]))}
function safeExternalUrl(value){try{const url=new URL(value);return url.protocol==='https:'?url.href:null}catch{return null}}
async function searchSymbols(){
 const query=$('#symbolSearch').value.trim();if(!query)return;
 try{const data=await api(`/api/stocks/search?q=${encodeURIComponent(query)}`),host=$('#searchResults');host.innerHTML=data.items.length?data.items.map(item=>`<button class="search-result" data-result-symbol="${escapeHtml(item.symbol)}"><strong>${escapeHtml(item.symbol)}</strong><span>${escapeHtml(item.name)} · ${escapeHtml(item.exchange)}</span></button>`).join(''):'<div class="empty-news">No encontramos coincidencias en el catálogo disponible.</div>';host.hidden=false}catch(error){toast(error.message)}
}
function drawPredictionChart(canvas,lastClose,forecast){
 const ctx=canvas.getContext('2d'),rect=canvas.getBoundingClientRect(),dpr=window.devicePixelRatio||1;canvas.width=Math.max(1,Math.floor(rect.width*dpr));canvas.height=Math.max(1,Math.floor(rect.height*dpr));ctx.setTransform(dpr,0,0,dpr,0,0);
 const values=[lastClose,...forecast.map(x=>x.price),...forecast.map(x=>x.lower),...forecast.map(x=>x.upper)],min=Math.min(...values)*.99,max=Math.max(...values)*1.01,left=44,right=8,top=8,bottom=19,w=rect.width-left-right,h=rect.height-top-bottom;
 const x=i=>left+w*i/Math.max(1,forecast.length),y=v=>top+h*(max-v)/(max-min||1);ctx.clearRect(0,0,rect.width,rect.height);ctx.font='9px DM Sans';ctx.fillStyle='#9aa5b4';ctx.strokeStyle='#edf1f6';
 for(let i=0;i<3;i++){const yy=top+h*i/2;ctx.beginPath();ctx.moveTo(left,yy);ctx.lineTo(rect.width-right,yy);ctx.stroke();ctx.fillText((max-(max-min)*i/2).toFixed(1),2,yy+3)}
 ctx.beginPath();forecast.forEach((point,i)=>{if(i===0)ctx.moveTo(x(i+1),y(point.upper));else ctx.lineTo(x(i+1),y(point.upper))});forecast.slice().reverse().forEach((point,i)=>ctx.lineTo(x(forecast.length-i),y(point.lower)));ctx.closePath();ctx.fillStyle='rgba(76,113,222,.12)';ctx.fill();
 ctx.beginPath();ctx.moveTo(x(0),y(lastClose));forecast.forEach((point,i)=>ctx.lineTo(x(i+1),y(point.price)));ctx.strokeStyle='#416ce8';ctx.lineWidth=2;ctx.stroke();
 ctx.beginPath();ctx.arc(x(forecast.length),y(forecast.at(-1).price),3,0,Math.PI*2);ctx.fillStyle='#416ce8';ctx.fill();ctx.fillStyle='#8f9bad';ctx.fillText('Último cierre',left,rect.height-3);ctx.fillText('Escenario',Math.max(left,rect.width-56),rect.height-3);
}
async function runPrediction(){
 const button=$('#runPrediction'),host=$('#predictionResult');button.disabled=true;button.textContent='Calculando…';host.innerHTML='<div class="loading-row">Entrenando y evaluando el modelo con datos históricos…</div>';
 try{const horizon=$('#horizonSelect').value,data=await api(`/api/predictions/${encodeURIComponent(activeSymbol)}?horizon=${horizon}`),last=data.forecast.at(-1),v=data.validation;
 host.innerHTML=`<div class="prediction-summary"><div><span>Escenario central · ${horizon} sesiones</span><strong>${money(last.price)}</strong></div><div><span>Error MAE de validación</span><strong>${v.mae_return_pct.toFixed(3)}%</strong></div><div><span>Acierto direccional histórico</span><strong>${v.directional_accuracy_pct.toFixed(1)}%</strong></div></div><canvas id="predictionChart" class="prediction-chart" role="img" aria-label="Escenario hipotético de precios y banda de incertidumbre"></canvas><div class="prediction-warning">${escapeHtml(data.uncertainty_note)}<br>${escapeHtml(data.warning)}</div><div class="news-meta">${escapeHtml(data.model)} · ${v.observations} observaciones de validación · MAE baseline: ${v.baseline_mae_return_pct.toFixed(3)}% · ${escapeHtml(data.data_source)}</div>`;
 drawPredictionChart($('#predictionChart'),data.last_close,data.forecast)
 }catch(error){host.innerHTML=`<div class="empty-news">No se pudo ejecutar el experimento: ${escapeHtml(error.message)}</div>`}
 finally{button.disabled=false;button.textContent='Ejecutar modelo'}
}
document.addEventListener('DOMContentLoaded',()=>{
 $('#todayLabel').textContent=new Intl.DateTimeFormat('es-CO',{dateStyle:'full'}).format(new Date());loadOverview();loadStock(activeSymbol);
 $('#searchButton').addEventListener('click',searchSymbols);$('#symbolSearch').addEventListener('keydown',event=>{if(event.key==='Enter')searchSymbols();if(event.key==='Escape')$('#searchResults').hidden=true});
 $('#searchResults').addEventListener('click',event=>{const btn=event.target.closest('[data-result-symbol]');if(btn){$('#searchResults').hidden=true;$('#symbolSearch').value=btn.dataset.resultSymbol;loadStock(btn.dataset.resultSymbol)}});
 document.querySelectorAll('[data-symbol]').forEach(btn=>btn.addEventListener('click',()=>loadStock(btn.dataset.symbol)));
 document.querySelectorAll('[data-range]').forEach(btn=>btn.addEventListener('click',()=>{document.querySelectorAll('[data-range]').forEach(x=>x.classList.remove('selected'));btn.classList.add('selected');chartRange=btn.dataset.range;if(currentStock)drawLineChart($('#priceChart'),visibleBars(currentStock.history))}));
 $('#runPrediction').addEventListener('click',runPrediction);window.addEventListener('resize',()=>{if(currentStock)drawLineChart($('#priceChart'),visibleBars(currentStock.history))});
});

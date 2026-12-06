const state = { lines: JSON.parse(sessionStorage.getItem('voice-billing-cart') || '[]') };
const $ = selector => document.querySelector(selector);
const cart = $('#cart');
const total = $('#grand-total');
const transcript = $('#transcript');
const error = $('#voice-error');
const app = $('.app-shell');

function amount(value) { return Number(value || 0).toFixed(2); }
function save() { sessionStorage.setItem('voice-billing-cart', JSON.stringify(state.lines)); }
function render() {
  const sum = state.lines.reduce((value, line) => value + Number(line.line_total || 0), 0);
  total.textContent = `₹${amount(sum)}`;
  if (!state.lines.length) { cart.innerHTML = '<div class="empty-state"><span>🎙</span><h2>Your bill is empty</h2><p>Speak an item or add one below.</p></div>'; return; }
  cart.innerHTML = state.lines.map((line, index) => `<article class="line-card ${line.confidence < .8 ? 'review' : ''}"><div><h2>${escapeHtml(line.item || 'Check item')}</h2><p>${line.quantity} ${line.unit} × ₹${amount(line.rate)}</p></div><strong class="line-total">₹${amount(line.line_total)}</strong><div class="card-actions"><button data-edit="${index}">Edit</button><button data-remove="${index}">Remove</button></div></article>`).join('');
}
function escapeHtml(value) { const node = document.createElement('span'); node.textContent = value; return node.innerHTML; }
function manualLine(seed = {}) {
  const item = prompt('Item name', seed.item || ''); if (item === null) return;
  const quantity = prompt('Quantity', seed.quantity || '1'); if (quantity === null) return;
  const unit = prompt('Unit (pc, kg, g, l, ml, pkt)', seed.unit || 'pc'); if (unit === null) return;
  const rate = prompt('Line rate / price', seed.rate || ''); if (rate === null) return;
  const numericRate = Number(rate), numericQuantity = Number(quantity);
  if (!item.trim() || !Number.isFinite(numericRate) || !Number.isFinite(numericQuantity)) { alert('Please enter an item, quantity, and valid price.'); return; }
  return { item: item.trim(), quantity: String(numericQuantity), unit, rate: String(numericRate), line_total: String(unit === 'g' ? numericRate : numericQuantity * numericRate), confidence: 1, raw: 'manual' };
}
cart.addEventListener('click', event => { const i = event.target.dataset.edit ?? event.target.dataset.remove; if (i === undefined) return; if (event.target.dataset.remove !== undefined) state.lines.splice(i, 1); else { const line = manualLine(state.lines[i]); if (line) state.lines[i] = line; } save(); render(); });
$('#add-item').addEventListener('click', () => { const line = manualLine(); if (line) { state.lines.push(line); save(); render(); } });
$('#new-bill').addEventListener('click', () => { if (state.lines.length && !confirm('Start a new bill? The current unsaved bill will be cleared.')) return; state.lines = []; save(); render(); });
$('#print').addEventListener('click', () => { app.dataset.paper = $('#settings-form').paper_size.value; window.print(); });
$('#download-pdf').addEventListener('click', async () => { const sum = state.lines.reduce((v, l) => v + Number(l.line_total || 0), 0); const res = await fetch('/api/bill/pdf', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({shop_name:app.dataset.shopName, lines:state.lines, total:amount(sum)}) }); if (!res.ok) return alert('Could not create PDF.'); const url = URL.createObjectURL(await res.blob()); const link = Object.assign(document.createElement('a'), { href:url, download:'bill.pdf' }); link.click(); URL.revokeObjectURL(url); });
$('#settings-form').addEventListener('submit', async event => { event.preventDefault(); const body = Object.fromEntries(new FormData(event.currentTarget)); const res = await fetch('/api/settings', {method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}); alert(res.ok ? 'Settings saved.' : 'Could not save settings.'); });
function setupSpeech() {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) { error.textContent = 'Voice input is not supported here. Use Chrome on Android or add items manually.'; return; }
  const recognition = new Recognition(); recognition.continuous = false; recognition.interimResults = true;
  recognition.onstart = () => { $('#mic').classList.add('listening'); error.textContent = ''; };
  recognition.onend = () => $('#mic').classList.remove('listening');
  recognition.onerror = event => { error.textContent = event.error === 'not-allowed' ? 'Microphone permission was denied. Allow it in browser settings or add an item manually.' : `Voice input error: ${event.error}.`; };
  recognition.onresult = async event => { const result = event.results[event.results.length - 1]; transcript.textContent = result[0].transcript; if (!result.isFinal) return; const response = await fetch('/api/parse',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:result[0].transcript})}); if (!response.ok) { error.textContent = 'Could not understand that item. Please try again or add it manually.'; return; } const data = await response.json(); state.lines.push(...data.lines); save(); render(); };
  $('#mic').addEventListener('click', () => { recognition.lang = document.querySelector('input[name="language"]:checked').value; recognition.start(); });
}
$('#today').textContent = new Intl.DateTimeFormat('en-IN', {dateStyle:'full'}).format(new Date());
render(); setupSpeech(); if ('serviceWorker' in navigator) navigator.serviceWorker.register('/static/sw.js');

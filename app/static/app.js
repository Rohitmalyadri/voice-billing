const state = {
  lines: JSON.parse(sessionStorage.getItem('voice-billing-cart') || '[]'),
  editingIndex: null,
};

const $ = selector => document.querySelector(selector);
const cart = $('#cart');
const total = $('#grand-total');
const printTotal = $('#print-total');
const itemCount = $('#item-count');
const transcript = $('#transcript');
const error = $('#voice-error');
const voiceState = $('#voice-state');
const app = $('.app-shell');

const modal = $('#item-modal');
const modalTitle = $('#modal-title');
const itemForm = $('#item-form');
const itemFormError = $('#item-form-error');
const fieldItem = $('#field-item');
const fieldQty = $('#field-qty');
const fieldUnit = $('#field-unit');
const fieldRate = $('#field-rate');

function amount(value) {
  return Number(value || 0).toFixed(2);
}

function save() {
  sessionStorage.setItem('voice-billing-cart', JSON.stringify(state.lines));
}

function escapeHtml(value) {
  const node = document.createElement('span');
  node.textContent = value;
  return node.innerHTML;
}

function render() {
  const sum = state.lines.reduce((value, line) => value + Number(line.line_total || 0), 0);
  const formatted = `₹${amount(sum)}`;
  total.textContent = formatted;
  if (printTotal) printTotal.textContent = formatted;
  if (itemCount) {
    const count = state.lines.length;
    itemCount.textContent = `${count} ${count === 1 ? 'item' : 'items'}`;
  }
  if (!state.lines.length) {
    cart.innerHTML =
      '<div class="empty-state"><span>🎙</span><h2>Your bill is empty</h2><p>Tap <strong>Speak</strong> or add an item manually below.</p></div>';
    return;
  }
  cart.innerHTML = state.lines
    .map((line, index) => {
      const needsReview = Number(line.confidence) < 0.8;
      const badge = needsReview ? '<span class="review-tag">Check</span>' : '';
      return `<article class="line-card ${needsReview ? 'review' : ''}">
        <div class="line-main">
          <h2>${escapeHtml(line.item || 'Check item')}${badge}</h2>
          <p>${escapeHtml(String(line.quantity))} ${escapeHtml(String(line.unit))} × ₹${amount(line.rate)}</p>
        </div>
        <strong class="line-total">₹${amount(line.line_total)}</strong>
        <div class="card-actions no-print">
          <button type="button" data-edit="${index}">Edit</button>
          <button type="button" class="remove-btn" data-remove="${index}">Remove</button>
        </div>
      </article>`;
    })
    .join('');
}

function openModal(index = null) {
  state.editingIndex = index;
  const seed = index !== null ? state.lines[index] : {};
  modalTitle.textContent = index !== null ? 'Edit item' : 'Add item';
  fieldItem.value = seed.item || '';
  fieldQty.value = seed.quantity || '1';
  fieldUnit.value = seed.unit || 'pc';
  fieldRate.value = seed.rate || '';
  itemFormError.textContent = '';
  modal.hidden = false;
  fieldItem.focus();
}

function closeModal() {
  modal.hidden = true;
  state.editingIndex = null;
  itemFormError.textContent = '';
}

modal.addEventListener('click', event => {
  if (event.target.hasAttribute('data-close-modal')) closeModal();
});

document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && !modal.hidden) closeModal();
});

itemForm.addEventListener('submit', event => {
  event.preventDefault();
  const item = fieldItem.value.trim();
  const numericQuantity = Number(fieldQty.value);
  const unit = fieldUnit.value;
  const numericRate = Number(fieldRate.value);
  if (!item || !Number.isFinite(numericQuantity) || numericQuantity <= 0 || !Number.isFinite(numericRate) || numericRate < 0) {
    itemFormError.textContent = 'Please enter a valid item name, quantity, and price.';
    return;
  }
  const line = {
    item,
    quantity: String(numericQuantity),
    unit,
    rate: String(numericRate),
    line_total: String(unit === 'g' ? numericRate : numericQuantity * numericRate),
    confidence: 1,
    raw: 'manual',
  };
  if (state.editingIndex !== null) state.lines[state.editingIndex] = line;
  else state.lines.push(line);
  save();
  render();
  closeModal();
});

cart.addEventListener('click', event => {
  const button = event.target.closest('button');
  if (!button) return;
  if (button.dataset.remove !== undefined) {
    state.lines.splice(Number(button.dataset.remove), 1);
    save();
    render();
    return;
  }
  if (button.dataset.edit !== undefined) {
    openModal(Number(button.dataset.edit));
  }
});

$('#add-item').addEventListener('click', () => openModal(null));

$('#new-bill').addEventListener('click', () => {
  if (state.lines.length && !confirm('Start a new bill? The current unsaved bill will be cleared.')) return;
  state.lines = [];
  save();
  render();
});

$('#print').addEventListener('click', () => {
  window.print();
});

$('#download-pdf').addEventListener('click', async () => {
  const sum = state.lines.reduce((v, l) => v + Number(l.line_total || 0), 0);
  const res = await fetch('/api/bill/pdf', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      shop_name: app.dataset.shopName,
      lines: state.lines,
      total: amount(sum),
    }),
  });
  if (!res.ok) return alert('Could not create PDF.');
  const url = URL.createObjectURL(await res.blob());
  const link = Object.assign(document.createElement('a'), { href: url, download: 'bill.pdf' });
  link.click();
  URL.revokeObjectURL(url);
});

function setListening(active) {
  const mic = $('#mic');
  mic.classList.toggle('listening', active);
  mic.querySelector('.mic-label').textContent = active ? 'Listening' : 'Speak';
  if (voiceState) {
    voiceState.textContent = active ? 'Listening...' : 'Ready';
    voiceState.classList.toggle('is-listening', active);
  }
}

function setupSpeech() {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) {
    error.textContent = 'Voice input is not supported in this browser. Use Chrome on Android or add items manually.';
    $('#mic').disabled = true;
    return;
  }
  const recognition = new Recognition();
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.onstart = () => {
    setListening(true);
    error.textContent = '';
  };
  recognition.onend = () => setListening(false);
  recognition.onerror = event => {
    setListening(false);
    error.textContent =
      event.error === 'not-allowed'
        ? 'Microphone permission was denied. Allow it in browser settings or add an item manually.'
        : `Voice input error: ${event.error}.`;
  };
  recognition.onresult = async event => {
    const result = event.results[event.results.length - 1];
    transcript.textContent = result[0].transcript;
    if (!result.isFinal) return;
    const response = await fetch('/api/parse', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: result[0].transcript }),
    });
    if (!response.ok) {
      error.textContent = 'Could not understand that item. Please try again or add it manually.';
      return;
    }
    const data = await response.json();
    state.lines.push(...data.lines);
    save();
    render();
  };
  $('#mic').addEventListener('click', () => {
    recognition.lang = document.querySelector('input[name="language"]:checked').value;
    recognition.start();
  });
}

$('#today').textContent = new Intl.DateTimeFormat('en-IN', { dateStyle: 'full' }).format(new Date());
render();
setupSpeech();
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/static/sw.js');

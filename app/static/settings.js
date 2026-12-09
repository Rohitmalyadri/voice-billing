const $ = selector => document.querySelector(selector);

function setStatus(element, message, isError = false) {
  element.textContent = message;
  element.className = `form-status ${isError ? 'is-error' : 'is-success'}`;
}

$('#settings-form').addEventListener('submit', async event => {
  event.preventDefault();
  const status = $('#settings-status');
  const form = event.currentTarget;
  const body = Object.fromEntries(new FormData(form));
  setStatus(status, 'Saving settings...');

  try {
    const res = await fetch('/api/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      setStatus(status, err.detail || 'Could not save settings.', true);
      return;
    }
    const title = document.querySelector('.topbar h1');
    if (title && body.shop_name) title.textContent = body.shop_name;
    setStatus(status, 'Shop settings saved.');
  } catch {
    setStatus(status, 'Network error while saving settings.', true);
  }
});

$('#pin-form').addEventListener('submit', async event => {
  event.preventDefault();
  const status = $('#pin-status');
  const form = event.currentTarget;
  const body = Object.fromEntries(new FormData(form));

  if (body.new_pin !== body.confirm_pin) {
    setStatus(status, 'New PIN and confirmation PIN do not match.', true);
    return;
  }

  setStatus(status, 'Updating PIN...');
  try {
    const res = await fetch('/api/settings/pin', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      setStatus(status, data.detail || 'Could not update PIN.', true);
      return;
    }
    form.reset();
    setStatus(status, data.message || 'PIN updated successfully.');
  } catch {
    setStatus(status, 'Network error while updating PIN.', true);
  }
});

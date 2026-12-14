document.querySelectorAll('input.patient-date[type="date"]').forEach(picker => {
  if (picker.type !== 'date' || !picker.showPicker) return;

  // Django accepts day/month/year. Only the visible field is submitted.
  const field = picker.cloneNode();
  field.type = 'text';
  field.placeholder = 'D/MM/AAAA';
  field.style.paddingRight = '40px';
  const wrapper = document.createElement('div');
  wrapper.style.position = 'relative';
  const button = document.createElement('button');
  button.type = 'button';
  button.setAttribute('aria-label', 'Abrir calendario de ' + picker.labels[0].textContent.replace('*', '').trim());
  button.style.cssText = 'position:absolute;right:0;top:0;height:100%;width:38px;display:grid;place-items:center;background:transparent;border:0;color:inherit';
  button.innerHTML = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 2v6m10-6v6M3 11h18"/></svg>';

  picker.before(wrapper);
  picker.removeAttribute('id');
  picker.removeAttribute('name');
  picker.required = false;
  picker.tabIndex = -1;
  picker.style.cssText = 'position:absolute;inset:0;opacity:0;pointer-events:none';
  wrapper.append(field, picker, button);

  function showSelection() {
    const [year, month, day] = picker.value.split('-');
    field.value = picker.value ? Number(day) + '/' + month + '/' + year : '';
  }

  button.addEventListener('click', () => {
    const parts = field.value.trim().match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
    picker.value = parts
      ? [parts[3], parts[2].padStart(2, '0'), parts[1].padStart(2, '0')].join('-')
      : '';
    picker.showPicker();
  });
  picker.addEventListener('input', showSelection);
  picker.addEventListener('change', showSelection);
  showSelection();
  field.defaultValue = field.value;
});

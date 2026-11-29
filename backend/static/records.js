const active = Array.from(document.querySelectorAll('.sidebar nav a')).find(a => a.pathname === location.pathname);
active?.setAttribute('aria-current', 'page');

document.querySelectorAll('form[data-confirm]').forEach(form => {
  form.addEventListener('submit', event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});
document.querySelector('[data-print]')?.addEventListener('click', () => window.print());

const studentFields = document.querySelector('[data-student-fields]');
const role = document.querySelector('select[name=role]');
if (studentFields && role) {
  const update = () => {
    studentFields.hidden = role.value !== 'student';
    studentFields.disabled = studentFields.hidden;
  };
  update();
  role.addEventListener('change', update);
}
const password = document.querySelector('.login-card input[type=password]');
if (password) {
  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = 'btn btn-sm btn-outline-secondary mt-2';
  toggle.textContent = 'Show password';
  toggle.addEventListener('click', () => {
    password.type = password.type === 'password' ? 'text' : 'password';
    toggle.textContent = password.type === 'password' ? 'Show password' : 'Hide password';
  });
  password.after(toggle);
}

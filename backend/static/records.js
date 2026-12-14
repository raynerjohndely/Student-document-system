const active = Array.from(document.querySelectorAll('.sidebar nav a')).find(a => a.pathname === location.pathname);
active?.setAttribute('aria-current', 'page');

const workflowDialog = document.querySelector('[data-workflow-dialog]');
const workflowMessages = {
  'start-verification': 'Move this request to Under Verification.',
  approve: 'Move this request to For Processing and notify the student.',
  reject: 'Close this request and share the rejection reason with the student.',
  ready: 'Notify the student that the document is ready and share the release instructions.',
  release: 'Record the release and notify the student. This closes the request.',
};
let pendingWorkflow;
let confirmedForm;

document.querySelectorAll('form[data-workflow-label]').forEach(form => {
  form.addEventListener('submit', event => {
    if (form === confirmedForm) return;
    const label = form.dataset.workflowLabel;
    if (!workflowDialog?.showModal) {
      if (!window.confirm(`${label}?`)) event.preventDefault();
      return;
    }

    event.preventDefault();
    if (pendingWorkflow) return;

    const action = form.dataset.workflowAction;
    const number = workflowDialog.dataset.requestNumber;
    const assignee = form.querySelector('select[name="personnel"]')?.selectedOptions[0]?.textContent.trim();
    const message = action === 'assign'
      ? `Assign this request to ${assignee || 'the selected records personnel'} and notify them.`
      : workflowMessages[action];
    workflowDialog.querySelector('h2').textContent = `${label}?`;
    workflowDialog.querySelector('p').textContent = [number && `Request ${number}.`, message].filter(Boolean).join(' ');
    workflowDialog.querySelector('[data-workflow-confirm]').textContent = label;
    workflowDialog.classList.toggle('workflow-dialog-danger', action === 'reject');
    workflowDialog.returnValue = '';
    pendingWorkflow = { form, submitter: event.submitter };
    workflowDialog.showModal();
  });
});

workflowDialog?.addEventListener('close', () => {
  const pending = pendingWorkflow;
  pendingWorkflow = null;
  if (!pending || workflowDialog.returnValue !== 'confirm') return;

  confirmedForm = pending.form;
  try {
    pending.form.requestSubmit(pending.submitter || undefined);
  } finally {
    confirmedForm = null;
  }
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

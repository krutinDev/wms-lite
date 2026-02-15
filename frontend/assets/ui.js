function escapeHtml(s) {
  return String(s)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function iconForAlert(type) {
  switch (type) {
    case 'success': return 'bi-check-circle';
    case 'warning': return 'bi-exclamation-triangle';
    case 'info': return 'bi-info-circle';
    default: return 'bi-x-circle';
  }
}

function showAlert(containerId, message, type = "danger") {
  const el = document.getElementById(containerId);
  if (!el) return;

  const safeMsg = escapeHtml(message);
  const icon = iconForAlert(type);

  el.innerHTML = `
    <div class="alert alert-${type} d-flex align-items-start gap-2" role="alert">
      <i class="bi ${icon} fs-5"></i>
      <div class="flex-grow-1">${safeMsg}</div>
      <button type="button" class="btn-close" aria-label="Close" onclick="this.closest('.alert')?.remove()"></button>
    </div>
  `;
}

function clearAlert(containerId) {
  const el = document.getElementById(containerId);
  if (el) el.innerHTML = "";
}

function roleToLabel(role) {
  switch (role) {
    case 'ADMIN': return 'ADMIN';
    case 'MANAGER': return 'MANAGER';
    case 'STOREKEEPER': return 'STOREKEEPER';
    default: return role || 'USER';
  }
}

function setUserInfo() {
  const user = getUser();
  const el = document.getElementById("userInfo");
  if (!el || !user) return;
  
  el.innerHTML = `
    <span class="wms-user-pill">
      <i class="bi bi-person-circle"></i>
      ${escapeHtml(user.email)}
    </span>
    <span class="badge wms-role-badge ms-2">${escapeHtml(roleToLabel(user.role))}</span>
  `;
}

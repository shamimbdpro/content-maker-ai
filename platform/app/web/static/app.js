async function logout() {
  await fetch('/api/auth/logout', { method: 'POST' });
  location.href = '/';
}

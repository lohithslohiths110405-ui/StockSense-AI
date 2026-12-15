import api from './api'

export async function requestPasswordReset(email) {
  return api.post('/auth/forgot-password', { email })
}

export async function resetPassword({ token, new_password }) {
  return api.post('/auth/reset-password', { token, new_password })
}

// auth.js
// Store per la gestione dell'autenticazione
// Utilizza defineStore per creare lo store
// Utilizza ref per creare le variabili reactive
// Utilizza router per navigare tra le pagine
// Utilizza api per effettuare le richieste all'API

import { defineStore } from 'pinia'
import { ref } from 'vue'
import router from '../router'
import api from '../api/api'

export const useAuthStore = defineStore('auth', () => {

let refreshIntervalId = null
let lastActivity = Date.now()

const activityEvents = ['click', 'mousemove', 'keydown']

function recordActivity() {
  lastActivity = Date.now()
}

function startTokenRefresh(intervalMinutes = 5) {
  if (refreshIntervalId !== null) return // già avviato

  recordActivity()
  activityEvents.forEach(event => window.addEventListener(event, recordActivity))
  refreshIntervalId = setInterval(async () => {
    const minutesSinceLastActivity = (Date.now() - lastActivity) / 1000 / 60
    if (!isAuthenticated.value || minutesSinceLastActivity > 10) return

    try {
      await api.refresh()
  } catch (err) {
    // Token refresh failed, logout user
    logout()
    }
  }, intervalMinutes * 60 * 1000)
}

function stopTokenRefresh() {
  if (refreshIntervalId !== null) {
    clearInterval(refreshIntervalId)
    refreshIntervalId = null
    activityEvents.forEach(event => window.removeEventListener(event, recordActivity))
  }
}


  const user = ref(null)
  const isAuthenticated = ref(false)
  const mfaPending = ref(false)

async function login(email, password, rememberMe = false) {
  try {
    const data = await api.login(email, password, rememberMe)
    if (data?.mfa_required && data?.mfa_token) {
      mfaPending.value = true
      sessionStorage.setItem('mfa_token', data.mfa_token)
      return { mfaRequired: true }
    }
    if (data?.mfa_setup_required && data?.mfa_setup_token) {
      sessionStorage.setItem('mfa_setup_token', data.mfa_setup_token)
      return { mfaSetupRequired: true }
    }
    if (!await fetchUser()) throw new Error('Could not verify the sign-in session')
    mfaPending.value = false
    startTokenRefresh()
    return { mfaRequired: false }
  } catch (error) {
    const body = error.response?.data
    if (body?.mfa_setup_required && body?.mfa_setup_token) {
      sessionStorage.setItem('mfa_setup_token', body.mfa_setup_token)
      return { mfaSetupRequired: true }
    }
    throw error
  }
}

async function verifyMfa(mfaToken, code) {
  await api.verifyMfa(mfaToken, code)
  mfaPending.value = false
  if (!await fetchUser()) throw new Error('Could not verify the sign-in session')
  startTokenRefresh()
}

  async function fetchUser(suppressLogout = false) {
    try {
      const response = await api.getCurrentUser()
      user.value = response.data
      isAuthenticated.value = true
      return true
    } catch (error) {
      user.value = null
      isAuthenticated.value = false
      // Only logout if suppressLogout is false
      // This is useful for SSO where we have a valid token but fetchUser might fail temporarily
      if (!suppressLogout) {
        await logout()
      }
      return false
    }
  }

async function logout(redirect = true) {
  try {
    await api.logout()
  } catch (e) {
    // anche se fallisce, prosegui col logout locale
  }
  // Clear all authentication data
  user.value = null
  isAuthenticated.value = false
  mfaPending.value = false
  sessionStorage.removeItem('mfa_token')
  sessionStorage.removeItem('mfa_setup_token')
  stopTokenRefresh()

  // Only force the login screen from protected routes. Public pages
  // (landing, login) must stay reachable for anonymous visitors.
  if (redirect && router.currentRoute.value.meta?.requiresAuth) {
    router.push('/login')
  }
}
  return {
    user,
    isAuthenticated,
    mfaPending,
    login,
    verifyMfa,
    logout,
    fetchUser,
    startTokenRefresh,
    stopTokenRefresh
  }
})

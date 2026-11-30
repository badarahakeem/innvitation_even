<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, resetCsrf } from '../api'
import { setUser } from '../auth'

const router = useRouter()
const route = useRoute()
const email = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    const u = await api('/auth/login/', { method: 'POST', body: { email: email.value, password: password.value } })
    resetCsrf() // la session change => nouveau jeton CSRF
    setUser(u)
    const next = typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : '/'
    router.push(next)
  } catch (e) {
    error.value = e.status === 429 ? 'Trop de tentatives, patientez une minute.' : e.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <form class="card narrow" @submit.prevent="submit">
    <h1>🎟️ Invitations</h1>
    <p class="subtitle">Connectez-vous pour gérer les invités.</p>
    <label>E-mail<input v-model="email" type="email" autocomplete="username" required autofocus /></label>
    <label>Mot de passe<input v-model="password" type="password" autocomplete="current-password" required /></label>
    <p v-if="error" class="error">{{ error }}</p>
    <button class="primary" :disabled="busy">{{ busy ? 'Connexion…' : 'Se connecter' }}</button>
  </form>
</template>

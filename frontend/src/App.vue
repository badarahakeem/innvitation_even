<script setup>
import { useRoute, useRouter } from 'vue-router'
import { api, resetCsrf } from './api'
import { setUser } from './auth'

const route = useRoute()
const router = useRouter()

async function logout() {
  await api('/auth/logout/', { method: 'POST' }).catch(() => {})
  resetCsrf()
  setUser(null)
  router.push('/login')
}
</script>

<template>
  <header v-if="route.path !== '/login'" class="topbar">
    <span class="brand">🎟️ Invitations</span>
    <nav>
            <button class="link" @click="logout">Déconnexion</button>
    </nav>
  </header>
  <main><RouterView /></main>
</template>

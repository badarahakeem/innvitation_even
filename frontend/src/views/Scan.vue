<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import QrScanner from 'qr-scanner'
import { api } from '../api'

const video = ref(null)
const result = ref(null) // { result, guest, detail, checked_in_at }
const camError = ref('')
const manual = ref('')
let scanner = null
let busy = false

async function check(code) {
  if (busy) return
  busy = true
  scanner?.pause()
  try {
    result.value = await api('/checkin/', { method: 'POST', body: { code } })
  } catch (e) {
    result.value = { result: 'error', detail: e.message }
  }
  if (navigator.vibrate) navigator.vibrate(result.value.result === 'valid' ? 80 : [120, 60, 120])
}

function next() {
  result.value = null
  busy = false
  scanner?.start().catch(() => {})
}

async function submitManual() {
  if (manual.value.trim()) { await check(manual.value.trim()); manual.value = '' }
}

onMounted(async () => {
  try {
    scanner = new QrScanner(video.value, (r) => check(r.data), {
      preferredCamera: 'environment',
      highlightScanRegion: true,
      maxScansPerSecond: 8,
    })
    await scanner.start()
  } catch (e) {
    camError.value = 'Caméra indisponible (HTTPS et autorisation requises). Saisie manuelle possible ci-dessous.'
  }
})
onBeforeUnmount(() => { scanner?.stop(); scanner?.destroy() })

const titles = {
  valid: '✅ Entrée validée',
  already_used: '⚠️ Déjà utilisé',
  invalid: '❌ QR code invalide',
  error: '❌ Erreur',
}
const fmt = (d) => new Date(d).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' })
</script>

<template>
  <div class="scan">
    <div class="viewfinder"><video ref="video" playsinline muted></video></div>
    <p v-if="camError" class="error">{{ camError }}</p>

    <form class="manual" @submit.prevent="submitManual">
      <input v-model="manual" placeholder="Code (saisie manuelle)" autocomplete="off" />
      <button class="primary">Vérifier</button>
    </form>

    <div v-if="result" :class="['overlay', result.result]" @click="next">
      <h1>{{ titles[result.result] }}</h1>
      <template v-if="result.guest">
        <p class="big">{{ result.guest.name }}</p>
        <p v-if="result.guest.organization">{{ result.guest.organization }}</p>
        <p v-if="result.checked_in_at">Premier passage : {{ fmt(result.checked_in_at) }}</p>
      </template>
      <p v-if="result.detail">{{ result.detail }}</p>
      <button class="primary light">Scanner le suivant</button>
    </div>
  </div>
</template>

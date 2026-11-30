<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { getUser } from '../auth'

const canManage = !!getUser()?.can_manage

const empty = () => ({ first_name: '', last_name: '', phone: '', email: '', organization: '' })
const form = reactive(empty())
const list = ref([])
const stats = ref({ total: 0, sent: 0, failed: 0, checked_in: 0 })
const q = ref('')
const error = ref('')
const toast = ref(null)
const firstInput = ref(null)
let toastTimer
function notify(text, kind = 'ok') {
  toast.value = { text, kind }
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (toast.value = null), 4000)
}
const busy = ref(false)

async function load() {
  const d = await api('/invitations/?q=' + encodeURIComponent(q.value))
  list.value = d.results
  stats.value = d.stats
}

async function submit() {
  error.value = ''; busy.value = true
  try {
    const inv = await api('/invitations/', { method: 'POST', body: { ...form } })
    Object.assign(form, empty())
    inv.email_status === 'sent'
      ? notify(`✓ Invitation envoyée à ${inv.email}`)
      : notify(`Invité créé, mais l'e-mail a échoué : utilisez « Renvoyer ».`, 'bad')
    await load()
    firstInput.value?.focus()
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

async function resend(inv) {
  error.value = ''
  try {
    const r = await api(`/invitations/${inv.id}/resend/`, { method: 'POST' })
    r.email_status === 'sent' ? notify(`✓ E-mail renvoyé à ${r.email}`) : notify("Échec de l'envoi.", 'bad')
    await load()
  } catch (e) { notify(e.message, 'bad') }
}

async function remove(inv) {
  if (!confirm(`Supprimer l'invitation de ${inv.first_name} ${inv.last_name} ? Son QR code deviendra invalide.`)) return
  await api(`/invitations/${inv.id}/`, { method: 'DELETE' })
  await load()
}

const fmt = (d) => new Date(d).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' })
const statusLabel = { sent: 'Envoyé', failed: 'Échec', pending: 'En attente' }

onMounted(load)
</script>

<template>
  <section class="stats">
    <div class="stat main"><b>{{ stats.total }}</b><span>invités</span></div>
    <div class="stat"><b>{{ stats.sent }}</b><span>e-mails envoyés</span></div>
    <div class="stat bad"><b>{{ stats.failed }}</b><span>échecs d'envoi</span></div>
    <div class="stat ok"><b>{{ stats.checked_in }}</b><span>déjà entrés</span></div>
  </section>

  <form v-if="canManage" class="card" @submit.prevent="submit">
    <h2>Nouvel invité</h2>
    <div class="grid">
      <label>Prénom<input ref="firstInput" v-model="form.first_name" maxlength="100" required autocomplete="off" /></label>
      <label>Nom<input v-model="form.last_name" maxlength="100" required /></label>
      <label>Téléphone<input v-model="form.phone" type="tel" maxlength="30" required placeholder="+33 6 12 34 56 78" /></label>
      <label>E-mail<input v-model="form.email" type="email" maxlength="254" required /></label>
      <label class="full">Organisation <small>(optionnel)</small><input v-model="form.organization" maxlength="150" /></label>
    </div>
    <p v-if="error" class="error">{{ error }}</p>
    <button class="primary" :disabled="busy">{{ busy ? 'Envoi…' : 'Inviter et envoyer le QR code' }}</button>
  </form>

  <section class="card">
    <div class="row">
      <h2>Invités</h2>
      <input v-model="q" class="search" type="search" placeholder="Rechercher…" @input="load" />
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Nom</th><th>Contact</th><th>Organisation</th><th>E-mail</th><th>Entrée</th><th v-if="canManage"></th></tr></thead>
        <tbody>
          <tr v-for="i in list" :key="i.id">
            <td>{{ i.first_name }} {{ i.last_name }}</td>
            <td>{{ i.email }}<br /><small>{{ i.phone }}</small></td>
            <td>{{ i.organization || '—' }}</td>
            <td><span :class="['badge', i.email_status]">{{ statusLabel[i.email_status] }}</span></td>
            <td><span v-if="i.checked_in_at" class="badge sent">{{ fmt(i.checked_in_at) }}</span><span v-else>—</span></td>
            <td v-if="canManage" class="actions">
              <button class="link" @click="resend(i)">Renvoyer</button>
              <button class="link danger" @click="remove(i)">Suppr.</button>
            </td>
          </tr>
          <tr v-if="!list.length"><td colspan="6" class="empty">{{ canManage ? 'Aucun invité pour le moment : ajoutez-en un ci-dessus.' : 'Aucun invité pour le moment.' }}</td></tr>
        </tbody>
      </table>
    </div>
  </section>
  <div v-if="toast" :class="['toast', toast.kind]" role="status">{{ toast.text }}</div>
</template>

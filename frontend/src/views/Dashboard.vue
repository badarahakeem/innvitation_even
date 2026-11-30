<script setup>
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { getUser } from '../auth'

const canManage = !!getUser()?.can_manage

const empty = () => ({ first_name: '', last_name: '', phone: '', email: '', organization: '' })
const form = reactive(empty())
const events = ref([])
const eventId = ref(null)
const showEventForm = ref(false)
const showInviteForm = ref(false)
const eventForm = reactive({ name: '', date: '', location: '' })
const eventBusy = ref(false)
const eventError = ref('')
const current = () => events.value.find((e) => e.id === eventId.value)
const list = ref([])
const stats = ref({ total: 0, sent: 0, failed: 0, checked_in: 0 })
const q = ref('')
const error = ref('')
const toast = ref(null)
let toastTimer
function notify(text, kind = 'ok') {
  toast.value = { text, kind }
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (toast.value = null), 4000)
}
const busy = ref(false)

async function loadEvents(selectId) {
  events.value = await api('/events/')
  eventId.value = selectId ?? eventId.value ?? events.value[0]?.id ?? null
  if (!events.value.some((e) => e.id === eventId.value)) eventId.value = events.value[0]?.id ?? null
  await load()
}

async function load() {
  if (!eventId.value) { list.value = []; stats.value = { total: 0, sent: 0, failed: 0, checked_in: 0 }; return }
  const d = await api(`/invitations/?event=${eventId.value}&q=` + encodeURIComponent(q.value))
  list.value = d.results
  stats.value = d.stats
}

async function createEvent() {
  eventError.value = ''; eventBusy.value = true
  try {
    const ev = await api('/events/', { method: 'POST', body: { ...eventForm } })
    Object.assign(eventForm, { name: '', date: '', location: '' })
    showEventForm.value = false
    notify(`✓ Événement « ${ev.name} » créé`)
    await loadEvents(ev.id)
  } catch (e) {
    eventError.value = e.message
  } finally {
    eventBusy.value = false
  }
}

function openInvite() {
  error.value = ''
  showInviteForm.value = true
}

async function submit() {
  error.value = ''; busy.value = true
  try {
    const inv = await api('/invitations/', { method: 'POST', body: { ...form, event: eventId.value } })
    Object.assign(form, empty())
    inv.email_status === 'sent'
      ? notify(`✓ Invitation envoyée à ${inv.email}`)
      : notify(`Invité créé, mais l'e-mail a échoué : utilisez « Renvoyer ».`, 'bad')
    showInviteForm.value = false
    await loadEvents(eventId.value)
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

const onKey = (e) => { if (e.key === 'Escape') { showEventForm.value = false; showInviteForm.value = false } }
onMounted(() => { loadEvents(); window.addEventListener('keydown', onKey) })
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <section class="card event-bar">
    <div class="event-pick">
      <label v-if="events.length">Événement
        <select v-model="eventId" @change="load">
          <option v-for="e in events" :key="e.id" :value="e.id">{{ e.name }}</option>
        </select>
      </label>
      <p v-else class="subtitle grow">{{ canManage ? 'Aucun événement : créez le premier pour commencer.' : 'Aucun événement pour le moment.' }}</p>
      <button v-if="canManage" class="primary small" @click="showEventForm = true">+ Créer un événement</button>
    </div>
    <p v-if="current()" class="event-meta">📅 {{ current().date }} · 📍 {{ current().location }}</p>
  </section>

  <div v-if="showEventForm" class="modal-backdrop" @click.self="showEventForm = false">
    <form class="modal" role="dialog" aria-modal="true" aria-labelledby="ev-title" @submit.prevent="createEvent">
      <h2 id="ev-title">Nouvel événement</h2>
      <label>Nom<input v-model="eventForm.name" maxlength="150" required autofocus placeholder="Soirée de gala" /></label>
      <label>Date et heure<input v-model="eventForm.date" maxlength="150" required placeholder="Samedi 20 décembre 2026, 19h00" /></label>
      <label>Lieu<input v-model="eventForm.location" maxlength="250" required placeholder="Salle des fêtes, 1 rue Exemple" /></label>
      <p v-if="eventError" class="error">{{ eventError }}</p>
      <div class="modal-actions">
        <button type="button" class="secondary" @click="showEventForm = false">Annuler</button>
        <button class="primary" :disabled="eventBusy">{{ eventBusy ? 'Création…' : 'Créer l\'événement' }}</button>
      </div>
    </form>
  </div>

  <template v-if="eventId">
  <section class="stats">
    <div class="stat main"><b>{{ stats.total }}</b><span>invités</span></div>
    <div class="stat"><b>{{ stats.sent }}</b><span>e-mails envoyés</span></div>
    <div class="stat bad"><b>{{ stats.failed }}</b><span>échecs d'envoi</span></div>
    <div class="stat ok"><b>{{ stats.checked_in }}</b><span>déjà entrés</span></div>
  </section>

  <div v-if="showInviteForm" class="modal-backdrop" @click.self="showInviteForm = false">
    <form class="modal" role="dialog" aria-modal="true" aria-labelledby="inv-title" @submit.prevent="submit">
      <h2 id="inv-title">Nouvel invité</h2>
      <p v-if="current()" class="subtitle">Pour : {{ current().name }}</p>
      <div class="grid">
        <label>Prénom<input v-model="form.first_name" maxlength="100" required autofocus autocomplete="off" /></label>
        <label>Nom<input v-model="form.last_name" maxlength="100" required /></label>
        <label>Téléphone<input v-model="form.phone" type="tel" maxlength="30" required placeholder="+33 6 12 34 56 78" /></label>
        <label>E-mail<input v-model="form.email" type="email" maxlength="254" required /></label>
        <label class="full">Organisation <small>(optionnel)</small><input v-model="form.organization" maxlength="150" /></label>
      </div>
      <p v-if="error" class="error">{{ error }}</p>
      <div class="modal-actions">
        <button type="button" class="secondary" @click="showInviteForm = false">Annuler</button>
        <button class="primary" :disabled="busy">{{ busy ? 'Envoi…' : 'Inviter et envoyer le QR code' }}</button>
      </div>
    </form>
  </div>

  <section class="card">
    <div class="row">
      <h2 class="list-title">Invités <span class="count">{{ stats.total }}</span></h2>
      <div class="row-actions">
        <input v-model="q" class="search" type="search" placeholder="Rechercher…" @input="load" />
        <button v-if="canManage" class="primary small" @click="openInvite">+ Inviter quelqu'un</button>
      </div>
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Nom</th><th>Contact</th><th>Organisation</th><th>Envoi</th><th>Entrée</th><th v-if="canManage"></th></tr></thead>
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
  </template>

  <div v-if="toast" :class="['toast', toast.kind]" role="status">{{ toast.text }}</div>
</template>

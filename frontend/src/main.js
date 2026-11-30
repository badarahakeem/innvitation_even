import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import { api } from './api'
import { getUser, setUser } from './auth'
import Login from './views/Login.vue'
import Dashboard from './views/Dashboard.vue'
import Scan from './views/Scan.vue'
import './style.css'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Dashboard, meta: { auth: true } },
    { path: '/scan', component: Scan, meta: { auth: true } },
    { path: '/login', component: Login },
    { path: '/:rest(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  if (getUser() === undefined) {
    try { setUser(await api('/auth/me/')) } catch { setUser(null) }
  }
  if (to.meta.auth && !getUser()) return { path: '/login', query: { next: to.fullPath } }
  if (to.path === '/login' && getUser()) return '/'
})
createApp(App).use(router).mount('#app')

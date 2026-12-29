import { onActivated, onDeactivated, reactive, watch } from 'vue'
import axios from 'axios'

export const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

// Only invalidate dependent views. The editor updates its own data after saving.
export const PAGE_TTL = 5 * 60 * 1000
const revisions = reactive({ market: 0, review: 0, materials: 0, knowledge: 0, chat: 0 })

export function usePageRefresh(page, reload) {
  let seen = revisions[page]
  let active = false
  let loaded = Date.now()
  function sync() {
    if (!active || (seen === revisions[page] && Date.now() - loaded < PAGE_TTL)) return
    loaded = Date.now()
    seen = revisions[page]
    reload()
  }
  onActivated(() => { active = true; sync() })
  onDeactivated(() => { active = false })
  watch(() => revisions[page], sync, { flush: 'post' })
}

api.interceptors.response.use(response => {
  const { method, url, data } = response.config
  if (method === 'post' && /^\/materials\/(generate|\d+\/submit)$/.test(url)) revisions.review++
  if (method === 'post' && /^\/reviews\/\d+\/actions$/.test(url)) {
    revisions.materials++
    const action = typeof data === 'string' ? JSON.parse(data).action : data?.action
    if (action === 'approve') {
      revisions.knowledge++
      revisions.chat++
    }
  }
  if (['post', 'patch', 'delete'].includes(method) && /^\/knowledge\/(imports|categories|documents\/)/.test(url)) {
    revisions.chat++
  }
  if (response.config.method === 'post' && /\/(actions|submit)$/.test(response.config.url)) {
    window.dispatchEvent(new Event('notifications-changed'))
  }
  return response
})

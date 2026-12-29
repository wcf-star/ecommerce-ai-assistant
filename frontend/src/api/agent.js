import { api } from './client'

const storageKey = 'qa.browser.key'
function identity() {
  let key = localStorage.getItem(storageKey)
  if (!key) {
    key = Array.from(crypto.getRandomValues(new Uint8Array(32)), b => b.toString(16).padStart(2, '0')).join('')
    localStorage.setItem(storageKey, key)
  }
  return key
}
const options = () => ({ headers: { 'X-Chat-Key': identity() } })
export const notificationsApi = () => api.get('/notifications', options())
export const sessionsApi = () => api.get('/chat/sessions', options())
export const messagesApi = id => api.get('/chat/sessions/' + id + '/messages', options())
export const createApi = productId => api.post('/chat/sessions', {}, { ...options(), params: { product_id: productId } })
export const feedbackApi = (id, data) => api.post('/chat/sessions/' + id + '/feedback', data, options())

export function ask(id, text, resume, onEvent) {
  return new Promise((resolve, reject) => {
    const key = identity()
    const url = new URL('/api/v1/chat/ws', location.href)
    url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const socket = new WebSocket(url)
    socket.onopen = () => socket.send(JSON.stringify({ id, text, resume, key }))
    socket.onmessage = ({ data }) => {
      const event = JSON.parse(data)
      if (event.type === 'done') {
        window.dispatchEvent(new Event('notifications-changed'))
        resolve(event.message)
      }
      else if (event.type === 'error') reject(new Error(event.text))
      else onEvent(event)
    }
    socket.onclose = () => reject(new Error('连接已断开，请刷新会话记录'))
  })
}

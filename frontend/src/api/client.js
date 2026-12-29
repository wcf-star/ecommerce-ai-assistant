import axios from 'axios'

export const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

api.interceptors.response.use(response => {
  if (response.config.method === 'post' && /\/(actions|submit)$/.test(response.config.url)) {
    window.dispatchEvent(new Event('notifications-changed'))
  }
  return response
})

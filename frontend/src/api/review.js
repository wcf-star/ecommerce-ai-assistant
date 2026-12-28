import { api } from './client'

export async function fetchReviewItems() {
  return (await api.get('/reviews')).data
}

export async function fetchDetails(id) {
  return (await api.get(`/reviews/${id}`)).data
}

export async function act(item, payload) {
  return (await api.post(`/reviews/${item.id}/actions`, {
    revision: item.revision, ...payload,
  })).data
}

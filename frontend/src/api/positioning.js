import { api } from './client'

export async function generateProductMaterials(payload) {
  const { data } = await api.post('/materials/generate', payload, { timeout: 270000 })
  return data
}

export async function fetchPositioningHistory(params) {
  const { data } = await api.get('/materials/history', { params })
  return data
}

export async function fetchGeneratedMaterials(draftId, signal) {
  const { data } = await api.get(`/materials/${draftId}`, { signal })
  if (data?.id !== draftId) throw new Error('返回的资料与所选记录不一致，请刷新后重试')
  return data
}

export async function submitMaterialForReview(draftId, actor) {
  const { data } = await api.post(`/materials/${draftId}/submit`, { actor })
  return data
}

export async function parseAttachment(file) {
  if (file.text && typeof file.text === 'string') return file
  const form = new FormData()
  form.append('file', file.raw)
  return (await api.post('/materials/parse', form)).data
}

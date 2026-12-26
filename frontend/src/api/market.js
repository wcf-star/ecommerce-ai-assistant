import { api } from './client'

export async function fetchMarketAnalysis(category) {
  const { data } = await api.get('/market/analysis', { params: { category } })
  return data
}

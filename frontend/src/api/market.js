import { api } from './client'

const mockStrategy = {
  opportunityRank: 'TOP1',
  opportunityTitle: '轻量化开放式耳机',
  priority: '高优先级',
  opportunitySummary: '用户关注度高，竞品体验仍有提升空间',
  recommendedPriceRange: '60 – 100 元',
  priceBasis: '基于当前市场数据的初步建议',
  opportunityReasons: [
    '用户对佩戴舒适度和续航表现关注度高',
    '竞品在通话降噪等方面仍有提升空间',
    '中端价位竞争相对分散，存在机会',
  ],
  productForm: '开放式 / 耳夹式',
  coreSellingPoints: '轻量舒适、稳定连接、清晰通话',
  pricePositioning: '60 – 100 元',
}

export async function fetchMarketAnalysis(category) {
  const { data } = await api.get('/market/analysis', { params: { category } })
  return { ...data, strategy: data.strategy ?? mockStrategy }
}

export async function fetchMarketProduct(productId) {
  const { data } = await api.get(`/market/products/${productId}`)
  return data
}

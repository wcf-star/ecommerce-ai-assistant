const categories = [
  { id: 'product', name: '商品知识', count: 128, children: [
    { id: 'parameters', name: '商品参数', count: 42 },
    { id: 'instructions', name: '使用说明', count: 36 },
    { id: 'features', name: '功能特点', count: 50 },
  ] },
  { id: 'service', name: '售后服务', count: 76, children: [
    { id: 'returns', name: '退换货政策', count: 32 },
    { id: 'warranty', name: '保修服务', count: 44 },
  ] },
  { id: 'shipping', name: '物流配送', count: 54, children: [
    { id: 'delivery', name: '配送时效', count: 28 },
    { id: 'shipping-fee', name: '运费说明', count: 26 },
  ] },
  { id: 'other', name: '其他问题', count: 37, children: [] },
]

const documents = [
  { id: 1, title: '无线蓝牙耳机产品参数说明', category: '商品参数', source: 'AI 生成', status: 'active', updatedBy: '吴晨飞', updatedAt: '2026-12-25 14:30' },
  { id: 2, title: '耳机使用常见问题解答', category: '使用说明', source: '手动上传', status: 'active', updatedBy: '吴晨飞', updatedAt: '2026-12-24 16:20' },
  { id: 3, title: '七天无理由退换货规则', category: '退换货政策', source: '手动上传', status: 'active', updatedBy: '吴晨飞', updatedAt: '2026-12-23 11:10' },
  { id: 4, title: '商品发货与配送说明', category: '物流配送', source: 'AI 生成', status: 'active', updatedBy: '吴晨飞', updatedAt: '2026-12-22 17:45' },
  { id: 5, title: '店铺售后服务政策', category: '售后服务', source: '手动上传', status: 'pending', updatedBy: '吴晨飞', updatedAt: '2026-12-21 15:20' },
]

export async function fetchKnowledgeData() {
  // Replace with api.get('/knowledge') when the endpoint is available.
  await new Promise((resolve) => setTimeout(resolve, 180))
  return {
    categories: categories.map((category) => ({
      ...category,
      children: category.children.map((child) => ({ ...child })),
    })),
    documents: documents.map((document) => ({ ...document })),
    stats: { total: 342, active: 328, pending: 14 },
  }
}

export async function updateKnowledgeDocument(id, changes) {
  // Replace with api.patch(`/knowledge/${id}`, changes) when the endpoint is available.
  await new Promise((resolve) => setTimeout(resolve, 140))
  const document = documents.find((item) => item.id === id)
  if (!document) throw new Error('找不到知识库文档')
  Object.assign(document, changes)
  return { ...document }
}

export async function deleteKnowledgeDocument(id) {
  // Replace with api.delete(`/knowledge/${id}`) when the endpoint is available.
  await new Promise((resolve) => setTimeout(resolve, 140))
  const index = documents.findIndex((item) => item.id === id)
  if (index < 0) throw new Error('找不到知识库文档')
  documents.splice(index, 1)
}

export async function createKnowledgeDocument(document) {
  // Replace with api.post('/knowledge', document) when the endpoint is available.
  await new Promise((resolve) => setTimeout(resolve, 180))
  const created = {
    id: Math.max(0, ...documents.map((item) => item.id)) + 1,
    source: '手动上传',
    status: 'active',
    updatedBy: '吴晨飞',
    updatedAt: new Date().toLocaleString('zh-CN', { hour12: false }).replaceAll('/', '-'),
    ...document,
  }
  documents.unshift(created)
  return { ...created }
}

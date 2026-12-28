import { api } from './client'

const categories = [
  { id: 'product', name: '商品知识', children: [
    { id: 'parameters', name: '商品参数' },
    { id: 'instructions', name: '使用说明' },
    { id: 'features', name: '功能特点' },
  ] },
  { id: 'service', name: '售后服务', children: [
    { id: 'returns', name: '退换货政策' },
    { id: 'warranty', name: '保修服务' },
  ] },
  { id: 'shipping', name: '物流配送', children: [
    { id: 'delivery', name: '配送时效' },
    { id: 'shipping-fee', name: '运费说明' },
  ] },
  { id: 'faq', name: '常见问题', children: [] },
  { id: 'other', name: '其他问题', children: [] },
]

export async function searchKnowledge(query) {
  return (await api.post('/knowledge/search', { query })).data
}

export const addKnowledgeCategory = name => api.post('/knowledge/categories', { name })
export const updateKnowledgeDocument = (id, changes) => api.patch('/knowledge/documents/' + id, changes)
export const deleteKnowledgeDocument = id => api.delete('/knowledge/documents/' + id)

export function importKnowledge(files, category) {
  const form = new FormData()
  form.append('category', category)
  files.forEach(file => form.append('files', file))
  return api.post('/knowledge/imports', form)
}

export async function fetchKnowledgeData() {
  const [{ data: rows }, { data: names }] = await Promise.all([
    api.get('/knowledge'), api.get('/knowledge/categories'),
  ])
  const extra = names.map(name => ({ id: 'custom-' + name, name, children: [] }))
  const count = name => rows.filter(row => row.category === name).length
  return {
    categories: [...categories, ...extra].map(category => {
      const children = category.children.map(child => ({ ...child, count: count(child.name) }))
      return { ...category, children, count: count(category.name) + children.reduce((n,c) => n + c.count, 0) }
    }),
    documents: rows,
    stats: {
      total: rows.length,
      active: rows.filter(d => d.status === 'active').length,
      pending: rows.filter(d => d.status === 'pending').length,
    },
  }
}

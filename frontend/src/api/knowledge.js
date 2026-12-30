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
export const deleteKnowledgeCategory = name => api.delete('/knowledge/categories', { params: { name } })
export const updateKnowledgeDocument = (id, changes) => api.patch('/knowledge/documents/' + id, changes)
export const deleteKnowledgeDocument = id => api.delete('/knowledge/documents/' + id)
export const getKnowledgeDocument = id => api.get('/knowledge/documents/' + id)

export async function checkKnowledgeFile(file) {
  if (file.size > 5 * 1024 * 1024) throw new Error('文件超过 5 MB')
  if (/\.(md|csv|txt)$/i.test(file.name)) {
    let text
    try { text = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer()).trim() }
    catch { throw new Error('请将文件另存为 UTF-8 编码') }
    if (!text || text.includes('\0')) throw new Error('正文为空或含无效字符')
    const length = Array.from(text).length
    if (length > 500000) throw new Error('正文共 ' + length + ' 字符，超过 50 万字符限制')
    return length
  }
  if (!/\.(docx|xlsx)$/i.test(file.name)) throw new Error('不支持该文件格式')
  const form = new FormData()
  form.append('file', file)
  return (await api.post('/knowledge/imports/check', form)).data.length
}

export function importKnowledge(files, category) {
  const form = new FormData()
  form.append('category', category)
  files.forEach(file => form.append('files', file))
  return api.post('/knowledge/imports', form)
}

export async function fetchKnowledgeData(params = {}) {
  const [{ data }, { data: names }] = await Promise.all([
    api.get('/knowledge', { params: { page: 1, ...params }, paramsSerializer: { indexes: null } }),
    api.get('/knowledge/categories'),
  ])
  const extra = names.map(name => ({ id: 'custom-' + name, name, children: [] }))
  const count = name => data.counts[name] || 0
  return {
    ...data,
    categories: [...categories, ...extra].map(category => {
      const children = category.children.map(child => ({ ...child, count: count(child.name) }))
      return { ...category, children, count: count(category.name) + children.reduce((n,c) => n + c.count, 0) }
    }),
  }
}

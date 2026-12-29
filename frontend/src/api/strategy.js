import { api, PAGE_TTL } from './client'

export async function fetchMarketStrategyReport(category, refresh, signal) {
  let job
  let failures = 0
  while (!signal.aborted) {
    let data
    try {
      const response = await api.get('/market/strategy/task', {
        params: { category, refresh: !job && refresh, job }, signal, timeout: 12000,
      })
      data = response.data
      failures = 0
    } catch (error) {
      if (signal.aborted || error.response || ++failures > 2) throw error
      await new Promise(resolve => setTimeout(resolve, 1500))
      continue
    }
    if (data.state === 'done') return data.report
    if (data.state !== 'pending') throw new Error('报告任务已结束或服务繁忙，请重试')
    await new Promise(resolve => setTimeout(resolve, job ? 2000 : 400))
    job = data.job
  }
}

const cache = new Map()
const oldKey = 'market-strategy-attachments'
let migration

async function migrateLinks() {
  const raw = localStorage.getItem(oldKey)
  if (!raw) return
  const remaining = []
  for (const link of JSON.parse(raw)) {
    try { await saveLink(link.reportId, link.targetPage) }
    catch (error) { if (error.response?.status !== 409) remaining.push(link) }
  }
  if (remaining.length) localStorage.setItem(oldKey, JSON.stringify(remaining))
  else localStorage.removeItem(oldKey)
}

function saveLink(id, page) {
  if (!/^report-\d+$/.test(id)) throw new Error('无效的报告编号')
  return api.post('/market/attachments/' + id.slice(7), null, { params: { page } })
}

function changed() {
  cache.clear()
  window.dispatchEvent(new Event('strategy-attachments-changed'))
}

export async function attachStrategyToPage(report, targetPage) {
  try { await saveLink(report.id, targetPage) }
  catch (e) { throw new Error(e.response?.data?.detail || e.message) }
  changed()
}

export async function fetchPageStrategyAttachments(page) {
  await (migration ||= migrateLinks().catch(() => { migration = null }))
  const cached = cache.get(page)
  if (cached && Date.now() - cached.time < PAGE_TTL) return cached.promise
  const promise = api.get('/market/attachments', { params: { page } })
    .then(res => res.data).catch(e => { cache.delete(page); throw e })
  cache.set(page, { time: Date.now(), promise })
  return promise
}

export async function removePageStrategyAttachment(id) {
  await api.delete('/market/attachments/' + id)
  changed()
}

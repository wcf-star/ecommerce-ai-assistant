import { api } from './client'

const attachmentStorageKey = 'market-strategy-attachments'

const strategyMarkdown = `# 市场机会与产品策略报告

> 品类：无线蓝牙耳机  
> 报告生成时间：2026-12-27

## 一、市场机会判断

### 核心机会：轻量化开放式耳机

用户对佩戴舒适度和续航表现关注度持续提升。开放式、耳夹式产品能够覆盖通勤、办公与轻运动场景，当前竞品在长时间佩戴舒适度和通话降噪方面仍有改善空间。

| 观察维度 | 市场信号 | 策略含义 |
| --- | --- | --- |
| 价格带 | 60–100 元需求集中 | 优先测试大众入门价位 |
| 佩戴体验 | 舒适度相关评价高频 | 强化轻量、稳固、不压耳 |
| 通话表现 | 通话降噪仍有提升空间 | 将清晰通话作为差异化卖点 |

## 二、建议产品画像

- **产品形态：** 开放式 / 耳夹式
- **目标用户：** 通勤人群、学生及轻运动用户
- **建议测试价格带：** 60–100 元
- **核心卖点：** 轻量舒适、稳定连接、清晰通话、长效续航

## 三、上市与验证建议

1. 首批围绕舒适佩戴和稳定连接制作商品主图及详情页内容。
2. 通过小批量投放测试 69 元、79 元、99 元三个价格点的点击与转化表现。
3. 收集首批用户对佩戴、连接和通话体验的反馈，验证核心卖点。

## 四、风险与后续观察

- 重点验证开放式结构在嘈杂环境下的通话清晰度。
- 对续航、连接稳定性等参数使用可验证的实测数据，避免绝对化承诺。
- 上述建议为 mock 报告示例；正式接入后由后端分析服务返回完整 Markdown 内容。
`

function readAttachments() {
  const serialized = localStorage.getItem(attachmentStorageKey)
  return serialized ? JSON.parse(serialized) : []
}

function writeAttachments(attachments) {
  localStorage.setItem(attachmentStorageKey, JSON.stringify(attachments))
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('strategy-attachments-changed'))
  }
}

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

export async function attachStrategyToPage(report, targetPage) {
  // Replace with api.post(`/market/strategies/${report.id}/attachments`, { target_page: targetPage }) when available.
  await new Promise((resolve) => setTimeout(resolve, 160))
  const attachments = readAttachments()
  const existing = attachments.find((item) => item.reportId === report.id && item.targetPage === targetPage)
  if (existing) throw new Error('该策略已添加到目标页面')

  const attachment = {
    id: `${report.id}-${targetPage}-${Date.now()}`,
    reportId: report.id,
    title: report.title,
    category: report.category,
    markdown: report.markdown,
    targetPage,
    createdAt: new Date().toISOString(),
  }
  writeAttachments([...attachments, attachment])
  return attachment
}

export async function fetchPageStrategyAttachments(targetPage) {
  await new Promise((resolve) => setTimeout(resolve, 80))
  return readAttachments().filter((item) => item.targetPage === targetPage)
}

export async function removePageStrategyAttachment(attachmentId) {
  const attachments = readAttachments()
  const nextAttachments = attachments.filter((item) => item.id !== attachmentId)
  if (nextAttachments.length === attachments.length) throw new Error('找不到已添加的策略')
  writeAttachments(nextAttachments)
}

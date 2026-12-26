const reviewItems = [
  {
    id: 'RV-20251222-1430',
    name: '便携式榨汁杯 迷你榨汁机',
    summary: '小巧便携，随时享受新鲜果汁，轻松满足日常营养需求。',
    category: '家用电器',
    createdAt: '2025-12-22 14:30',
    status: 'pending',
    source: 'AI 生成',
    content: '这款便携式榨汁杯采用轻巧机身设计，方便随身携带。多叶片高速搅拌，轻松制作新鲜果汁，适合办公室、健身和居家等多种场景。食品接触材质安全可靠，杯体可拆卸清洗。',
  },
  {
    id: 'RV-20251222-1350',
    name: '无线蓝牙耳机 真无线降噪',
    summary: '智能降噪，沉浸式音质体验，长续航陪伴每一段旅程。',
    category: '数码配件',
    createdAt: '2025-12-22 13:50',
    status: 'pending',
    source: 'AI 生成',
    content: '无线蓝牙耳机采用主动降噪技术，带来更纯净的聆听体验。轻盈贴合耳型，搭配长效续航，适用于通勤、学习和日常休闲。支持蓝牙快速连接，操作简单，陪伴多种生活场景。',
  },
  {
    id: 'RV-20251222-1220',
    name: '轻便双肩包 大容量旅行包',
    summary: '多隔层收纳设计，轻装出行更轻松，适合通勤与短途旅行。',
    category: '箱包',
    createdAt: '2025-12-22 12:20',
    status: 'pending',
    source: 'AI 生成',
    content: '轻便双肩包采用多隔层收纳设计，日常物品分类存放更方便。宽肩带减轻长时间背负压力，简约外观适用于通勤、上学和短途旅行。',
  },
]

const auditEvents = [
  { time: '2025-12-22 13:50', content: '由系统生成商品资料', type: 'primary' },
  { time: '2025-12-22 14:10', content: '任务完成，等待审核', type: 'primary' },
  { time: '2025-12-22 14:30', content: '由 吴晨飞 提交审核', type: 'primary' },
]

export async function fetchReviewItems() {
  // Replace with api.get('/reviews') when the endpoint is available.
  await new Promise((resolve) => setTimeout(resolve, 180))
  return reviewItems.map((item) => ({ ...item }))
}

export async function updateReviewItem(id, status) {
  // Replace with api.patch(`/reviews/${id}`, { status }) when the endpoint is available.
  await new Promise((resolve) => setTimeout(resolve, 160))
  const item = reviewItems.find((row) => row.id === id)
  if (!item) throw new Error('找不到对应的审核记录')
  item.status = status
  return { ...item }
}

export async function fetchReviewAuditEvents() {
  await new Promise((resolve) => setTimeout(resolve, 100))
  return auditEvents.map((event) => ({ ...event }))
}

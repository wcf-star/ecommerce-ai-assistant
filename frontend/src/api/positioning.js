const generatedContent = {
  position: '高性价比的智能降噪蓝牙耳机',
  concept: '主打「降噪 + 长续航 + 舒适佩戴」，面向年轻消费群体，打造高性价比的音频体验。',
  audience: '18-35岁年轻人、学生及上班族',
  priceRange: '¥129-199',
  highlights: ['主动降噪', '超长续航', '舒适佩戴'],
  title: '无线蓝牙降噪耳机 长续航 舒适佩戴',
  sellingPoints: [
    '主动降噪，沉浸式音质体验',
    '8小时超长续航，告别电量焦虑',
    '轻盈佩戴，久戴不累',
  ],
  detail: '沉浸聆听每一刻。无线蓝牙降噪耳机搭载主动降噪技术，有效降低环境噪音；单次充电可持续聆听约 8 小时，搭配充电盒满足全天使用。轻盈贴合设计，通勤、学习、运动多场景舒适佩戴。',
  parameters: [
    { label: '产品类型', value: '真无线蓝牙耳机' },
    { label: '连接方式', value: 'Bluetooth 5.3' },
    { label: '降噪方式', value: '主动降噪 / 通透模式' },
    { label: '单次续航', value: '约 8 小时' },
    { label: '充电接口', value: 'USB Type-C' },
  ],
  faq: [
    { question: '耳机支持主动降噪吗？', answer: '支持主动降噪和通透模式，可根据使用场景切换。' },
    { question: '单次充电可以使用多久？', answer: '耳机单次充电可持续聆听约 8 小时，实际续航会受音量等因素影响。' },
    { question: '耳机适合运动时佩戴吗？', answer: '轻盈贴合设计适合日常通勤和轻运动，建议根据个人耳型选择合适耳帽。' },
  ],
}

const mockHistory = [
  { id: 1, createdAt: '2025-12-21 14:30', product: '无线蓝牙耳机', position: '高性价比智能降噪耳机' },
  { id: 2, createdAt: '2025-12-20 16:20', product: '空气炸锅 家用', position: '多功能大容量空气炸锅' },
  { id: 3, createdAt: '2025-12-19 10:15', product: '智能手环 运动', position: '健康监测智能手环' },
]

export async function generateProductMaterials(payload) {
  // Replace with api.post('/materials/generate', payload) when the endpoint is available.
  await new Promise((resolve) => setTimeout(resolve, 500))
  return { ...generatedContent, product: payload.product }
}

export async function fetchPositioningHistory() {
  // Replace with api.get('/materials/history') when the endpoint is available.
  await new Promise((resolve) => setTimeout(resolve, 180))
  return mockHistory.map((item) => ({ ...item }))
}

export async function fetchGeneratedMaterials() {
  await new Promise((resolve) => setTimeout(resolve, 220))
  return { ...generatedContent }
}

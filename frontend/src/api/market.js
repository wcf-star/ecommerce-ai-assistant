const mockAnalysis = {
  total: 48,
  updatedAt: '12-22 14:35',
  priceRanges: [
    { label: '0-500', value: 12 },
    { label: '500-1k', value: 26 },
    { label: '1k-1.5k', value: 35 },
    { label: '1.5k-2k', value: 17 },
    { label: '2k+', value: 10 },
  ],
  buyerSegments: [
    { label: 'Top 20%（≥1万）', value: 52, color: '#2879ed' },
    { label: '中间60%（1千-1万）', value: 38, color: '#70b6ee' },
    { label: '底部20%（<1千）', value: 10, color: '#c9b7ef' },
  ],
  findings: [
    '价格集中在 1,000–1,500 元区间，占比约 35%。',
    '头部商品「付款人数 ≥ 1 万」占比约 9%，有明确细分机会。',
    '高频卖点：支持 DDR5、供电稳定、散热、性价比强。',
  ],
  keywords: [
    { label: 'DDR5', count: 32 },
    { label: '主板', count: 28 },
    { label: 'B760', count: 25 },
    { label: '稳定', count: 24 },
    { label: '扩展', count: 20 },
  ],
  highlights: ['支持 DDR5', '供电稳定', '散热优秀', '兼容性强', '性价比高'],
  reviewTerms: [
    { label: '续航', size: 'large', color: 'green' },
    { label: '质量', size: 'hero', color: 'blue' },
    { label: '音质', size: 'large', color: 'blue' },
    { label: '连接稳定', size: 'medium', color: 'orange' },
    { label: '舒适', size: 'small', color: 'purple' },
    { label: '设置', size: 'small', color: 'lavender' },
    { label: '颜值', size: 'medium', color: 'orange' },
  ],
  risks: [
    { label: '续航不足', value: 28 },
    { label: '连接断续', value: 19 },
    { label: '佩戴不舒适', value: 15 },
  ],
  riskReasons: ['续航短', '连接不稳定', '佩戴不适'],
  products: [
    {
      id: 1,
      name: '华硕 TUF GAMING B760M-PLUS WIFI 主板（支持 DDR5）',
      price: '1,399.00',
      buyers: '12.8 万',
      category: '主板',
      highlights: '支持 DDR5、供电稳定、散热优秀',
      image: 'asus',
    },
    {
      id: 2,
      name: '微星 MAG B760M MORTAR WIFI 迫击炮主板',
      price: '1,299.00',
      buyers: '9.6 万',
      category: '主板',
      highlights: '高性价比、扩展丰富、稳定耐用',
      image: 'msi',
    },
    {
      id: 3,
      name: '技嘉 B760M AORUS ELITE AX 电竞主板',
      price: '1,499.00',
      buyers: '7.4 万',
      category: '主板',
      highlights: '支持 DDR5、网络强、散热大面积',
      image: 'gigabyte',
    },
  ],
}

export async function fetchMarketAnalysis(category) {
  // Replace this mock with api.get('/market/analysis', { params: { category } }) when available.
  await new Promise((resolve) => setTimeout(resolve, 250))
  return { ...mockAnalysis, category }
}

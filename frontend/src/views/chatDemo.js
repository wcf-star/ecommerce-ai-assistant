export const demoProduct = '无线蓝牙耳机'
export const tools = [
  { title: '商品信息查询', text: '无线蓝牙耳机 · ¥199.00\n白色，支持蓝牙 5.3 和主动降噪，单次续航约 8 小时。' },
  { title: '订单状态查询', text: '订单 DEMO-20261225 已发货，商品为无线蓝牙耳机 1 件，实付 ¥199.00。' },
  { title: '库存查询', text: '白色款剩余 128 件，可正常下单，预计 1～3 个工作日内发货。' },
  { title: '物流查询', text: '运单 DEMO-SF-001 已揽收，正在前往上海转运中心，预计明天送达。' },
]
const policy = { title: '售后服务政策', text: '本店商品支持 7 天无理由退换货。请在订单详情中选择“申请售后”，填写原因并提交申请。' }
const inventory = { title: '商品详情页-库存信息', text: tools[2].text }
export const prompts = ['这款商品有货吗？', '发货时间多久？', '支持退换货吗？', '如何申请售后？']

export function demoAnswer(question) {
  if (/退|售后|换货/.test(question)) return { text: policy.text, sources: [policy] }
  if (/有货|库存|发货|缺货/.test(question)) return { text: '您好！这款商品目前有货，预计 1～3 个工作日内发货。您可以在商品详情页查看具体库存和物流信息哦～', sources: [inventory] }
  const index = /物流|快递/.test(question) ? 3 : /订单/.test(question) ? 1 : /耳机|价格|多少钱|续航|商品/.test(question) ? 0 : -1
  if (index >= 0) return { text: tools[index].text, sources: [tools[index]] }
  return { text: '演示资料中没有相关说明。请新建会话，查询已生效的知识库文档。', sources: [] }
}

export function example() {
  const start = new Date(2026, 11, 25, 14, 32, 18).getTime()
  const first = '这款商品有货吗？什么时候能发货？'
  return {
    id: 'CS202612250001', demo: true, start,
    messages: [
      { user: true, text: first, time: start },
      { ...demoAnswer(first), time: start + 2000 },
      { user: true, text: prompts[2], time: start + 60000 },
      { text: '支持的哦！本店商品支持 7 天无理由退换货，具体规则可查看', sources: [policy], inline: true, time: start + 62000 },
    ],
  }
}

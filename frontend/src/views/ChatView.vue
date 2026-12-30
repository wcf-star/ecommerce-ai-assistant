<script setup>
import { usePageRefresh } from '../api/client'
import { useRoute, useRouter } from 'vue-router'
const route = useRoute()
const router = useRouter()
import { watch, computed, nextTick, onMounted, ref } from 'vue'
import AgentTrace from "../components/AgentTrace.vue"
import { ask, messagesApi, createApi, sessionsApi, feedbackApi } from "../api/agent"
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowRight, Box, ChatDotRound, Clock, Document, FolderOpened, Link, Notebook,
  Goods, Paperclip, Plus, Position, Refresh, Tickets, Tools, UserFilled, Van, PriceTag,
} from '@element-plus/icons-vue'
import { fetchKnowledgeData, getKnowledgeDocument } from '../api/knowledge'
import { demoAnswer, demoProduct, example, prompts as demoPrompts, tools } from './chatDemo'

const sessions = ref([example()])
const current = ref(sessions.value[0])
const agent = ref(null)
const traceOpen = ref(false)
const selected = ref(null)
const active = ref('')
const currentTrace = computed(() => selected.value || current.value.messages.findLast(m => m.trace))
let followingNotice = false
async function loadSessions() {
  followingNotice = true
  try {
    const { data } = await sessionsApi()
    agent.value = data
    sessions.value = [...data.sessions, example()]
    const target = route.query.notice && sessions.value.find(s => s.id === route.query.notice)
    if (target) await select(target)
    else if (data.sessions.some(s => !s.productId)) await select(sessions.value.find(s => !s.productId && !s.demo), true)
    else await create(null, true)
    if (route.query.notice && route.name === 'chat') {
      if (!target) ElMessage.warning('未找到该会话')
      router.replace({ path: route.path, query: { ...route.query, notice: undefined } })
    }
  } catch { ElMessage.error('智能体连接失败，请检查后端服务') }
  finally { followingNotice = false }
}

const historyOpen = ref(false)
const busy = ref(false)
const draft = ref('')
const feed = ref(null)
const fileInput = ref(null)
const modal = ref(null)
const query = ref('')
const library = ref([])
const loading = ref(false)
const toolIcons = [PriceTag, Tickets, Box, Van]
const date = t => new Date(t).toLocaleDateString('sv-SE')
const time = t => new Date(t).toTimeString().slice(0,5)
const duration = computed(() => Math.ceil(((current.value.messages.at(-1)?.time || current.value.start) - current.value.start) / 60000))
const references = computed(() => {
  const refs = current.value.messages.flatMap(m => m.sources || [])
  return [...new Map(refs.map(r => [r.id || r.title, r])).values()]
})
const products = computed(() => agent.value?.products || [])
const lookup = id => products.value.find(p => p.id === id)
const product = computed(() => lookup(current.value.productId))
const obsolete = computed(() => current.value.productId && current.value.version !== product.value?.version)
const picker = ref(false)
async function changeProduct(id) {
  picker.value = false
  await create(id || null, true)
}
const folders = computed(() => library.value.filter(g => g.count))
function scope() {
  return { task: current.value.productId || undefined, version: current.value.version || undefined,
    status: 'active', q: query.value }
}
async function openFolder(group, page = 1) {
  try {
    const data = await fetchKnowledgeData({ ...scope(), categories: group.names, page })
    modal.value = { title: group.name, docs: data.items, page, total: data.total, group }
  } catch { ElMessage.error('加载文档失败') }
}
const prompts = computed(() => current.value.demo ? demoPrompts : product.value
  ? ['分析商品竞争力','定价合理吗？','生成推广方案','优化商品标题']
  : ['如何提高转化率？','新品如何推广？','查询淘宝平台规则','如何优化标题？'])
const historyProduct = ref('all')
const filteredSessions = computed(() => sessions.value.filter(s => historyProduct.value === 'all' ||
  (!s.demo && (s.productId || 0) === historyProduct.value)))
const today = computed(() => sessions.value.filter(s => !s.demo && (s.messages?.length || s.preview) && date(s.start) === date(Date.now())))
const shortcuts = ['市场分析','价格分析','平台规则检索','竞品对比分析']
function toolPrompt(name) {
  draft.value = name === '平台规则检索' ? '请检索淘宝平台规则，核实' :
    product.value ? '请对当前商品进行' + name : '请对无线蓝牙耳机进行' + name
}
let requestId = 0
async function refresh(updateProducts = true) {
  const id = ++requestId
  loading.value = true
  try {
    const { categories } = await fetchKnowledgeData({ ...scope(), folders: true })
    if (updateProducts && agent.value) {
      const { data } = await sessionsApi()
      agent.value.products = data.products
      if (!busy.value && !route.query.notice) {
        sessions.value = [...data.sessions.map(s => s.id === current.value.id ? current.value : s), example()]
      }
    }
    if (id !== requestId) return
    library.value = categories.map(g => ({ name: g.name, count: g.count, names: [g.name, ...g.children.map(c => c.name)] }))
  } catch { ElMessage.error('知识库加载失败，请点击更新重试') }
  finally { if (id === requestId) loading.value = false }
}
watch([query, () => current.value.productId, () => current.value.version], (_, __, cleanup) => {
  const timer = setTimeout(() => refresh(false), 180)
  cleanup(() => clearTimeout(timer))
}, { immediate: true })
onMounted(loadSessions)
watch([() => route.query.notice, busy], ([id, running]) => {
  if (id && !running && route.name === 'chat' && !followingNotice) loadSessions()
})

async function show(source, demo = source.demo || current.value.demo) {
  modal.value = { title: source.title, text: source.content || source.text, url: source.url, demo }
  if (source.content || !/^(manual|review)-\d+$/.test(source.id)) return
  const dialog = modal.value
  dialog.loading = true
  try {
    const { data } = await getKnowledgeDocument(source.id)
    dialog.full = data.content
    dialog.title = data.title
    dialog.tab = 'full'
  } catch (error) {
    dialog.warning = error.response?.status === 404 ? '原文已停用或删除，仅显示当时引用的片段' : '全文加载失败，仅显示引用片段，请重新打开重试'
  } finally {
    dialog.loading = false
  }
}
function scroll() {
  nextTick(() => { if (feed.value) feed.value.scrollTop = feed.value.scrollHeight })
}
async function select(session, keepDraft = false) {
  if (!session.messages) {
    busy.value = true
    try { session.messages = (await messagesApi(session.id)).data }
    catch { ElMessage.error('加载会话失败'); return }
    finally { busy.value = false }
  }
  selected.value = null
  traceOpen.value = false
  query.value = ""
  current.value = session
  historyOpen.value = false
  if (!keepDraft) draft.value = ''
  if (!session.demo) scroll()
}
async function create(id = current.value.productId, keepDraft = false) {
  if (busy.value) return
  busy.value = true
  try {
    const { data } = await createApi(id || undefined)
    sessions.value.unshift(data)
    select(sessions.value[0], keepDraft)
  } catch { ElMessage.error('创建会话失败') }
  finally { busy.value = false }
}
function inspect(m) {
  if (traceOpen.value && selected.value === m) { traceOpen.value = false; return }
  selected.value = m
  traceOpen.value = true
}
async function vote(m, index, vote) {
  let comment = ''
  if (vote === 'down') {
    try { comment = (await ElMessageBox.prompt('可填写原因，例如知识过时、回答不准确', '反馈', {inputPattern:/^.{0,200}$/, inputErrorMessage:'最多 200 字'})).value || '' }
    catch { return }
  }
  try {
    await feedbackApi(current.value.id, {index, vote, comment})
    m.vote = vote
    ElMessage.success('反馈已记录')
  } catch { ElMessage.error('提交失败') }
}
async function copyAnswer(m) {
  try { await navigator.clipboard.writeText(m.text); ElMessage.success('已复制') }
  catch { ElMessage.warning('浏览器未授权复制，请手动选择文本') }
}
async function send(value, resume = false) {
  const question = value.trim()
  if (!question || busy.value) return
  if (obsolete.value) return ElMessage.warning("商品版本已变更，请重新选择商品并新建会话")
  const s = current.value
  if (!!s.pending !== resume) return
  const asked = s.demo ? s.messages.at(-1).time + 60000 : Date.now()
  const before = s.messages.length
  if (!resume) s.messages.push({ user: true, text: question, time: asked })
  draft.value = ''
  if (s.demo) {
    s.messages.push({ ...demoAnswer(question), time: asked + 2000 })
    scroll()
    return
  }
  busy.value = true
  const running = new Set()
  const labels = {analyze_market:'市场分析', analyze_pricing:'智能定价', compare_products:'竞品对比', search_platform_rules:'平台规则', get_product_info:'商品资料'}
  active.value = '连接智能体'
  s.messages.push({ text:'', trace:[], time:Date.now() })
  const m = s.messages.at(-1)
  selected.value = m
  scroll()
  try {
    const result = await ask(s.id, question, resume, event => {
      if (event.type === 'start') {
        running.add(event.name)
        if (event.name === '生成回答') m.text = ''
      }
      if (event.type === 'step') {
        running.delete(event.name)
        m.trace.push(event)
        if (event.name === '加载技能' && event.summary !== '基础工具') traceOpen.value = true
      }
      active.value = [...running].map(n => labels[n] || n).join('、') || '处理中'
      if (event.type === 'token') { active.value = '草稿 · 待校验'; m.text += event.text }
      scroll()
    })
    Object.assign(m, result)
    s.pending = result.paused
  } catch (error) {
    s.messages.splice(before)
    selected.value = null
    draft.value = question
    ElMessage.error(error.message)
  } finally {
    active.value = ''
    busy.value = false
    scroll()
  }
}
async function attach(event) {
  const file = event.target.files[0]
  event.target.value = ''
  if (!file) return
  if (file.size > 4096 || !/\.(txt|md)$/i.test(file.name)) return ElMessage.warning('仅支持 4 KB 以内的 TXT 或 Markdown 文本')
  const text = (draft.value + ' ' + await file.text()).trim()
  if (text.length > 200) return ElMessage.warning('合并后的问题不能超过 200 字')
  draft.value = text
}
function enter(e) {
  if (!e.isComposing && !e.shiftKey) {
    e.preventDefault()
    send(draft.value, !!current.value.pending)
  }
}
usePageRefresh('chat', refresh)
</script>

<template>
  <div class="qa">
    <header><h1>智能问答</h1><span>基于 RAG 知识库，为您提供专业的电商运营咨询与问题解答</span></header>
    <div class="columns">
      <aside class="left">
        <section class="agent">
          <h2><el-icon><ChatDotRound /></el-icon>电商问答智能体<small>{{ agent ? '● 已连接' : '未连接' }}</small></h2>
          <div>LangGraph · {{ agent?.model || '—' }}</div>
          <div>{{ agent?.tools.length || 0 }} 个工具 · 会话记忆{{ agent ? '已开启' : '未连接' }}</div>
        </section>
        <section class="library">
          <h2><el-icon><Notebook /></el-icon>{{ current.productId ? "商品知识库" : "全部知识库" }}<button @click="refresh" :disabled="loading"><el-icon :class="{ 'is-loading': loading }"><Refresh /></el-icon>更新</button></h2>
          <el-input v-model="query" clearable placeholder="搜索知识库内容..." />
          <div class="folders">
            <button v-for="g in folders" :key="g.name" @click="openFolder(g)">
              <el-icon><FolderOpened /></el-icon>{{ g.name }}<small>{{ g.count }} 篇</small><el-icon><ArrowRight /></el-icon>
            </button>
            <p v-if="!folders.length && !loading">暂无匹配文档</p>
          </div>
        </section>
        <section class="tools">
          <h2><el-icon><Tools /></el-icon>运营工具</h2>
          <button v-for="(name,i) in shortcuts" :key="name" :disabled="busy || current.demo" @click="toolPrompt(name)">
            <el-icon><component :is="toolIcons[i]" /></el-icon>{{ name }}<el-icon><ArrowRight /></el-icon>
          </button>
          <details><summary>更多工具 · 演示</summary>
          <button v-for="(tool,i) in tools" :key="tool.title" @click="show(agent?.demo[['', 'get_order_status', 'check_inventory', 'track_logistics'][i]] || tool,true)">
            <el-icon><component :is="toolIcons[i]" /></el-icon>{{ tool.title }}<el-icon><ArrowRight /></el-icon>
          </button>
          </details>
        </section>
        <section class="stats">
          <h2>今日新会话</h2>
          <div><span><b>{{ today.length }}</b>会话总数</span><span><b>{{ today.filter(s=>s.productId).length }}</b>商品问答</span><span><b>{{ today.filter(s=>s.pending).length }}</b>待人工</span></div>
        </section>
      </aside>

      <main>
        <nav>
          <button :class="{ active: !historyOpen }" @click="historyOpen = false; scroll()"><el-icon><ChatDotRound /></el-icon>智能体对话</button>
          <button :class="{ active: historyOpen }" @click="historyOpen = true"><el-icon><Clock /></el-icon>会话记录</button>
          <button class="new" :disabled="busy" @click="create()"><el-icon><Plus /></el-icon>新建会话</button>
        </nav>
        <div v-if="historyOpen" class="history">
          <p>当前浏览器关联的服务端会话</p>
          <el-select v-model="historyProduct" aria-label="按商品筛选">
            <el-option label="全部会话" value="all" /><el-option label="通用问答" :value="0" />
            <el-option v-for="p in products" :key="p.id" :value="p.id" :label="'#'+p.id+' '+p.name" />
          </el-select>
          <button v-for="s in filteredSessions" :key="s.id" :disabled="busy" @click="select(s)">
            <span>{{ s.demo ? '【演示】' : s.productId ? '#' + s.productId + ' ' + (lookup(s.productId)?.name || '历史商品') + ' · ' : '通用 · ' }}{{ s.messages?.[0]?.text || s.preview || '新会话' }}</span><small>{{ date(s.start) }} {{ time(s.start) }}</small><el-icon><ArrowRight /></el-icon>
          </button>
        </div>
        <template v-else>

          <div v-if="current.demo" class="demo">演示会话 · 点击新建会话使用 LangGraph 智能体</div>
          <div v-if="!current.demo" class="mode">{{ obsolete ? '商品版本已变更，请新建会话' : product ? '商品问答 · #' + product.id + ' ' + product.name : '通用问答 · 可咨询运营策略与平台规则' }}</div>
          <div ref="feed" class="feed" aria-live="polite">
            <div v-if="!current.messages.length" class="welcome"><el-icon><ChatDotRound /></el-icon><h2>有什么可以帮您？</h2>{{ product ? "可咨询当前商品的参数、价格与竞品表现。" : "可直接提问，或选择商品查看专属资料。" }}</div>
            <article v-for="(m,i) in current.messages" :key="i" :class="{ user: m.user }">
              <div class="avatar">
                <el-icon v-if="m.user"><UserFilled /></el-icon>
                <svg v-else viewBox="0 0 48 48" aria-label="助手">
                  <path d="M24 6v8M5 24v6m38-6v6" stroke="#155eda" stroke-width="4" stroke-linecap="round"/>
                  <circle cx="24" cy="5" r="3" fill="#266ff8"/>
                  <rect x="10" y="35" width="28" height="15" rx="9" fill="#fff"/>
                  <rect x="6" y="11" width="36" height="28" rx="12" fill="#fff" stroke="#96bbfa"/>
                  <rect x="10" y="17" width="28" height="16" rx="8" fill="#133c95"/>
                  <path d="M18 24v2m12-2v2" stroke="#6dfbff" stroke-width="4" stroke-linecap="round"/>
                  <path d="M21 35h6" stroke="#246df1" stroke-width="2" stroke-linecap="round"/>
                </svg>
              </div>
              <div class="message">
                <button v-if="m.trace" class="trace-link" @click="inspect(m)">
                  {{ active && m === currentTrace ? active + '…' : m.paused ? '等待人工处理' : '执行完成 · ' + m.ms + ' ms' }} <el-icon><ArrowRight /></el-icon>
                </button>
                <div v-if="m.text" class="bubble"><small v-if="m.trace && m.ms == null">生成中，尚未校验<br /></small>{{ m.text }}<template v-if="m.inline"><button class="inline" @click="show(m.sources[0])">【{{ m.sources[0].title }}】</button>。</template>
                  <div v-else-if="m.sources?.length" class="citation">
                    <div><el-icon><Document /></el-icon>引用来源：</div>
                    <button v-for="r in m.sources" :key="r.id || r.title" @click="show(r)">{{ r.title }}<el-icon><Link /></el-icon></button>
                  </div>
                </div>
                <div v-if="m.trace && m.ms != null && !m.paused" class="feedback">
                  <button @click="copyAnswer(m)">复制</button>
                  <button :class="{ chosen:m.vote==='up' }" @click="vote(m,i,'up')">有帮助</button>
                  <button :class="{ chosen:m.vote==='down' }" @click="vote(m,i,'down')">无帮助</button>
                  <button v-if="!m.human && current.messages[i-1]?.user && !current.pending" :disabled="busy" @click="send(current.messages[i-1].text)">重新生成</button>
                </div>
                <time>{{ time(m.time) }}</time>
              </div>
            </article>

          </div>
          <div v-if="current.pending" class="demo">人工接管 · 请输入核实后的回复并确认恢复</div>
          <div v-else class="prompts"><button v-for="q in prompts" :key="q" :disabled="busy" @click="send(q)">{{ q }}</button></div>
          <footer>
            <div>
              <el-popover v-model:visible="picker" placement="top-start" trigger="click" :width="320">
                <template #reference>
                  <button title="选择咨询商品" aria-label="选择咨询商品" :class="{bound:current.productId}" :disabled="busy || !agent || current.pending"><el-icon><Goods /></el-icon></button>
                </template>
                <strong>咨询商品</strong>
                <el-select style="margin:10px 0" :model-value="current.productId || undefined" filterable clearable
                  aria-label="咨询商品" placeholder="搜索商品名称" @change="changeProduct">
                  <el-option v-for="p in products" :key="p.id" :value="p.id" :label="'#'+p.id+' '+p.name+' · V'+p.version" />
                </el-select>
                <small>切换商品将新建会话，保留当前输入。</small>
                <el-button v-if="current.productId" link type="primary" @click="changeProduct(null)">返回通用问答</el-button>
              </el-popover>
              <button title="将 TXT 或 MD 文本添加到问题" aria-label="添加文本" @click="fileInput.click()"><el-icon><Paperclip /></el-icon></button>
              <input ref="fileInput" hidden type="file" accept=".txt,.md" @change="attach" />
              <textarea v-model="draft" rows="1" :maxlength="current.pending ? 2000 : 200" :placeholder="current.pending ? '填写人工回复…' : '请输入您的问题...'" @keydown.enter="enter"></textarea>
            </div>
            <button class="send" :disabled="busy" @click="send(draft, !!current.pending)"><el-icon><Position /></el-icon>{{ current.pending ? '确认恢复' : '发送' }}</button>
          </footer>
        </template>
      </main>

      <aside class="right">
        <nav v-if="!current.demo" class="switch">
          <button :class="{active:!traceOpen}" @click="traceOpen=false">对话信息</button>
          <button :class="{active:traceOpen}" @click="traceOpen=true">智能体执行</button>
        </nav>
        <section v-if="traceOpen" class="trace-panel"><AgentTrace :message="currentTrace" :active="currentTrace === current.messages.at(-1) ? active : ''" /></section>
        <template v-else>
        <details open>
          <summary>对话信息</summary>
          <div class="info">
            <div>会话编号： <span :title="current.id">{{ current.id.slice(0,14) }}</span></div>
            <div>开始时间： {{ date(current.start) }} {{ time(current.start) }}:{{ new Date(current.start).toTimeString().slice(6,8) }}</div>
            <div>对话时长： {{ duration }} 分钟</div>
            <div>用户来源： <el-icon><Link /></el-icon> {{ current.demo ? '网站咨询（演示）' : '智能问答' }}</div>
          </div>
        </details>
        <details open>
          <summary><el-icon><Link /></el-icon>关联信息</summary>
          <div v-if="current.demo" class="product">
            <img src="../assets/chat-earbuds.svg" alt="无线蓝牙耳机" />
            <div>{{ demoProduct }}<strong>¥ 199.00 <small>演示</small></strong><button @click="show(tools[0],true)">查看详情 <el-icon><ArrowRight /></el-icon></button></div>
          </div>
          <button v-else-if="product" class="ref" @click="openFolder({ name: product.name })">#{{ product.id }} {{ product.name }}<el-icon><ArrowRight /></el-icon></button>
          <p v-else>暂无关联商品</p>
        </details>
        <details open class="refs">
          <summary><el-icon><Notebook /></el-icon>知识引用</summary>
          <button v-for="r in references" :key="r.id || r.title" class="ref" @click="show(r)"><el-icon><Document /></el-icon>{{ r.title }}<el-icon><Link /></el-icon></button>
          <p v-if="!references.length">暂无知识引用</p>
        </details>
        </template>
      </aside>
    </div>
    <el-dialog :model-value="!!modal" :title="modal?.title" width="min(820px, 92vw)" top="6vh" @close="modal = null">
      <template v-if="modal">
        <el-tag v-if="modal.demo">演示数据</el-tag>
        <small v-if="modal.loading">正在加载全文…</small>
        <el-alert v-if="modal.warning" :title="modal.warning" type="warning" :closable="false" />
        <el-radio-group v-if="modal.full" v-model="modal.tab" size="small">
          <el-radio-button value="full">当前全文</el-radio-button>
          <el-radio-button value="snippet">回答引用片段</el-radio-button>
        </el-radio-group>
        <p :key="modal.tab" class="body">{{ modal.tab === 'full' ? modal.full : modal.text }}</p>
        <a v-if="modal.url?.startsWith('https://terms.alicdn.com/')" :href="modal.url" target="_blank" rel="noopener noreferrer">查看官方协议原文 ↗</a>
        <button class="ref" v-for="d in modal.docs" :key="d.id" @click="show(d,false)">{{ d.title }}<el-icon><ArrowRight /></el-icon></button>
        <el-pagination v-if="modal.total > 10" :total="modal.total" :current-page="modal.page"
          layout="prev,pager,next" @current-change="openFolder(modal.group, $event)" />
        <p v-if="modal.docs && !modal.docs.length">该分类暂无已生效文档</p>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.qa { --blue:#145ff0; --line:#e7edf8; color:#162544; font-size:15px; font-weight:500; max-width:1800px; margin:auto; }
header,h2,summary,button,nav,footer,footer>div,.info div,.citation>div { display:flex; align-items:center; gap:7px; }
header { height:70px; padding-bottom:10px; gap:20px; color:#687993; }
h1,h2,p { margin:0; }
h1 { color:#101d38; font-size:26px; }
h2,summary { font-size:17px; font-weight:700; color:#12203f; }
button { color:inherit; font-weight:600; background:none; border:none; padding:0; cursor:pointer; text-align:left; }
button:hover,summary:hover { color:var(--blue); }
button:disabled { cursor:wait; opacity:.65; }
small,p,time,.demo { color:#687996; font-size:13px; }
.el-icon { flex:none; font-size:17px; }
.columns { display:grid; grid-template-columns:22% minmax(0,1fr) 24%; gap:12px; height:calc(100dvh - 160px); min-height:675px; }
aside,main,.library { display:flex; flex-direction:column; min-height:0; min-width:0; gap:11px; }
section,main,details { background:#fff; border-radius:9px; box-shadow:0 2px 9px #24396205; }
section,details { padding:14px 16px; }
h2 button,h2 small,button small,.tools button .el-icon:last-child,.ref .el-icon:last-child { margin-left:auto; }
h2 button { color:#536584; font-size:14px; }
h2>.el-icon,summary .el-icon { color:#285fc5; font-size:20px; }
.library,.refs[open],.feed,.history { flex:1; }
.library :deep(.el-input__wrapper) { min-height:40px; font-size:14px; }
.folders,.history,.feed,.refs,.body { overflow:auto; scrollbar-width:thin; }
.folders button,.tools button,.history button,.ref { width:100%; min-height:46px; border-bottom:1px solid #eff2f9; padding:6px; overflow-wrap:anywhere; }
.folders button .el-icon:first-child,.tools button .el-icon:first-child { color:var(--blue); font-size:20px; margin-right:4px; }
.folders button .el-icon:last-child { font-size:13px; }
.tools button,.ref,.product button { background:#f2f6ff; border-radius:6px; padding:8px 10px; margin-top:6px; min-height:40px; border:none; }
.tools button:first-of-type { margin-top:14px; }
.tools button:nth-of-type(3) .el-icon:first-child { color:#f59923; }
.tools button:hover,.ref:hover,.product button:hover,.folders button:hover { background:#e8f0ff; }
.stats h2 { font-size:15px; flex-wrap:wrap; gap:4px; }
.stats h2 small,.stats h2 button { font-size:12px; }
.stats>div { display:flex; justify-content:space-between; margin-top:10px; }
.stats span { color:#657591; font-size:13px; }
.stats b { color:#102351; font-size:23px; line-height:1.4; display:block; }
main { gap:0; overflow:hidden; background:#f6f9fe; }
nav { padding:0 10px; height:50px; border-bottom:1px solid #dde6f5; flex:none; }
nav button { height:100%; padding:0 12px; border-bottom:3px solid transparent; }
nav .active { color:var(--blue); border-color:currentColor; }
.new { margin-left:auto; font-size:14px; color:var(--blue); }
.history,.feed { padding:14px 20px; min-height:0; }
.history span { min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.history small { flex:none; }
.demo { text-align:center; font-size:12px; padding-top:6px; }
.welcome { text-align:center; margin:18% auto; color:#647693; }
.welcome h2 { justify-content:center; margin:10px 0; }
.welcome .el-icon { font-size:46px; color:var(--blue); }
article { display:flex; align-items:flex-start; gap:14px; margin-bottom:10px; }
article:last-child { margin-bottom:0; }
.user { flex-direction:row-reverse; }
.avatar { display:grid; place-items:center; flex:none; background:linear-gradient(130deg,#dbeaff,#9bbaff); border-radius:50%; width:46px; height:46px; overflow:hidden; color:#3378fa; }
.avatar .el-icon { font-size:38px; margin-top:8px; }
.message { max-width:77%; min-width:0; }
.bubble,.body { white-space:pre-wrap; overflow-wrap:anywhere; }
.bubble { background:white; border-radius:12px; padding:11px 16px; line-height:1.7; box-shadow:0 1px 4px #12388109; font-size:16px; position:relative; }
.user .bubble { background:#d7e5ff; }
.bubble::before { content:''; position:absolute; left:-5px; top:15px; width:10px; height:10px; transform:rotate(45deg); background:inherit; }
.user .bubble::before { left:auto; right:-5px; }
time { display:block; margin-top:3px; }
.user time { text-align:right; }
.citation { padding:7px 10px; background:#f2f6ff; border-radius:6px; margin-top:9px; font-size:14px; }
.citation button,.inline,.ref,.product button,.citation .el-icon { color:var(--blue); font-size:14px; }
.citation button { margin-top:6px; overflow-wrap:anywhere; }
.inline { display:inline; }
.prompts { display:flex; gap:9px; padding:13px 16px; border-block:1px solid var(--line); overflow:auto; scrollbar-width:thin; }
.prompts button { border:1px solid #cbd8ef; padding:7px 12px; border-radius:20px; font-size:14px; white-space:nowrap; }
.prompts button:hover { border-color:var(--blue); }
footer { background:white; padding:15px; gap:12px; }
footer>div { flex:1; min-width:0; border:1px solid #d6dfed; border-radius:8px; height:53px; }
footer>div:focus-within { border-color:var(--blue); }
footer>div button { padding:0 12px; border-right:1px solid var(--line); color:#536584; }
textarea { resize:none; border:0; outline:0; color:inherit; min-width:0; flex:1; font-size:15px; line-height:22px; }
.send,.send:hover { color:white; background:var(--blue); padding:11px 17px; border-radius:6px; }
summary { cursor:pointer; list-style:none; }
summary::after { content:'⌄'; margin-left:auto; }
details:not([open]) summary::after { transform:rotate(-90deg); }
details[open] summary { border-bottom:1px solid var(--line); padding-bottom:7px; margin-bottom:10px; }
.info { line-height:2.13; font-variant-numeric:tabular-nums; }
.info div { overflow-wrap:anywhere; }
.product { display:flex; align-items:center; gap:14px; }
.product img { width:44%; border-radius:8px; }
.product div { flex:1; font-weight:600; }
.product strong { display:block; color:#ea363a; font-size:17px; margin-top:4px; }
.product button { width:100%; justify-content:center; margin-top:12px; }
.body { font-size:15px; line-height:1.85; max-height:60vh; }
@media(max-width:1400px){
 .columns { grid-template-columns:23% minmax(0,1fr) 24%; gap:9px; }
 section,details { padding:12px; }
 .qa,.bubble { font-size:14px; }
 .prompts { gap:5px; padding:12px 8px; }
 .prompts button { font-size:13px; padding:7px 8px; }
 .feed { padding:12px; }
 nav button { padding:0 6px; }
 .avatar { width:38px; height:38px; }
}
@media(max-width:1180px){
 .columns { height:auto; min-height:0; grid-template-columns:228px minmax(0,1fr); }
 main,.left { height:max(675px, calc(100dvh - 160px)); }
 .right { grid-column:1/-1; display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); align-items:start; }
}
@media(max-width:930px){
 .columns,.right { display:flex; flex-direction:column; }
 main { order:-1; height:max(530px,calc(100dvh - 155px)); }
 .left { height:auto; }
 .folders { max-height:240px; }
 header span { font-size:12px; }
 header h1 { flex:none; font-size:22px; }
}
@media(max-width:620px){
 header span,nav .el-icon,.history small { display:none; }
 header { height:52px; }
 nav,nav button { padding:0 3px; font-size:12px; gap:3px; }
 article { gap:7px; }
 .avatar { width:30px; height:30px; }
 .avatar .el-icon { font-size:26px; margin-top:5px; }
 .bubble { padding:8px; }
 footer { padding:8px; gap:6px; }
 footer>div button,.send { padding:8px; }
}
.agent { font-size:13px; color:#516b93; padding-block:10px; }
.agent small { color:#168469; font-size:12px; }
.agent h2 { font-size:15px; }
.agent div { margin-top:3px; }
.left { overflow:auto; scrollbar-width:thin; }
.library { min-height:200px; }
.switch { background:white; border-radius:8px; justify-content:space-evenly; }
.trace-panel { flex:1; overflow:auto; }
.trace-link,.feedback { font-size:12px; color:#516e98; margin:6px 0; }
.trace-link,.feedback .chosen { color:var(--blue); }
.feedback { display:flex; gap:10px; flex-wrap:wrap; }
.info span { overflow-wrap:anywhere; }
@media(max-width:1180px){ .right:has(.switch) { display:flex; align-items:stretch; } }
footer>div button.bound, footer>div button:hover { color:var(--blue); }
footer>div button .el-icon {font-size:18px;}
.mode { padding: 8px 14px; color:#245ba7; background:#ecf3ff; font-size:13px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; flex:none; }
.tools details { padding:10px 0 0; }
.tools summary { font-size:13px; color:#536584; }
.history .el-select { margin:10px 0; }
.left > section { flex-shrink:0; }
</style>

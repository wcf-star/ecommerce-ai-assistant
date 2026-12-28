<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ArrowRight, Box, ChatDotRound, Clock, Document, FolderOpened, Link, Notebook,
  Paperclip, Plus, Position, Refresh, Tickets, Tools, UserFilled, Van, PriceTag,
} from '@element-plus/icons-vue'
import { fetchKnowledgeData, searchKnowledge } from '../api/knowledge'
import { demoAnswer, demoProduct, example, prompts, tools } from './chatDemo'

const historyKey = 'qa.sessions.v1'
function restore() {
  try { return JSON.parse(localStorage.getItem(historyKey) || '[]') } catch { return [] }
}
const sessions = ref([...restore(), example()])
const current = ref(sessions.value.at(-1))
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
const product = computed(() => references.value.find(r => r.taskId))
const folders = computed(() => library.value.map(group => ({
  ...group, docs: group.docs.filter(d => (group.name + d.title + d.content).toLowerCase().includes(query.value.trim().toLowerCase())),
})).filter(g => !query.value.trim() || g.docs.length))

async function refresh() {
  loading.value = true
  try {
    const { categories, documents } = await fetchKnowledgeData()
    library.value = categories.map(group => {
      const names = [group.name, ...group.children.map(c => c.name)]
      return { name: group.name, docs: documents.filter(d => d.status === 'active' && names.includes(d.category)) }
    })
  } catch { ElMessage.error('知识库加载失败，请点击更新重试') }
  finally { loading.value = false }
}
onMounted(refresh)

function show(source, demo = current.value.demo) {
  modal.value = { title: source.title, text: source.content || source.text, demo }
}
function scroll() {
  nextTick(() => { if (feed.value) feed.value.scrollTop = feed.value.scrollHeight })
}
function select(session) {
  current.value = session
  historyOpen.value = false
  draft.value = ''
  scroll()
}
function create() {
  const start = Date.now()
  const session = { id: 'CS' + start, start, messages: [] }
  sessions.value = sessions.value.filter(s => s.messages.length)
  sessions.value.unshift(session)
  select(sessions.value[0])
}
async function send(value) {
  const question = value.trim()
  if (!question || busy.value) return
  if (question.length > 200) return ElMessage.warning('问题请控制在 200 字以内')
  const s = current.value
  const asked = s.demo ? s.messages.at(-1).time + 60000 : Date.now()
  s.messages.push({ user: true, text: question, time: asked })
  busy.value = true
  draft.value = ''
  scroll()
  let reply
  try {
    if (s.demo) reply = demoAnswer(question)
    else {
      const { items } = await searchKnowledge(question)
      const hits = items.slice(0, 3)
      reply = {
        text: hits.length ? hits.map(h => h.snippet).join('\n\n') : '已生效的知识中没有找到相关说明，请补充商品名称或换个关键词。',
        sources: hits.map(h => ({ id: h.id, title: h.title, text: h.snippet, taskId: h.taskId })),
      }
    }
  } catch { reply = { text: '知识库暂时无法连接，请稍后重试。' } }
  s.messages.push({ ...reply, time: s.demo ? asked + 2000 : Date.now() })
  busy.value = false
  if (!s.demo) {
    try { localStorage.setItem(historyKey, JSON.stringify(sessions.value.filter(item => !item.demo))) }
    catch { ElMessage.warning('浏览器无法保存本次记录') }
  }
  scroll()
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
    send(draft.value)
  }
}
</script>

<template>
  <div class="qa">
    <header><h1>智能问答</h1><span>基于 RAG 知识库，为您提供专业的电商运营咨询与问题解答</span></header>
    <div class="columns">
      <aside class="left">
        <section class="library">
          <h2><el-icon><Notebook /></el-icon>知识库<button @click="refresh" :disabled="loading"><el-icon :class="{ 'is-loading': loading }"><Refresh /></el-icon>更新</button></h2>
          <el-input v-model="query" clearable placeholder="搜索知识库内容..." />
          <div class="folders">
            <button v-for="g in folders" :key="g.name" @click="modal = { title: g.name, docs: g.docs }">
              <el-icon><FolderOpened /></el-icon>{{ g.name }}<small>{{ g.docs.length }} 篇</small><el-icon><ArrowRight /></el-icon>
            </button>
            <p v-if="!folders.length && !loading">暂无匹配文档</p>
          </div>
        </section>
        <section class="tools">
          <h2><el-icon><Tools /></el-icon>常用工具<small>演示数据</small></h2>
          <button v-for="(tool,i) in tools" :key="tool.title" @click="show(tool,true)">
            <el-icon><component :is="toolIcons[i]" /></el-icon>{{ tool.title }}<el-icon><ArrowRight /></el-icon>
          </button>
        </section>
        <section class="stats">
          <h2>今日对话统计<small>演示数据</small><button @click="show({title:'今日对话统计',text:'今日共 48 次对话，44 次已解决，4 次待跟进。平均响应时间为 1.2 分钟。'},true)">查看更多 ›</button></h2>
          <div><span><b>48</b>对话总数</span><span><b>92%</b>解决率</span><span><b>1.2 <small>分钟</small></b>平均响应</span></div>
        </section>
      </aside>

      <main>
        <nav>
          <button :class="{ active: !historyOpen }" @click="historyOpen = false; scroll()"><el-icon><ChatDotRound /></el-icon>与客服对话</button>
          <button :class="{ active: historyOpen }" @click="historyOpen = true"><el-icon><Clock /></el-icon>会话记录</button>
          <button class="new" :disabled="busy" @click="create"><el-icon><Plus /></el-icon>新建会话</button>
        </nav>
        <div v-if="historyOpen" class="history">
          <p>此浏览器中的会话记录</p>
          <button v-for="s in sessions" :key="s.id" :disabled="busy" @click="select(s)">
            <span>{{ s.demo ? '【演示】' : '' }}{{ s.messages[0]?.text || '新会话' }}</span><small>{{ date(s.start) }} {{ time(s.start) }}</small><el-icon><ArrowRight /></el-icon>
          </button>
        </div>
        <template v-else>

          <div v-if="current.demo" class="demo">演示会话 · 新建会话可查询实际知识库</div>
          <div ref="feed" class="feed" aria-live="polite">
            <div v-if="!current.messages.length" class="welcome"><el-icon><ChatDotRound /></el-icon><h2>有什么可以帮您？</h2>输入商品名或问题，查看已生效的知识片段与来源。</div>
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
                <div class="bubble">{{ m.text }}<template v-if="m.inline"><button class="inline" @click="show(m.sources[0])">【{{ m.sources[0].title }}】</button>。</template>
                  <div v-else-if="m.sources?.length" class="citation">
                    <div><el-icon><Document /></el-icon>引用来源：</div>
                    <button v-for="r in m.sources" :key="r.id || r.title" @click="show(r)">{{ r.title }}<el-icon><Link /></el-icon></button>
                  </div>
                </div>
                <time>{{ time(m.time) }}</time>
              </div>
            </article>
            <p v-if="busy">正在检索知识库…</p>
          </div>
          <div class="prompts"><button v-for="q in prompts" :key="q" :disabled="busy" @click="send(q)">{{ q }}</button></div>
          <footer>
            <div><button title="将 TXT 或 MD 文本添加到问题" aria-label="添加文本" @click="fileInput.click()"><el-icon><Paperclip /></el-icon></button>
              <input ref="fileInput" hidden type="file" accept=".txt,.md" @change="attach" />
              <textarea v-model="draft" rows="1" maxlength="200" placeholder="请输入您的问题..." @keydown.enter="enter"></textarea>
            </div>
            <button class="send" :disabled="busy" @click="send(draft)"><el-icon><Position /></el-icon>发送</button>
          </footer>
        </template>
      </main>

      <aside class="right">
        <details open>
          <summary>对话信息</summary>
          <div class="info">
            <div>会话编号： {{ current.id }}</div>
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
          <button v-else-if="product" class="ref" @click="show(product)">{{ product.title.split(' · ')[0] }}<el-icon><ArrowRight /></el-icon></button>
          <p v-else>暂无关联商品</p>
        </details>
        <details open class="refs">
          <summary><el-icon><Notebook /></el-icon>知识引用</summary>
          <button v-for="r in references" :key="r.id || r.title" class="ref" @click="show(r)"><el-icon><Document /></el-icon>{{ r.title }}<el-icon><Link /></el-icon></button>
          <p v-if="!references.length">暂无知识引用</p>
        </details>
      </aside>
    </div>
    <el-dialog :model-value="!!modal" :title="modal?.title" width="min(520px, 92vw)" @close="modal = null">
      <template v-if="modal">
        <el-tag v-if="modal.demo">演示数据</el-tag>
        <p class="body">{{ modal.text }}</p>
        <button class="ref" v-for="d in modal.docs" :key="d.id" @click="show(d,false)">{{ d.title }}<el-icon><ArrowRight /></el-icon></button>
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
</style>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { Bell, ChatDotRound, CircleCheck, Clock, Refresh } from '@element-plus/icons-vue'
import { notificationsApi } from '../api/agent'

const route = useRoute()
const router = useRouter()
const visible = ref(false)
const rows = ref([])
const tab = ref('全部')
const loading = ref(false)
const failed = ref(false)
const storage = 'orca.notifications.read.v1'
function readIds() {
  try { return new Set(JSON.parse(localStorage.getItem(storage) || '[]')) }
  catch { return new Set() }
}
const seen = ref(readIds())
const unread = computed(() => rows.value.filter(r => !seen.value.has(r.id)))
const filtered = computed(() => tab.value === '未读' ? unread.value :
  tab.value === '待处理' ? rows.value.filter(r => r.actionable) : rows.value)
function mark(items) {
  const ids = new Set([...seen.value, ...readIds(), ...items.map(r => r.id)])
  seen.value = new Set(rows.value.filter(r => ids.has(r.id)).map(r => r.id))
  try { localStorage.setItem(storage, JSON.stringify([...seen.value])) } catch { /* 本次会话仍保留已读 */ }
}
async function refresh() {
  if (loading.value || document.hidden) return
  loading.value = true
  try {
    rows.value = (await notificationsApi()).data
    failed.value = false
  } catch { failed.value = true }
  finally { loading.value = false }
}
function visit(row) {
  mark([row])
  visible.value = false
  router.push({name: row.target, query: { notice: row.record }})
}
function sync(event) {
  if (event.key === storage) seen.value = readIds()
}
let timer
onMounted(() => {
  refresh()
  timer = setInterval(refresh, 30000)
  window.addEventListener('storage', sync)
  window.addEventListener('notifications-changed', refresh)
  document.addEventListener('visibilitychange', refresh)
})
onUnmounted(() => {
  clearInterval(timer)
  window.removeEventListener('storage', sync)
  window.removeEventListener('notifications-changed', refresh)
  document.removeEventListener('visibilitychange', refresh)
})
watch(() => route.path, refresh)
</script>

<template>
  <el-popover v-model:visible="visible" trigger="click" placement="bottom-end" :width="'min(400px, 94vw)'"
    :popper-style="{ padding: 0, borderRadius: '14px', overflow: 'hidden' }" @show="refresh">
    <template #reference>
      <button class="notification-button" aria-label="通知" :aria-expanded="visible">
        <el-icon><Bell /></el-icon>
        <span v-if="unread.length" class="badge">{{ unread.length > 99 ? '99+' : unread.length }}</span>
      </button>
    </template>
    <section class="notices" @keydown.esc="visible = false">
      <header><strong>通知中心</strong>
        <button aria-label="刷新通知" @click="refresh"><el-icon :class="{ 'is-loading': loading }"><Refresh /></el-icon></button>
        <button :disabled="!unread.length" @click="mark(rows)">全部已读</button>
      </header>
      <nav><button v-for="t in ['全部','未读','待处理']" :key="t" :class="{active:t===tab}" @click="tab=t">
        {{ t }}{{ t === '未读' ? ' (' + unread.length + ')' : '' }}
      </button></nav>
      <button v-if="failed" class="retry" @click="refresh">更新失败，点击重试</button>
      <div :key="tab" class="feed">
        <button v-for="r in filtered" :key="r.id" class="row" :class="{fresh:!seen.has(r.id)}" @click="visit(r)">
          <el-icon :class="{ok:!r.actionable, chat:r.target==='chat'}"><component :is="r.target==='chat'?ChatDotRound:r.actionable?Clock:CircleCheck" /></el-icon>
          <div><div class="meta"><b>{{ r.label }}</b><time>{{ r.time.slice(5,16) }}</time></div>
            <strong>{{ r.title }}</strong><small>{{ r.detail }}</small>
          </div>
        </button>
        <el-empty v-if="!filtered.length && !failed" :image-size="64" :description="loading ? '加载中…' : tab==='未读' ? '消息已全部读完' : tab==='待处理' ? '暂无待处理事项' : '暂无通知'" />
      </div>
    </section>
  </el-popover>
</template>

<style scoped>
.notification-button .badge { width:auto; min-width:18px; height:18px; padding:0 4px; border-radius:12px; right:-4px; }
.notices { color:#203659; font-size:14px; }
.notices button { border:0; cursor:pointer; padding:0; background:none; font:inherit; color:#2866cb; }
.notices button:disabled { color:#96a4b9; cursor:default; }
header,nav,.meta { display:flex; align-items:center; gap:12px; }
header { padding:18px 18px 10px; }
header strong { font-size:18px; }
header button:last-child,time { margin-left:auto; }
nav { padding:0 18px; gap:24px; border-bottom:1px solid #e5edf9; }
nav button { color:#677892; padding:8px 0; border-bottom:3px solid transparent; }
nav .active { color:#226be3; border-color:currentColor; font-weight:700; }
.feed { max-height:min(460px,60vh); overflow:auto; }
.notices .row { width:100%; text-align:left; display:flex; gap:12px; padding:14px 18px; border-bottom:1px solid #edf1f8; color:inherit; }
.row>div { flex:1; min-width:0; }
.row>.el-icon { background:#fff3df; color:#be7615; border-radius:10px; width:34px; height:34px; font-size:19px; }
.row>.ok { color:#198466; background:#def7ef; }
.row>.chat { color:#246aea; background:#dfebff; }
.notices .fresh { background:#f6faff; }
.fresh b::after { content:''; display:inline-block; width:7px; height:7px; margin:0 0 2px 7px; background:#2671ec; border-radius:50%; }
.row strong,small { display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; margin-top:4px; font-weight:500; }
time,small { font-size:12px; color:#697d98; }
.notices .row:hover { background:#ecf4ff; }
.notices .retry { width:100%; padding:12px; }
</style>

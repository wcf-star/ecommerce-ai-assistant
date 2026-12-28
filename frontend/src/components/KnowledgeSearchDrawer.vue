<script setup>
import { ref, watch } from 'vue'
import { Search, Document } from '@element-plus/icons-vue'
import { searchKnowledge } from '../api/knowledge'

const visible = defineModel({ type: Boolean })
defineEmits(['detail'])
const question = ref('')
const items = ref(null)
const busy = ref(false)
const error = ref('')
let request = 0

watch([visible, question], () => {
  request++
  items.value = null
  busy.value = false
  error.value = ''
})

async function search() {
  if (!question.value.trim() || busy.value) return
  const id = ++request
  busy.value = true
  error.value = ''
  items.value = null
  try {
    const result = await searchKnowledge(question.value.trim())
    if (request === id) items.value = result.items
  } catch {
    if (request === id) error.value = '检索失败，请检查服务连接后重试'
  } finally {
    if (request === id) busy.value = false
  }
}
</script>

<template>
  <el-drawer v-model="visible" append-to-body size="min(480px, 100vw)" title="检索测试" class="knowledge-test">
    <template #header="{ titleId }">
      <h2 :id="titleId">检索测试</h2>
    </template>
    <div class="panel">
      <p>检索全部已生效文档，查看匹配的知识片段及来源</p>
      <label for="test-query">输入问题</label>
      <el-input id="test-query" v-model="question" type="textarea" :rows="3" resize="none"
        maxlength="200" show-word-limit placeholder="例如，这款无线蓝牙耳机的续航时间是多久？"
        @keydown.ctrl.enter.prevent="search" />
      <div class="actions">
        <el-button type="primary" size="large" :icon="Search" :disabled="!question.trim()" :loading="busy" @click="search">开始检索</el-button>
      </div>
      <section aria-live="polite">
        <header><h3>检索结果</h3><span v-if="items">{{ items.length === 20 ? '展示前 20 条' : '共找到 ' + items.length + ' 条相关内容' }}</span></header>
        <el-alert v-if="error" type="error" :title="error" :closable="false" show-icon />
        <el-skeleton v-else-if="busy" animated :rows="4" />
        <el-empty v-else-if="!items?.length" :image-size="82" :description="items ? '未找到相关内容，请尝试商品名或关键词' : '输入问题后点击「开始检索」'" />
        <button v-for="(item, i) in items" :key="item.id" class="hit" @click="$emit('detail', item)">
          <span class="line"><b>{{ i + 1 }}</b><strong>{{ item.title }}</strong><small>文本相似度 <em>{{ item.score.toFixed(2) }}</em></small></span>
          <span class="excerpt">{{ item.snippet }}</span>
          <span class="meta"><el-icon><Document /></el-icon>来源：{{ item.category }}<i />类型：{{ item.source }}</span>
        </button>
      </section>
    </div>
  </el-drawer>
</template>

<style scoped>
:global(.knowledge-test.el-drawer) { --el-drawer-padding-primary: 24px; }
:global(.knowledge-test .el-drawer__header) { margin-bottom: 0; padding-bottom: 8px; }
:global(.knowledge-test .el-drawer__body) { padding-top: 0; }
h2, h3, p { margin: 0; }
h2 { color: #122345; font-size: 23px; }
.panel { color: #162849; font-size: 15px; }
p, header span, small, .meta { color: #5c6f91; font-size: 14px; }
p { line-height: 1.6; margin-bottom: 22px; }
label, h3 { font-weight: 700; font-size: 18px; }
label { display: block; margin-bottom: 9px; }
.panel :deep(textarea) { padding: 10px 13px 24px; color: #142647; font-size: 16px; border-radius: 9px; }
.actions { text-align: right; padding: 15px 0 21px; border-bottom: 1px solid #e2e9f5; }
.actions button { background: #3065f5; border: none; border-radius: 8px; font-size: 16px; }
.actions button:disabled { opacity: .55; }
header, .line, .meta { display: flex; align-items: center; gap: 8px; }
header { justify-content: space-between; margin: 20px 0 16px; }
.hit { cursor: pointer; display: block; width: 100%; margin-bottom: 13px; padding: 14px; background: white; border: 1px solid #d9e4fa; border-radius: 12px; text-align: left; font: inherit; color: inherit; overflow-wrap: anywhere; }
.hit:hover { border-color: #7ca1ff; box-shadow: 0 3px 12px #3264f511; }
.line { flex-wrap: wrap; }
b { background: linear-gradient(145deg,#81a4ff,#3568f6); color: white; border-radius: 5px; min-width: 26px; line-height: 25px; text-align: center; }
strong { flex: 1 1 128px; font-size: 16px; }
small { margin-left: auto; }
em { color: #1d3563; font: bold 16px sans-serif; }
.excerpt { display: block; white-space: pre-wrap; background: #eff4ff; border-radius: 8px; margin: 11px 0; padding: 9px 13px; line-height: 1.6; }
.meta { flex-wrap: wrap; gap: 5px; }
i:not(.el-icon) { height: 13px; border-left: 1px solid #cad6ea; margin: 0 9px; }
</style>

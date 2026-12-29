<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowRight, Close, Document } from '@element-plus/icons-vue'
import { fetchPageStrategyAttachments, removePageStrategyAttachment } from '../api/strategy'
import { renderStrategyMarkdown } from '../utils/marketStrategy'

const route = useRoute()
const attachments = ref([])
const selectedAttachment = ref(null)
const dialogVisible = ref(false)
const loading = ref(false)

const routePage = computed(() => ['materials', 'review', 'knowledge', 'chat'].includes(route.name) ? route.name : null)
const renderedMarkdown = computed(() => selectedAttachment.value
  ? renderStrategyMarkdown(selectedAttachment.value.markdown)
  : '')

async function loadAttachments() {
  if (!routePage.value) {
    attachments.value = []
    return
  }
  loading.value = true
  try {
    const page = routePage.value
    const rows = await fetchPageStrategyAttachments(page)
    if (routePage.value === page) attachments.value = rows
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '已添加的策略加载失败')
  } finally {
    loading.value = false
  }
}

function openReport(attachment) {
  selectedAttachment.value = attachment
  dialogVisible.value = true
}

async function removeAttachment(attachment) {
  try {
    await removePageStrategyAttachment(attachment.id)
    attachments.value = attachments.value.filter((item) => item.id !== attachment.id)
    ElMessage.success('已从当前页面移除策略')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '移除策略失败')
  }
}

watch(routePage, loadAttachments)
onMounted(() => {
  loadAttachments()
  window.addEventListener('strategy-attachments-changed', loadAttachments)
})
onUnmounted(() => window.removeEventListener('strategy-attachments-changed', loadAttachments))
</script>

<template>
  <section v-if="routePage && attachments.length" class="strategy-attachment-notice" aria-label="已添加的市场策略">
    <div class="notice-icon"><el-icon><Document /></el-icon></div>
    <div class="notice-copy">
      <strong>已添加 {{ attachments.length }} 份市场策略</strong>
      <span>{{ attachments.map((item) => item.title).join('、') }}</span>
    </div>
    <div class="notice-actions">
      <el-button text type="primary" @click="openReport(attachments[0])">
        查看策略<el-icon><ArrowRight /></el-icon>
      </el-button>
      <el-button text aria-label="移除策略" @click="removeAttachment(attachments[0])">
        <el-icon><Close /></el-icon>
      </el-button>
    </div>
  </section>

  <el-dialog v-model="dialogVisible" :title="selectedAttachment?.title" width="min(920px, 94vw)" class="strategy-attachment-dialog">
    <article class="strategy-markdown-body" v-html="renderedMarkdown"></article>
  </el-dialog>
</template>

<style scoped>
.strategy-attachment-notice {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 12px;
  margin: 0 0 14px;
  padding: 11px 14px;
  border: 1px solid #cfe1ff;
  border-radius: 10px;
  background: #f5f9ff;
}

.notice-icon {
  display: grid;
  width: 36px;
  height: 36px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 9px;
  background: #e4efff;
  color: #347bdd;
  font-size: 19px;
}

.notice-copy {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
}

.notice-copy strong {
  color: #254778;
  font-size: 14px;
}

.notice-copy span {
  overflow: hidden;
  color: #647792;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.notice-actions {
  display: flex;
  flex: 0 0 auto;
  align-items: center;
}

.strategy-markdown-body {
  max-height: min(68vh, 760px);
  overflow: auto;
}

.strategy-markdown-body :deep(h1),
.strategy-markdown-body :deep(h2),
.strategy-markdown-body :deep(h3) {
  color: #213e70;
}

.strategy-markdown-body :deep(table) {
  width: 100%;
  border-collapse: collapse;
}

.strategy-markdown-body :deep(th),
.strategy-markdown-body :deep(td) {
  padding: 8px 10px;
  border: 1px solid #dce5f2;
  text-align: left;
}

@media (max-width: 600px) {
  .strategy-attachment-notice {
    align-items: flex-start;
    gap: 8px;
    padding: 9px;
  }

  .notice-actions {
    align-self: center;
  }
}
</style>

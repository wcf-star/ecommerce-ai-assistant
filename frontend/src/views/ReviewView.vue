<script setup>
import { usePageRefresh } from '../api/client'
import { useRoute, useRouter } from 'vue-router'
const route = useRoute()
const router = useRouter()
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  CircleCheckFilled,
  Clock,
  Document,
  EditPen,
  FullScreen,
  Picture,
  Refresh,
  Search,
  WarningFilled,
} from '@element-plus/icons-vue'
import { fetchDetails, fetchReviewItems, act } from '../api/review'

const reviewTabs = [
  { id: 'pending_review', label: '待审核' },
  { id: 'reviewing', label: '审核中' },
  { id: 'approved', label: '已通过' },
  { id: 'rejected', label: '已驳回' },
  { id: 'draft', label: '草稿箱' },
  { id: 'all', label: '全部' },
]
const categories = computed(() => ['全部分类', ...new Set(items.value.map((item) => item.category))])
const actor = ref(localStorage.getItem('workflow-actor') || '')
const details = ref(null)
const fields = {
  title: '商品标题',
  position: '核心定位',
  concept: '定位说明',
  audience: '目标人群',
  priceRange: '建议价格',
  highlights: '核心卖点',
  sellingPoints: '卖点文案',
  detail: '详情页提纲',
  instructions: '使用说明',
  parameters: '商品参数',
  faq: '常见问题',
}

function display(value) {
  if (!Array.isArray(value)) return value || '未提供'
  return value
    .map((x) => (typeof x === 'string' ? x : x.label ? `${x.label}：${x.value}` : `${x.question}　${x.answer}`))
    .join('\n')
}

const activeTab = ref('pending_review')
const categoryFilter = ref('全部分类')
const dateRange = ref([])
const keyword = ref('')
const items = ref([])
const auditEvents = computed(() => details.value?.events || [])
const selectedRow = ref(null)
const currentPage = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const drawerOpen = ref(false)
const drawerFullscreen = ref(false)
const drawerTab = ref('product')
const reviewComment = ref('')
const rejectDialog = ref(false)
const rejectReason = ref('')
const editingItem = ref(null)
const editDialog = ref(false)
const fullContentDialog = ref(false)

const tabCounts = computed(() => {
  const counts = { pending_review: 0, reviewing: 0, approved: 0, rejected: 0, draft: 0 }
  for (const item of items.value) {
    if (counts[item.status] !== undefined) counts[item.status] += 1
  }
  return counts
})

const filteredItems = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  const dateStart = dateRange.value?.[0] ? new Date(dateRange.value[0]).setHours(0, 0, 0, 0) : null
  const dateEnd = dateRange.value?.[1] ? new Date(dateRange.value[1]).setHours(23, 59, 59, 999) : null
  return items.value.filter((item) => {
    const matchesTab = activeTab.value === 'all' || item.status === activeTab.value
    const matchesCategory = categoryFilter.value === '全部分类' || item.category === categoryFilter.value
    const matchesKeyword = !query || `${item.name} ${item.summary}`.toLowerCase().includes(query)
    const created = new Date(String(item.createdAt).replace(' ', 'T')).getTime()
    const matchesDate = (!dateStart || created >= dateStart) && (!dateEnd || created <= dateEnd)
    return matchesTab && matchesCategory && matchesKeyword && matchesDate
  })
})

const visibleItems = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredItems.value.slice(start, start + pageSize.value)
})

const productData = computed(() => selectedRow.value?.data || {})
const drawerSize = computed(() => (drawerFullscreen.value ? '92%' : '480px'))

async function loadData(keepSelectionId = null) {
  loading.value = true
  try {
    items.value = await fetchReviewItems()
    const keepId = keepSelectionId ?? selectedRow.value?.id
    if (keepId != null) {
      selectedRow.value = items.value.find((item) => item.id === keepId) ?? null
      if (!selectedRow.value) closeDrawer()
    }
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '审核数据加载失败')
  } finally {
    loading.value = false
  }
}

function chooseTab(tab) {
  activeTab.value = tab
  currentPage.value = 1
}

function search() {
  currentPage.value = 1
}

function resetFilters() {
  keyword.value = ''
  categoryFilter.value = '全部分类'
  dateRange.value = []
  currentPage.value = 1
}

function closeDrawer() {
  drawerOpen.value = false
  drawerFullscreen.value = false
  drawerTab.value = 'product'
  reviewComment.value = ''
}

function openDrawer(item) {
  selectedRow.value = item
  drawerTab.value = 'product'
  reviewComment.value = item.reason || ''
  drawerOpen.value = true
}

async function loadDetails(row) {
  details.value = null
  if (!row) return
  try {
    const result = await fetchDetails(row.id)
    if (selectedRow.value?.id !== row.id) return
    if (result.revision !== row.revision) {
      ElMessage.warning('任务已更新，请刷新')
      return
    }
    details.value = result
  } catch {
    ElMessage.error('审核依据加载失败，请刷新')
  }
}

watch([selectedRow, drawerOpen], ([row, open]) => {
  if (open && row) loadDetails(row)
})

async function changeStatus(item, action, content, reason, { keepDrawer = true } = {}) {
  if (!actor.value.trim()) return ElMessage.warning('请先填写操作人')
  if (loading.value) return
  loading.value = true
  localStorage.setItem('workflow-actor', actor.value.trim())
  try {
    const result = await act(item, {
      action,
      actor: actor.value.trim(),
      content,
      reason,
    })
    rejectDialog.value = false
    editDialog.value = false
    await loadData(item.id)
    chooseTab(result.status)
    const updated = items.value.find((row) => row.id === item.id) ?? null
    selectedRow.value = updated
    if (keepDrawer && updated) {
      drawerOpen.value = true
      currentPage.value = Math.max(
        1,
        Math.ceil((filteredItems.value.findIndex((row) => row.id === item.id) + 1) / pageSize.value),
      )
    } else {
      closeDrawer()
    }
    ElMessage.success(action === 'approve' ? '已通过并同步至知识库' : '操作已保存')
  } catch (error) {
    const message = error.response?.data?.detail
    ElMessage.error(typeof message === 'string' ? message : '操作失败，请检查必填内容和长度')
  } finally {
    loading.value = false
  }
}

async function startReview(item) {
  if (!actor.value.trim()) {
    openDrawer(item)
    ElMessage.warning('请先填写操作人，再确认开始审核')
    return
  }
  await changeStatus(item, 'start')
}

function continueReview(item) {
  openDrawer(item)
}

function openReject() {
  if (!selectedRow.value) return
  rejectReason.value = reviewComment.value.trim()
  rejectDialog.value = true
}

function submitReject() {
  if (!rejectReason.value.trim()) return ElMessage.warning('请填写驳回原因')
  reviewComment.value = rejectReason.value.trim()
  changeStatus(selectedRow.value, 'reject', undefined, rejectReason.value.trim())
}

function approveReview() {
  if (!selectedRow.value) return
  changeStatus(selectedRow.value, 'approve')
}

function openEdit(item = selectedRow.value) {
  if (!item) return
  editingItem.value = JSON.parse(JSON.stringify(item))
  editDialog.value = true
}

function saveEdit() {
  const item = editingItem.value
  changeStatus(item, item.status === 'approved' ? 'revise' : 'edit', item.data)
}

function statusLabel(status) {
  return reviewTabs.find((tab) => tab.id === status)?.label || status
}

function formatSubmitTime(value) {
  if (!value) return '-'
  const text = String(value)
  return text.length >= 16 ? text.slice(5, 16) : text
}

function productMeta(item) {
  const category = item.category || '未分类'
  return `${category} | 版本: V${item.version ?? 1}`
}

async function followNotice() {
  const id = route.query.notice
  await loadData()
  if (!id || id !== route.query.notice) return
  const row = items.value.find(item => String(item.id) === id)
  if (row) {
    chooseTab(row.status)
    openDrawer(row)
  } else ElMessage.warning('该审核任务已不存在')
  router.replace({ path: route.path, query: { ...route.query, notice: undefined } })
}
onMounted(followNotice)
watch(() => route.query.notice, id => { if (id && route.name === 'review') followNotice() })
usePageRefresh('review', () => { if (!route.query.notice) loadData() })
</script>

<template>
  <section class="review-page">
    <header class="review-heading">
      <div>
        <h1>审核中心</h1>
        <p>审核 AI 生成的商品资料，确认后同步至知识库</p>
      </div>
    </header>

    <section class="review-card review-workspace">
      <nav class="review-tabs" aria-label="审核状态">
        <button
          v-for="tab in reviewTabs"
          :key="tab.id"
          :class="{ active: activeTab === tab.id }"
          @click="chooseTab(tab.id)"
        >
          {{ tab.label }}
          <span v-if="tab.id !== 'all' && tabCounts[tab.id]"> {{ tabCounts[tab.id] }}</span>
        </button>
      </nav>

      <div class="review-filters">
        <el-input
          v-model="keyword"
          class="keyword-filter"
          clearable
          placeholder="搜索商品名称"
          @keyup.enter="search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="categoryFilter" class="category-filter" @change="search">
          <el-option v-for="category in categories" :key="category" :label="category" :value="category" />
        </el-select>
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="提交时间"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          class="date-filter"
          @change="search"
        />
        <div class="filter-buttons">
          <el-button type="primary" class="search-button" @click="search">查询</el-button>
          <el-button class="reset-button" @click="resetFilters">重置</el-button>
        </div>
        <div class="review-actions">
          <span><el-icon><Clock /></el-icon>待处理 {{ tabCounts.pending_review }} 项</span>
          <el-button :loading="loading" @click="loadData()"><el-icon><Refresh /></el-icon>刷新</el-button>
        </div>
      </div>

      <div class="review-table-wrap">
        <div class="review-table-scroll list-viewport">
          <table class="review-table">
            <thead>
              <tr>
                <th class="review-product-col">商品信息</th>
                <th class="date-col">提交时间</th>
                <th class="status-col">审核状态</th>
                <th class="review-actions-col">操作</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in visibleItems"
                :key="item.id"
                :class="{ selected: drawerOpen && selectedRow?.id === item.id }"
              >
                <td>
                  <div class="review-product">
                    <div class="review-product-image"><el-icon><Picture /></el-icon></div>
                    <div class="review-product-copy">
                      <strong>{{ item.name }}</strong>
                      <span>{{ productMeta(item) }}</span>
                    </div>
                  </div>
                </td>
                <td class="date-cell date-col">{{ formatSubmitTime(item.createdAt) }}</td>
                <td class="status-col">
                  <span class="review-status" :class="`status-${item.status}`">
                    <el-icon v-if="item.status === 'pending_review' || item.status === 'reviewing'"><Clock /></el-icon>
                    <el-icon v-else-if="item.status === 'approved'"><CircleCheckFilled /></el-icon>
                    <el-icon v-else><WarningFilled /></el-icon>
                    {{ statusLabel(item.status) }}
                  </span>
                </td>
                <td class="row-actions">
                  <button
                    v-if="item.status === 'pending_review'"
                    class="text-action"
                    @click="startReview(item)"
                  >
                    开始审核
                  </button>
                  <button
                    v-else-if="item.status === 'reviewing'"
                    class="text-action"
                    @click="continueReview(item)"
                  >
                    继续审核
                  </button>
                  <button
                    v-else-if="['draft', 'rejected'].includes(item.status)"
                    class="text-action"
                    @click="continueReview(item)"
                  >
                    重新提交
                  </button>
                  <button
                    v-else-if="item.status === 'approved'"
                    class="text-action"
                    @click="continueReview(item)"
                  >
                    创建新版本
                  </button>
                  <button v-else class="text-action" @click="continueReview(item)">查看详情</button>
                </td>
              </tr>
              <tr v-if="!visibleItems.length">
                <td colspan="4" class="empty-row">没有符合条件的审核记录</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="review-pagination">
          <span>共 {{ filteredItems.length }} 条</span>
          <el-pagination
            v-model:current-page="currentPage"
            v-model:page-size="pageSize"
            :page-sizes="[10, 20, 50]"
            :total="filteredItems.length"
            layout="prev, pager, next, sizes"
            size="small"
          />
        </div>
      </div>
    </section>

    <el-drawer
      v-model="drawerOpen"
      :size="drawerSize"
      :with-header="false"
      class="review-drawer"
      destroy-on-close
      @closed="closeDrawer"
    >
      <div v-if="selectedRow" class="drawer-panel">
        <header class="drawer-header">
          <h2>商品审核详情</h2>
          <button type="button" aria-label="全屏切换" @click="drawerFullscreen = !drawerFullscreen">
            <el-icon><FullScreen /></el-icon>
          </button>
        </header>

        <div class="drawer-summary">
          <div class="drawer-summary-image"><el-icon><Picture /></el-icon></div>
          <div class="drawer-summary-copy">
            <h3>{{ selectedRow.name }}</h3>
            <div class="drawer-summary-meta">
              <span class="review-status" :class="`status-${selectedRow.status}`">{{ statusLabel(selectedRow.status) }}</span>
              <span class="version-chip">V{{ selectedRow.version }}</span>
            </div>
          </div>
        </div>

        <div class="drawer-actor">
          <label>操作人</label>
          <el-input v-model="actor" maxlength="64" placeholder="请输入操作人姓名" />
        </div>

        <el-tabs v-model="drawerTab" class="drawer-tabs">
          <el-tab-pane label="商品资料" name="product">
            <section class="drawer-section">
              <h4>商品标题</h4>
              <p class="drawer-title-line">
                {{ productData.title || selectedRow.name }}
                <span
                  v-for="tag in productData.highlights?.slice(0, 3) || []"
                  :key="tag"
                  class="title-tag"
                >{{ tag }}</span>
              </p>
            </section>

            <section class="drawer-section">
              <h4>核心卖点</h4>
              <div class="tag-list">
                <span
                  v-for="tag in productData.highlights || []"
                  :key="tag"
                  class="sell-tag"
                >{{ tag }}</span>
                <span v-if="!(productData.highlights || []).length" class="empty-hint">暂无卖点</span>
              </div>
            </section>

            <section class="drawer-section">
              <h4>商品属性</h4>
              <div class="attr-grid">
                <div
                  v-for="(param, index) in productData.parameters || []"
                  :key="`${param.label}-${index}`"
                  class="attr-item"
                >
                  <span>{{ param.label }}</span>
                  <strong>{{ param.value }}</strong>
                </div>
                <p v-if="!(productData.parameters || []).length" class="empty-hint">暂无参数</p>
              </div>
            </section>

            <section class="drawer-section">
              <h4>审核意见</h4>
              <el-input
                v-model="reviewComment"
                type="textarea"
                :rows="4"
                maxlength="300"
                show-word-limit
                placeholder="请输入审核意见..."
              />
            </section>
          </el-tab-pane>

          <el-tab-pane label="审核依据" name="basis">
            <div v-if="details" class="evidence">
              <details
                v-for="(value, key) in {
                  原始参数: details.basis?.originalParams,
                  市场策略: details.basis?.marketStrategy,
                  竞品分析: details.basis?.analysisReport || details.basis?.competitorAnalysis,
                  竞品附件: details.basis?.files,
                  原始生成内容: details.basis?.generatedContent,
                }"
                :key="key"
                open
              >
                <summary>{{ key }}</summary>
                <pre>{{ value || '未记录' }}</pre>
              </details>
              <p>
                策略 ID {{ details.basis?.marketStrategyId || '未记录' }} · 分析 ID
                {{ details.basis?.analysisId || '未记录' }}
              </p>
              <h4>历史版本</h4>
              <p v-if="selectedRow.approvedVersion">最近通过的版本 · V{{ selectedRow.approvedVersion }}</p>
              <details v-for="v in details.versions" :key="v.version">
                <summary>V{{ v.version }} · {{ v.actor }} · {{ v.time }}</summary>
                <pre>{{ v.data }}</pre>
              </details>
            </div>
            <p v-else class="empty-hint">正在加载审核依据...</p>
            <el-button class="full-content-button" @click="fullContentDialog = true">
              <el-icon><Document /></el-icon>查看完整内容
            </el-button>
          </el-tab-pane>

          <el-tab-pane label="操作记录" name="events">
            <el-timeline v-if="auditEvents.length">
              <el-timeline-item
                v-for="event in auditEvents"
                :key="event.id"
                :timestamp="event.time"
                type="primary"
              >
                {{ event.content }}
              </el-timeline-item>
            </el-timeline>
            <p v-else class="empty-hint">暂无操作记录</p>
          </el-tab-pane>
        </el-tabs>

        <footer class="drawer-footer">
          <el-button @click="openEdit()">
            <el-icon><EditPen /></el-icon>编辑内容
          </el-button>
          <div class="drawer-footer-actions">
            <template v-if="selectedRow.status === 'pending_review'">
              <el-button type="primary" :loading="loading" @click="changeStatus(selectedRow, 'start')">
                确认开始审核
              </el-button>
            </template>
            <template v-else-if="selectedRow.status === 'reviewing'">
              <el-button class="reject-button" plain :loading="loading" @click="openReject">驳回</el-button>
              <el-button type="primary" :loading="loading" @click="approveReview">审核通过</el-button>
            </template>
            <template v-else-if="['draft', 'rejected'].includes(selectedRow.status)">
              <el-button type="primary" :loading="loading" @click="changeStatus(selectedRow, 'submit')">
                重新提交
              </el-button>
            </template>
            <template v-else-if="selectedRow.status === 'approved'">
              <el-button type="primary" @click="openEdit()">创建新版本</el-button>
            </template>
          </div>
        </footer>
      </div>
    </el-drawer>

    <el-dialog v-model="rejectDialog" title="驳回审核" width="460px">
      <p class="dialog-description">请说明驳回原因，便于后续修改商品资料。</p>
      <el-input
        v-model="rejectReason"
        type="textarea"
        :rows="4"
        maxlength="300"
        show-word-limit
        placeholder="请输入驳回原因"
      />
      <template #footer>
        <el-button @click="rejectDialog = false">取消</el-button>
        <el-button type="primary" @click="submitReject">确认驳回</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="editDialog" title="编辑商品资料" width="560px">
      <el-form v-if="editingItem" label-position="top">
        <el-form-item v-for="(label, key) in fields" :key="key" :label="label">
          <template v-if="Array.isArray(editingItem.data[key])">
            <div
              v-for="(v, i) in editingItem.data[key]"
              :key="i"
              style="display: flex; width: 100%; gap: 6px; margin-bottom: 6px"
            >
              <el-input v-if="typeof v === 'string'" v-model="editingItem.data[key][i]" type="textarea" autosize />
              <template v-else>
                <el-input v-for="(_, field) in v" :key="field" v-model="v[field]" type="textarea" autosize />
              </template>
              <el-button :disabled="editingItem.data[key].length === 1" @click="editingItem.data[key].splice(i, 1)">
                删除
              </el-button>
            </div>
            <el-button
              @click="
                editingItem.data[key].push(
                  key === 'faq' ? { question: '', answer: '' } : key === 'parameters' ? { label: '', value: '' } : '',
                )
              "
            >
              添加一行
            </el-button>
          </template>
          <el-input v-else v-model="editingItem.data[key]" type="textarea" autosize />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialog = false">取消</el-button>
        <el-button type="primary" @click="saveEdit">保存修改</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="fullContentDialog" title="商品资料完整内容" width="600px">
      <h3 class="full-content-title">{{ selectedRow?.name }}</h3>
      <div v-if="selectedRow" class="evidence">
        <p>任务 #{{ selectedRow.id }} · 草稿 #{{ selectedRow.draftId }} · V{{ selectedRow.version }}</p>
        <p v-if="selectedRow.reason">驳回原因：{{ selectedRow.reason }}</p>
        <section v-for="(label, key) in fields" :key="key">
          <h4>{{ label }}</h4>
          <pre>{{ display(selectedRow.data[key]) }}</pre>
        </section>
        <template v-if="details">
          <h3>生成依据</h3>
          <details
            v-for="(value, key) in {
              原始参数: details.basis?.originalParams,
              市场策略: details.basis?.marketStrategy,
              竞品分析: details.basis?.analysisReport || details.basis?.competitorAnalysis,
              竞品附件: details.basis?.files,
              原始生成内容: details.basis?.generatedContent,
            }"
            :key="key"
          >
            <summary>{{ key }}</summary>
            <pre>{{ value || '未记录' }}</pre>
          </details>
        </template>
      </div>
      <template #footer>
        <el-button type="primary" @click="fullContentDialog = false">关闭</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<style scoped>
.evidence {
  max-height: 55vh;
  overflow: auto;
  line-height: 1.65;
}

.evidence pre {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font: inherit;
}

.evidence summary {
  cursor: pointer;
  color: #2563eb;
  padding: 6px 0;
}

.review-page {
  max-width: 1720px;
  margin: 0 auto;
  color: var(--color-text);
  font-size: 15px;
  font-weight: 500;
}

.review-heading {
  position: relative;
  display: flex;
  min-height: clamp(88px, 6.76vw, 120px);
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  overflow: hidden;
  margin: -14px -22px 14px;
  padding: 10px 22px;
  background: #e4efff url('../assets/review-header.png') center top / 100% 100% no-repeat;
}

.review-heading h1 {
  margin: 0;
  color: var(--color-title);
  font-size: 30px;
  font-weight: 700;
  line-height: 1.3;
}

.review-heading p {
  margin: 4px 0 0;
  color: #5e6f8d;
  font-size: 15px;
}

.review-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.review-actions > span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #bd7d32;
  font-weight: 600;
}

.review-actions > span .el-icon {
  font-size: 18px;
}

.review-card {
  border: 1px solid var(--color-border);
  border-radius: 13px;
  background: #fff;
  box-shadow: 0 3px 12px rgba(37, 76, 133, 0.035);
}

.review-workspace {
  padding: 0 14px 14px;
}

.review-tabs {
  display: flex;
  height: 54px;
  align-items: stretch;
  gap: 20px;
  border-bottom: 1px solid #e8edf5;
}

.review-tabs button {
  position: relative;
  min-width: 100px;
  padding: 0 14px;
  border: 0;
  background: transparent;
  color: #354765;
  cursor: pointer;
  font: inherit;
  font-size: 16px;
  font-weight: 600;
}

.review-tabs button.active {
  color: #1769d2;
  font-weight: 700;
}

.review-tabs button.active::after {
  position: absolute;
  right: 0;
  bottom: -1px;
  left: 0;
  height: 3px;
  border-radius: 3px 3px 0 0;
  background: #3184e8;
  content: '';
}

.review-filters {
  display: flex;
  min-height: 76px;
  flex-wrap: wrap;
  align-items: center;
  gap: 9px;
  padding: 11px 4px;
}

.date-filter {
  width: 280px;
}

.category-filter {
  width: 142px;
}

.keyword-filter {
  min-width: 220px;
  flex: 1;
}

.search-button,
.reset-button {
  width: 78px;
}

.review-filters :deep(.el-input__wrapper),
.review-filters :deep(.el-select__wrapper),
.review-filters :deep(.el-date-editor) {
  min-height: 40px;
}

.review-table-wrap {
  min-width: 0;
  border: 1px solid #e4eaf3;
  border-radius: 10px;
  overflow: hidden;
}

.review-table-scroll {
  overflow-x: auto;
}

.review-table {
  width: 100%;
  min-width: 760px;
  border-collapse: collapse;
  color: #344563;
  font-size: 14px;
  text-align: left;
}

.review-table thead {
  height: 46px;
  background: #f1f4fb;
}

.review-table th {
  color: #273d62;
  font-size: 15px;
  font-weight: 700;
  white-space: nowrap;
}

.review-table td,
.review-table th {
  padding: 12px 14px;
}

.review-table tbody tr {
  border-bottom: 1px solid #edf0f5;
  transition: background-color 0.15s ease;
}

.review-table tbody tr:hover,
.review-table tbody tr.selected {
  background: #eef5ff;
}

.review-table tbody tr:last-child {
  border-bottom: 0;
}

.review-product-col {
  width: 46%;
  min-width: 280px;
}

.date-col {
  width: 18%;
  min-width: 120px;
}

.status-col {
  width: 16%;
  min-width: 110px;
}

.review-actions-col {
  width: 140px;
  min-width: 120px;
}

.date-cell,
.status-col {
  white-space: nowrap;
}

.review-product {
  display: flex;
  min-width: 220px;
  align-items: center;
  gap: 10px;
}

.review-product-image {
  display: grid;
  width: 54px;
  height: 54px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 7px;
  background: linear-gradient(145deg, #edf4ff, #dce8f8);
  color: #78a1d5;
}

.review-product-image .el-icon {
  font-size: 27px;
}

.review-product-copy {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 4px;
}

.review-product-copy strong {
  overflow: hidden;
  color: #273d62;
  font-size: 15px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.review-product-copy span {
  color: #6c7d98;
  font-size: 13px;
  line-height: 1.45;
}

.date-cell {
  font-variant-numeric: tabular-nums;
}

.review-status {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 9px;
  border-radius: 15px;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
}

.review-status .el-icon {
  font-size: 15px;
}

.status-pending_review,
.status-reviewing,
.status-draft {
  background: #fff3e5;
  color: #cf8734;
}

.status-approved {
  background: #e8f7ef;
  color: #22976b;
}

.status-rejected {
  background: #fff0ef;
  color: #d65b57;
}

.row-actions {
  white-space: nowrap;
}

.text-action {
  padding: 0;
  border: 0;
  background: transparent;
  color: #2874cc;
  cursor: pointer;
  font: inherit;
  font-size: 14px;
  font-weight: 600;
}

.text-action:hover {
  color: #155cad;
}

.empty-row {
  height: 90px;
  color: var(--color-muted);
  text-align: center;
}

.review-pagination {
  display: flex;
  min-height: 48px;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 3px 11px;
  border-top: 1px solid #edf0f5;
  color: #586a87;
  font-size: 13px;
}

.drawer-panel {
  display: flex;
  height: 100%;
  flex-direction: column;
  min-height: 0;
}

.drawer-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}

.drawer-header h2 {
  margin: 0;
  color: #273d62;
  font-size: 18px;
  font-weight: 700;
}

.drawer-header button {
  display: grid;
  width: 32px;
  height: 32px;
  place-items: center;
  border: 0;
  border-radius: 8px;
  background: #f3f7fd;
  color: #4b6285;
  cursor: pointer;
}

.drawer-summary {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 14px;
}

.drawer-summary-image {
  display: grid;
  width: 64px;
  height: 64px;
  place-items: center;
  border-radius: 10px;
  background: linear-gradient(145deg, #dcecff, #9fc5f3);
  color: #fff;
}

.drawer-summary-image .el-icon {
  font-size: 30px;
}

.drawer-summary-copy {
  min-width: 0;
}

.drawer-summary-copy h3 {
  margin: 0 0 8px;
  color: #273d62;
  font-size: 18px;
  font-weight: 700;
}

.drawer-summary-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.version-chip {
  color: #6c7d98;
  font-size: 13px;
  font-weight: 600;
}

.drawer-actor {
  display: grid;
  gap: 6px;
  margin-bottom: 8px;
}

.drawer-actor label {
  color: #344563;
  font-size: 13px;
  font-weight: 600;
}

.drawer-tabs {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.drawer-tabs :deep(.el-tabs__header) {
  margin-bottom: 12px;
}

.drawer-section {
  margin-bottom: 18px;
}

.drawer-section h4 {
  margin: 0 0 8px;
  color: #2b4167;
  font-size: 14px;
  font-weight: 700;
}

.drawer-title-line {
  margin: 0;
  color: #405578;
  font-size: 14px;
  line-height: 1.7;
}

.title-tag,
.sell-tag {
  display: inline-flex;
  margin: 0 6px 6px 0;
  padding: 2px 8px;
  border-radius: 4px;
  background: #eef5ff;
  color: #2c69b6;
  font-size: 12px;
  font-weight: 600;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
}

.attr-grid {
  display: grid;
  gap: 8px;
}

.attr-item {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 8px 10px;
  border-radius: 8px;
  background: #f7f9fc;
  color: #74839b;
  font-size: 13px;
}

.attr-item strong {
  color: #273d62;
  font-weight: 600;
  text-align: right;
}

.empty-hint {
  margin: 0;
  color: #8a98af;
  font-size: 13px;
}

.drawer-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #e8edf5;
}

.drawer-footer-actions {
  display: flex;
  gap: 8px;
}

.reject-button {
  --el-button-text-color: #d65b57;
  --el-button-border-color: #f0b6b3;
  --el-button-hover-text-color: #c24743;
  --el-button-hover-border-color: #e18d89;
  --el-button-hover-bg-color: #fff5f4;
}

.full-content-button {
  width: 100%;
  margin-top: 12px;
  border-color: #d9e6f7;
  background: #f3f7fd;
  color: #2c69b6;
  font-weight: 600;
}

.dialog-description {
  margin: 0 0 12px;
  color: #5e6f8d;
}

.full-content-title {
  margin: 0 0 10px;
  color: var(--color-title);
}

@media (max-width: 900px) {
  .review-filters {
    align-items: flex-end;
  }

  .keyword-filter {
    flex-basis: 100%;
  }

  .date-filter,
  .category-filter {
    width: 100%;
  }
}

@media (max-width: 600px) {
  .review-heading {
    align-items: flex-start;
    margin-right: -12px;
    margin-left: -12px;
    padding: 12px;
  }

  .review-heading h1 {
    font-size: 25px;
  }

  .review-heading p {
    font-size: 13px;
  }



  .review-workspace {
    padding: 0 8px 10px;
  }

  .review-tabs {
    height: 48px;
    gap: 2px;
    overflow-x: auto;
  }

  .review-tabs button {
    min-width: 0;
    flex: 1;
    padding: 0 4px;
    font-size: 13px;
  }

  .review-pagination {
    align-items: flex-start;
    flex-direction: column;
  }
}

.filter-buttons { display: flex; gap: 10px; }
.review-tabs { overflow-x: auto; }
.review-tabs button { flex-shrink: 0; white-space: nowrap; }
.review-filters { padding-inline: 0; gap: 10px; }
.review-filters :deep(.el-button) { height: 40px; margin: 0; }
.review-filters :deep(.el-date-editor) { flex: 0 1 320px; width: 100%; min-width: 0; }
.review-filters :deep(.el-range-input) { min-width: 0; }
.review-actions { margin-left: auto; white-space: nowrap; }
.review-actions > span { padding: 6px 10px; border-radius: 6px; background: #fff6e7; color: #97540b; font-size: 14px; }
.review-table-scroll { --list-height: clamp(340px, calc(100dvh - 414px), 720px); }
@media (max-width: 1390px) {
  .review-filters { display: grid; grid-template-columns: minmax(0, 1fr) 148px minmax(260px, 1fr); }
  .keyword-filter,.category-filter { width: 100%; min-width: 0; }
  .review-actions { grid-column: 2 / -1; grid-row: 2; }
}
@media (max-width: 930px) {
  .review-filters { display: flex; align-items: center; }
  .review-filters .keyword-filter { flex: 1 1 55%; }
  .category-filter { width: 38%; }
  .review-filters :deep(.el-date-editor) { flex-basis: 100%; }
  .review-filters .reset-button { margin: 0; }
}
@media (max-width: 725px) {
  .review-actions { width: 100%; justify-content: space-between; }
  .filter-buttons { width: 100%; }
  .review-filters .el-button { flex: 1; }
  .review-actions .el-button { flex: none; }
}
</style>

<style>
.review-drawer .el-drawer__body {
  padding: 18px 18px 14px;
  overflow: hidden;
}
</style>

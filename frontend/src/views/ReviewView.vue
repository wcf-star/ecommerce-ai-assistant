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
const categories = ref(['全部分类'])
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

const tabCounts = ref({})
const total = ref(0)
const visibleItems = items
let requestId = 0
watch([currentPage, pageSize], () => loadData())

const productData = computed(() => selectedRow.value?.data || {})
const drawerSize = computed(() => (drawerFullscreen.value ? '92%' : '480px'))

async function loadData(keepSelectionId = null) {
  const id = ++requestId
  loading.value = true
  try {
    const focus = keepSelectionId ?? selectedRow.value?.id
    const data = await fetchReviewItems({ page: currentPage.value, size: pageSize.value,
      status: activeTab.value, category: categoryFilter.value, q: keyword.value,
      start: dateRange.value?.[0], end: dateRange.value?.[1], focus })
    if (id !== requestId) return
    items.value = data.items
    total.value = data.total
    if (currentPage.value > 1 && !data.items.length) currentPage.value = Math.max(1, Math.ceil(data.total / pageSize.value))
    tabCounts.value = { pending_review: 0, ...data.counts }
    categories.value = ['全部分类', ...data.categories.filter(Boolean)]
    if (focus) {
      selectedRow.value = data.selected
      if (!data.selected) closeDrawer()
    }
    return data.selected
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '审核数据加载失败')
  } finally {
    if (id === requestId) loading.value = false
  }
}

function chooseTab(tab) {
  activeTab.value = tab
  search()
}

function search() {
  if (currentPage.value === 1) loadData()
  else currentPage.value = 1
}

function resetFilters() {
  keyword.value = ''
  categoryFilter.value = '全部分类'
  dateRange.value = []
  search()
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
    activeTab.value = result.status
    const updated = await loadData(item.id)
    if (keepDrawer && updated) {
      drawerOpen.value = true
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
  const row = await loadData(id || null)
  if (!id || id !== route.query.notice) return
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
          <span>共 {{ total }} 条</span>
          <el-pagination
            v-model:current-page="currentPage"
            v-model:page-size="pageSize"
            :page-sizes="[10, 20, 50]"
            :total="total"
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

<style scoped src="./Review.css"></style>

<style>
.review-drawer .el-drawer__body {
  padding: 18px 18px 14px;
  overflow: hidden;
}
</style>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Aim,
  ArrowRight,
  CircleCheckFilled,
  Clock,
  Close,
  Document,
  EditPen,
  Files,
  Picture,
  Refresh,
  Search,
  WarningFilled,
} from '@element-plus/icons-vue'
import { fetchReviewAuditEvents, fetchReviewItems, updateReviewItem } from '../api/review'

const reviewTabs = [
  { id: 'pending', label: '待审核' },
  { id: 'approved', label: '已通过' },
  { id: 'rejected', label: '已驳回' },
  { id: 'all', label: '全部' },
]
const categories = ['全部分类', '家用电器', '数码配件', '箱包']
const statusOptions = [
  { label: '全部状态', value: 'all' },
  { label: '待审核', value: 'pending' },
  { label: '已通过', value: 'approved' },
  { label: '已驳回', value: 'rejected' },
]

const activeTab = ref('pending')
const categoryFilter = ref('全部分类')
const statusFilter = ref('all')
const dateRange = ref([])
const keyword = ref('')
const items = ref([])
const auditEvents = ref([])
const selectedRow = ref(null)
const selectedIds = ref([])
const currentPage = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const rejectDialog = ref(false)
const rejectReason = ref('')
const editingItem = ref(null)
const editDialog = ref(false)
const fullContentDialog = ref(false)

const tabCounts = computed(() => ({
  pending: items.value.filter((item) => item.status === 'pending').length,
  approved: items.value.filter((item) => item.status === 'approved').length,
  rejected: items.value.filter((item) => item.status === 'rejected').length,
}))

const filteredItems = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  const dateStart = dateRange.value?.[0] ? new Date(dateRange.value[0]).setHours(0, 0, 0, 0) : null
  const dateEnd = dateRange.value?.[1] ? new Date(dateRange.value[1]).setHours(23, 59, 59, 999) : null
  return items.value.filter((item) => {
    const matchesTab = activeTab.value === 'all' || item.status === activeTab.value
    const matchesStatus = statusFilter.value === 'all' || item.status === statusFilter.value
    const matchesCategory = categoryFilter.value === '全部分类' || item.category === categoryFilter.value
    const matchesKeyword = !query || `${item.name} ${item.summary}`.toLowerCase().includes(query)
    const created = new Date(item.createdAt.replace(' ', 'T')).getTime()
    const matchesDate = (!dateStart || created >= dateStart) && (!dateEnd || created <= dateEnd)
    return matchesTab && matchesStatus && matchesCategory && matchesKeyword && matchesDate
  })
})

const visibleItems = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredItems.value.slice(start, start + pageSize.value)
})

async function loadData() {
  loading.value = true
  try {
    const [reviewData, events] = await Promise.all([fetchReviewItems(), fetchReviewAuditEvents()])
    items.value = reviewData
    auditEvents.value = events
    selectedRow.value = reviewData.find((item) => item.id === 'RV-20251222-1350') ?? reviewData[0] ?? null
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '审核数据加载失败')
  } finally {
    loading.value = false
  }
}

function chooseTab(tab) {
  activeTab.value = tab
  statusFilter.value = 'all'
  currentPage.value = 1
}

function search() {
  currentPage.value = 1
}

function toggleSelectPage(checked) {
  const visibleIds = visibleItems.value.map((item) => item.id)
  selectedIds.value = checked
    ? [...new Set([...selectedIds.value, ...visibleIds])]
    : selectedIds.value.filter((id) => !visibleIds.includes(id))
}

async function changeStatus(item, nextStatus, reason = '') {
  try {
    const updated = await updateReviewItem(item.id, nextStatus)
    item.status = updated.status
    if (selectedRow.value?.id === item.id) selectedRow.value = item
    rejectDialog.value = false
    rejectReason.value = ''
    const message = nextStatus === 'approved' ? '已通过审核' : `已驳回审核${reason ? `：${reason}` : ''}`
    ElMessage.success(message)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '审核操作失败')
  }
}

function openReject(item) {
  selectedRow.value = item
  rejectReason.value = ''
  rejectDialog.value = true
}

async function submitReject() {
  if (!rejectReason.value.trim()) {
    ElMessage.warning('请填写驳回原因')
    return
  }
  await changeStatus(selectedRow.value, 'rejected', rejectReason.value.trim())
}

function openEdit(item) {
  editingItem.value = { ...item }
  editDialog.value = true
}

function saveEdit() {
  if (!editingItem.value?.name.trim() || !editingItem.value?.summary.trim()) {
    ElMessage.warning('商品标题和摘要不能为空')
    return
  }
  const target = items.value.find((item) => item.id === editingItem.value.id)
  if (target) Object.assign(target, editingItem.value)
  selectedRow.value = target ?? selectedRow.value
  editDialog.value = false
  ElMessage.success('审核内容已更新')
}

function statusLabel(status) {
  return { pending: '待审核', approved: '已通过', rejected: '已驳回' }[status] ?? status
}

function formatTotal(value) {
  return `${value} 条，已选 ${selectedIds.value.length} 条`
}

onMounted(loadData)
</script>

<template>
  <section class="review-page">
    <header class="review-heading">
      <div>
        <h1>审核中心</h1>
        <p>审核生成的商品资料，确保内容质量后同步至知识库</p>
      </div>
      <div class="review-heading-actions">
        <span><el-icon><Clock /></el-icon>待处理 {{ tabCounts.pending }} 条</span>
        <el-button :loading="loading" @click="loadData"><el-icon><Refresh /></el-icon>刷新</el-button>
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
          {{ tab.label }}<span v-if="tab.id === 'pending'">（{{ tabCounts.pending }}）</span>
        </button>
      </nav>

      <div class="review-filters">
        <label class="filter-label">创建时间</label>
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          class="date-filter"
          @change="search"
        />
        <label class="filter-label">商品分类</label>
        <el-select v-model="categoryFilter" class="category-filter" @change="search">
          <el-option v-for="category in categories" :key="category" :label="category" :value="category" />
        </el-select>
        <label class="filter-label">审核状态</label>
        <el-select v-model="statusFilter" class="status-filter" @change="search">
          <el-option v-for="option in statusOptions" :key="option.value" :label="option.label" :value="option.value" />
        </el-select>
        <el-input
          v-model="keyword"
          class="keyword-filter"
          clearable
          placeholder="请输入商品名称或关键词"
          @keyup.enter="search"
        >
          <template #suffix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button type="primary" class="search-button" @click="search">查询</el-button>
        <el-button class="refresh-button" aria-label="刷新列表" @click="loadData"><el-icon><Refresh /></el-icon></el-button>
      </div>

      <div class="review-body">
        <div class="review-main-column">
          <div class="review-table-wrap">
            <div class="review-table-scroll">
              <table class="review-table">
                <thead>
                  <tr>
                    <th class="check-col">
                      <el-checkbox
                        aria-label="选择全部当前页"
                        :model-value="visibleItems.length > 0 && visibleItems.every((item) => selectedIds.includes(item.id))"
                        :indeterminate="visibleItems.some((item) => selectedIds.includes(item.id)) && !visibleItems.every((item) => selectedIds.includes(item.id))"
                        @change="toggleSelectPage"
                      />
                    </th>
                    <th class="review-product-col">商品信息</th>
                    <th class="category-col">分类</th>
                    <th class="date-col">生成时间</th>
                    <th class="status-col">审核状态</th>
                    <th class="review-actions-col">操作</th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="item in visibleItems"
                    :key="item.id"
                    :class="{ selected: selectedRow?.id === item.id }"
                    @click="selectedRow = item"
                  >
                    <td class="check-col" @click.stop>
                      <el-checkbox :model-value="selectedIds.includes(item.id)" @change="(checked) => {
                        selectedIds = checked ? [...selectedIds, item.id] : selectedIds.filter((id) => id !== item.id)
                      }" />
                    </td>
                    <td>
                      <div class="review-product">
                        <div class="review-product-image"><el-icon><Picture /></el-icon></div>
                        <div class="review-product-copy">
                          <strong>{{ item.name }}</strong>
                          <span>{{ item.summary }}</span>
                        </div>
                      </div>
                    </td>
                    <td class="category-cell">{{ item.category }}</td>
                    <td class="date-cell date-col">{{ item.createdAt }}</td>
                    <td class="status-col">
                      <span class="review-status" :class="`status-${item.status}`">
                        <el-icon v-if="item.status === 'pending'"><Clock /></el-icon>
                        <el-icon v-else-if="item.status === 'approved'"><CircleCheckFilled /></el-icon>
                        <el-icon v-else><WarningFilled /></el-icon>
                        {{ statusLabel(item.status) }}
                      </span>
                    </td>
                    <td class="row-actions" @click.stop>
                      <button class="text-action" @click="selectedRow = item">查看</button>
                      <button class="text-action" @click="openEdit(item)">编辑</button>
                      <template v-if="item.status === 'pending'">
                        <el-button size="small" type="primary" @click="changeStatus(item, 'approved')">通过</el-button>
                        <el-button size="small" plain @click="openReject(item)">驳回</el-button>
                      </template>
                    </td>
                  </tr>
                  <tr v-if="!visibleItems.length">
                    <td colspan="6" class="empty-row">没有符合条件的审核记录</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="review-pagination">
              <span>{{ formatTotal(filteredItems.length) }}</span>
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

          <div class="review-lower">
            <section class="review-lower-card basis-card">
              <h2><el-icon><Files /></el-icon>审核依据</h2>
              <button @click="ElMessage.info('竞品分析报告详情')">
                <span class="basis-icon basis-blue"><el-icon><Document /></el-icon></span>
                <span>竞品分析报告</span><strong>查看详情 <el-icon><ArrowRight /></el-icon></strong>
              </button>
              <button @click="ElMessage.info('商品定位建议详情')">
                <span class="basis-icon basis-green"><el-icon><Aim /></el-icon></span>
                <span>商品定位建议</span><strong>查看详情 <el-icon><ArrowRight /></el-icon></strong>
              </button>
              <button @click="ElMessage.info('关联知识库内容')">
                <span class="basis-icon basis-purple"><el-icon><Document /></el-icon></span>
                <span>相关知识库内容</span><strong>查看详情 <el-icon><ArrowRight /></el-icon></strong>
              </button>
            </section>
            <section class="review-lower-card timeline-card">
              <h2><el-icon><Clock /></el-icon>操作记录</h2>
              <el-timeline>
                <el-timeline-item v-for="event in auditEvents" :key="event.time" :timestamp="event.time" type="primary">
                  {{ event.content }}
                </el-timeline-item>
              </el-timeline>
            </section>
          </div>
        </div>

        <aside v-if="selectedRow" class="review-detail">
          <div class="detail-heading">
            <h2>内容详情</h2>
            <button aria-label="关闭详情" @click="selectedRow = null"><el-icon><Close /></el-icon></button>
          </div>
          <div class="detail-product-image"><el-icon><Picture /></el-icon></div>
          <h3>{{ selectedRow.name }}</h3>
          <span class="review-status" :class="`status-${selectedRow.status}`">{{ statusLabel(selectedRow.status) }}</span>
          <section class="detail-section">
            <h4>基本信息</h4>
            <p><span>商品分类：</span>{{ selectedRow.category }}</p>
            <p><span>生成时间：</span>{{ selectedRow.createdAt }}</p>
            <p><span>来源：</span>{{ selectedRow.source }}</p>
          </section>
          <section class="detail-section">
            <h4>内容预览</h4>
            <p class="detail-preview">{{ selectedRow.content }}</p>
          </section>
          <el-button class="full-content-button" @click="fullContentDialog = true">
            <el-icon><Document /></el-icon>查看完整内容
          </el-button>
        </aside>
      </div>
    </section>

    <el-dialog v-model="rejectDialog" title="驳回审核" width="460px">
      <p class="dialog-description">请说明驳回原因，便于后续修改商品资料。</p>
      <el-input v-model="rejectReason" type="textarea" :rows="4" maxlength="300" show-word-limit placeholder="请输入驳回原因" />
      <template #footer>
        <el-button @click="rejectDialog = false">取消</el-button>
        <el-button type="primary" @click="submitReject">确认驳回</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="editDialog" title="编辑商品资料" width="560px">
      <el-form v-if="editingItem" label-position="top">
        <el-form-item label="商品标题"><el-input v-model="editingItem.name" maxlength="80" /></el-form-item>
        <el-form-item label="内容摘要"><el-input v-model="editingItem.summary" type="textarea" :rows="3" maxlength="300" /></el-form-item>
        <el-form-item label="完整内容"><el-input v-model="editingItem.content" type="textarea" :rows="6" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialog = false">取消</el-button>
        <el-button type="primary" @click="saveEdit">保存修改</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="fullContentDialog" title="商品资料完整内容" width="600px">
      <h3 class="full-content-title">{{ selectedRow?.name }}</h3>
      <p class="full-content-body">{{ selectedRow?.content }}</p>
      <template #footer><el-button type="primary" @click="fullContentDialog = false">关闭</el-button></template>
    </el-dialog>
  </section>
</template>

<style scoped>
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
  min-height: 0;
  aspect-ratio: 2560 / 173;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  overflow: hidden;
  margin: -14px -22px 14px;
  padding: 10px 22px;
  background: #e4efff url('../assets/review-header.png') center top / 100% auto no-repeat;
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

.review-heading-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.review-heading-actions > span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #bd7d32;
  font-weight: 600;
}

.review-heading-actions > span .el-icon {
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
  content: "";
}

.review-filters {
  display: flex;
  min-height: 76px;
  flex-wrap: wrap;
  align-items: center;
  gap: 9px;
  padding: 11px 4px;
}

.filter-label {
  color: #344563;
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
}

.date-filter { width: 252px; }
.category-filter,
.status-filter { width: 142px; }
.keyword-filter { min-width: 190px; flex: 1; }
.search-button { width: 78px; }
.refresh-button { width: 42px; }

.review-filters :deep(.el-input__wrapper),
.review-filters :deep(.el-select__wrapper),
.review-filters :deep(.el-date-editor) {
  min-height: 40px;
}

.review-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 310px;
  gap: 12px;
  align-items: stretch;
}

.review-main-column {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 14px;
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
  min-width: 940px;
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
  padding: 9px 10px;
}

.review-table tbody tr {
  border-bottom: 1px solid #edf0f5;
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.review-table tbody tr:hover,
.review-table tbody tr.selected {
  background: #eef5ff;
}

.review-table tbody tr:last-child {
  border-bottom: 0;
}

.check-col {
  width: 46px;
  text-align: center;
}

.review-product-col {
  width: 32%;
  min-width: 280px;
}

.category-col {
  width: 11%;
  min-width: 100px;
}

.date-col {
  width: 16%;
  min-width: 145px;
}

.status-col {
  width: 12%;
  min-width: 110px;
}

.review-actions-col {
  width: 245px;
  min-width: 245px;
}

.category-cell,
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
  display: -webkit-box;
  overflow: hidden;
  color: #6c7d98;
  font-size: 13px;
  line-height: 1.45;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 1;
}

.date-cell {
  white-space: nowrap;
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

.status-pending {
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
  display: flex;
  align-items: center;
  gap: 9px;
  white-space: nowrap;
}

.row-actions :deep(.el-button) {
  min-height: 31px;
  padding: 5px 11px;
  font-size: 13px;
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

.review-pagination :deep(.el-pagination) {
  justify-content: flex-end;
}

.review-lower {
  display: grid;
  min-height: 210px;
  grid-template-columns: minmax(280px, 0.78fr) minmax(0, 1.45fr);
  gap: 13px;
  padding: 14px;
  border: 1px solid #e5eaf2;
  border-radius: 10px;
  background: #fff;
}

.review-lower-card h2 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 12px;
  color: #253c64;
  font-size: 17px;
  font-weight: 700;
}

.review-lower-card h2 .el-icon {
  color: #347fe0;
  font-size: 19px;
}

.basis-card {
  padding-right: 13px;
  border-right: 1px solid #e8edf4;
}

.basis-card > button {
  display: flex;
  width: 100%;
  align-items: center;
  gap: 10px;
  padding: 6px 5px;
  border: 0;
  background: transparent;
  color: #354765;
  cursor: pointer;
  font: inherit;
  font-size: 14px;
  text-align: left;
}

.basis-card > button:hover {
  background: #f7faff;
}

.basis-icon {
  display: grid;
  width: 26px;
  height: 26px;
  place-items: center;
  border-radius: 50%;
  color: #fff;
}

.basis-blue { background: #5b9de9; }
.basis-green { background: #58b987; }
.basis-purple { background: #9c83d9; }

.basis-card > button strong {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  margin-left: auto;
  color: #2874cc;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
}

.timeline-card {
  min-width: 0;
  padding-left: 3px;
}

.timeline-card :deep(.el-timeline) {
  margin: 0;
  padding-left: 8px;
}

.timeline-card :deep(.el-timeline-item) {
  padding-bottom: 12px;
}

.timeline-card :deep(.el-timeline-item__node) {
  width: 10px;
  height: 10px;
}

.timeline-card :deep(.el-timeline-item__tail) {
  left: 4px;
}

.timeline-card :deep(.el-timeline-item__content) {
  color: #344563;
  font-size: 14px;
}

.timeline-card :deep(.el-timeline-item__timestamp) {
  display: inline-block;
  margin: 0 11px 0 0;
  color: #74839b;
  font-size: 12px;
}

.review-detail {
  min-width: 0;
  padding: 12px;
  border: 1px solid #e4eaf2;
  border-radius: 10px;
  background: #fff;
}

.detail-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.detail-heading h2 {
  margin: 0;
  color: #273d62;
  font-size: 16px;
  font-weight: 700;
}

.detail-heading button {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: #687992;
  cursor: pointer;
  font-size: 18px;
}

.detail-product-image {
  display: grid;
  height: 145px;
  place-items: center;
  border-radius: 8px;
  background: linear-gradient(145deg, #dcecff, #9fc5f3);
  color: rgba(255, 255, 255, 0.92);
}

.detail-product-image .el-icon {
  font-size: 68px;
  filter: drop-shadow(0 5px 7px rgba(59, 102, 156, 0.2));
}

.review-detail h3 {
  margin: 11px 0 7px;
  color: #273d62;
  font-size: 17px;
  font-weight: 700;
  line-height: 1.45;
}

.detail-section {
  margin-top: 15px;
}

.detail-section h4 {
  margin: 0 0 7px;
  color: #2b4167;
  font-size: 15px;
  font-weight: 700;
}

.detail-section p {
  margin: 5px 0;
  color: #405578;
  font-size: 14px;
  line-height: 1.6;
}

.detail-section p > span {
  color: #74839b;
}

.detail-section .detail-preview {
  display: -webkit-box;
  overflow: hidden;
  color: #5d6e89;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 4;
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

.full-content-body {
  color: #405578;
  font-size: 15px;
  line-height: 1.8;
  white-space: pre-wrap;
}

@media (max-width: 1350px) {
  .review-body {
    grid-template-columns: minmax(0, 1fr) 280px;
  }

  .review-filters {
    gap: 7px;
  }

  .date-filter { width: 180px; }
  .category-filter,
  .status-filter { width: 118px; }
  .filter-label { font-size: 13px; }
  .keyword-filter { min-width: 170px; }
  .search-button { width: 70px; }
  .refresh-button { width: 38px; }

  .review-lower {
    grid-template-columns: 1fr;
  }

  .basis-card {
    padding-right: 0;
    border-right: 0;
  }
}

@media (max-width: 900px) {
  .review-body {
    grid-template-columns: 1fr;
  }

  .review-detail {
    display: grid;
    grid-template-columns: 180px minmax(0, 1fr);
    gap: 8px 14px;
  }

  .detail-heading {
    grid-column: 1 / -1;
  }

  .detail-product-image {
    grid-row: span 3;
  }

  .review-detail h3,
  .review-detail > .review-status {
    align-self: start;
  }

  .review-filters {
    align-items: flex-end;
  }

  .keyword-filter {
    flex-basis: 240px;
  }
}

@media (max-width: 600px) {
  .review-heading {
    align-items: flex-start;
    min-height: 0;
    margin-right: -12px;
    margin-left: -12px;
    padding: 12px;
    background-position: center top;
  }

  .review-heading h1 {
    font-size: 25px;
  }

  .review-heading p {
    font-size: 13px;
  }

  .review-heading-actions > span {
    display: none;
  }

  .review-workspace {
    padding: 0 8px 10px;
  }

  .review-tabs {
    height: 48px;
    gap: 2px;
  }

  .review-tabs button {
    min-width: 0;
    flex: 1;
    padding: 0 4px;
    font-size: 14px;
  }

  .review-filters {
    gap: 7px;
    padding: 10px 0;
  }

  .filter-label {
    width: 68px;
  }

  .date-filter,
  .category-filter,
  .status-filter {
    width: calc(100% - 76px);
  }

  .keyword-filter {
    min-width: 0;
    flex-basis: calc(100% - 90px);
    margin-left: 76px;
  }

  .review-table {
    min-width: 940px;
  }

  .review-pagination {
    align-items: flex-start;
    flex-direction: column;
  }

  .review-pagination :deep(.el-pagination) {
    width: 100%;
    justify-content: flex-start;
  }

  .review-lower {
    padding: 11px;
  }

  .review-detail {
    display: block;
  }
}
</style>

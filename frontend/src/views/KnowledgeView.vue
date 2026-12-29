<script setup>
import { usePageRefresh } from '../api/client'
import { computed, onMounted, ref, watch } from 'vue'
import KnowledgeSearchDrawer from '../components/KnowledgeSearchDrawer.vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowDown,
  ArrowRight,
  CircleCheckFilled,
  Clock,
  Delete,
  Document,
  EditPen,
  Files,
  FolderOpened,
  Notebook,
  Plus,
  Refresh,
  Search,
  Upload,
  View,
} from '@element-plus/icons-vue'
import {
  addKnowledgeCategory,
  importKnowledge,
  deleteKnowledgeDocument,
  fetchKnowledgeData,
  updateKnowledgeDocument,
} from '../api/knowledge'

const topTabs = [
  { id: '商品知识', label: '商品知识' },
  { id: '常见问题', label: '常见问题' },
  { id: '业务规则', label: '业务规则' },
  { id: '政策文档', label: '政策文档' },
  { id: '全部文档', label: '全部文档' },
]
const sourceOptions = ['全部来源', '审核通过转入', 'AI 生成', '手动上传']
const statusOptions = [
  { label: '全部状态', value: 'all' },
  { label: '已生效', value: 'active' },
  { label: '待审核', value: 'pending' },
  { label: '已停用', value: 'disabled' },
]

const categories = ref([])
const documents = ref([])
const stats = ref({ total: 0, active: 0, pending: 0 })
const activeTab = ref('全部文档')
const searchVisible = ref(false)
const page = ref(1)
const importCategory = ref('商品参数')
const selectedCategory = ref('')
const categorySearch = ref('')
const keyword = ref('')
const statusFilter = ref('all')
const sourceFilter = ref('全部来源')
const loading = ref(false)
const addCategoryDialog = ref(false)
const newCategoryName = ref('')
const importDialog = ref(false)
const importFiles = ref([])
const editDialog = ref(false)
const editingDocument = ref(null)
const detailDialog = ref(false)
const detailDocument = ref(null)
const selectedDocumentIds = ref([])

const allCategoryNames = computed(() => categories.value.flatMap((category) => [
  category.name,
  ...category.children.map((child) => child.name),
]))

const filteredCategories = computed(() => {
  const query = categorySearch.value.trim().toLowerCase()
  if (!query) return categories.value
  return categories.value
    .map((category) => ({
      ...category,
      children: category.children.filter((child) => child.name.toLowerCase().includes(query)),
    }))
    .filter((category) => category.name.toLowerCase().includes(query) || category.children.length)
})

const filteredDocuments = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  return documents.value.filter((document) => {
    const matchesTab = activeTab.value === '全部文档'
      || (activeTab.value === '商品知识' && ['商品知识', '商品参数', '功能特点', '使用说明'].includes(document.category))
      || (activeTab.value === '常见问题' && document.category === '常见问题')
      || (activeTab.value === '业务规则' && ['售后服务', '物流配送', '配送时效', '运费说明'].includes(document.category))
      || (activeTab.value === '政策文档' && ['退换货政策', '保修服务'].includes(document.category))
    const parentCategory = categories.value.find((category) => category.name === selectedCategory.value)
    const matchesCategory = !selectedCategory.value
      || document.category === selectedCategory.value
      || parentCategory?.children.some((child) => child.name === document.category)
    const matchesStatus = statusFilter.value === 'all' || document.status === statusFilter.value
    const matchesSource = sourceFilter.value === '全部来源' || document.source === sourceFilter.value
    const matchesQuery = !query || `${document.title} ${document.content} ${document.category} ${document.source}`.toLowerCase().includes(query)
    return matchesTab && matchesCategory && matchesStatus && matchesSource && matchesQuery
  })
})

const pageRows = computed(() => filteredDocuments.value.slice((page.value - 1) * 10, page.value * 10))
watch(filteredDocuments, () => {
  page.value = 1
  selectedDocumentIds.value = []
})

const recentDocuments = computed(() => [...documents.value]
  .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
  .slice(0, 3))

async function loadKnowledgeData() {
  loading.value = true
  try {
    const data = await fetchKnowledgeData()
    categories.value = data.categories
    documents.value = data.documents
    stats.value = data.stats
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '知识库数据加载失败')
  } finally {
    loading.value = false
  }
}

function chooseTab(tab) {
  activeTab.value = tab
  selectedCategory.value = ''
}

function chooseCategory(category) {
  activeTab.value = '全部文档'
  selectedCategory.value = selectedCategory.value === category ? '' : category
}

function toggleSelectDocuments(checked) {
  const visibleIds = pageRows.value.map((document) => document.id)
  selectedDocumentIds.value = checked
    ? [...new Set([...selectedDocumentIds.value, ...visibleIds])]
    : selectedDocumentIds.value.filter((id) => !visibleIds.includes(id))
}

function toggleSelectDocument(id, checked) {
  selectedDocumentIds.value = checked
    ? [...new Set([...selectedDocumentIds.value, id])]
    : selectedDocumentIds.value.filter((selectedId) => selectedId !== id)
}

function categoryIcon(category) {
  return ['售后服务', '物流配送', '商品知识'].includes(category.name) ? FolderOpened : Document
}

function shortTime(datetime) {
  const parts = datetime.split(' ')
  const date = parts[0]?.slice(5) ?? ''
  return `${date} ${parts[1] ?? ''}`
}

async function importKnowledgeFiles() {
  if (!importFiles.value.length) return ElMessage.warning('请先选择需要导入的文件')
  loading.value = true
  try {
    await importKnowledge(importFiles.value.map(file => file.raw), importCategory.value)
    importDialog.value = false
    chooseTab('全部文档')
    keyword.value = ''
    statusFilter.value = 'all'
    sourceFilter.value = '全部来源'
    await loadKnowledgeData()
    ElMessage.success('知识文档已导入')
  } catch (error) {
    const detail = error.response?.data?.detail
    ElMessage.error(typeof detail === 'string' ? detail : '导入失败，请检查文件格式和数量')
  } finally {
    loading.value = false
  }
}

function openEdit(document) {
  editingDocument.value = { ...document }
  editDialog.value = true
}

async function saveDocument() {
  if (!editingDocument.value?.title.trim()) {
    ElMessage.warning('文档标题不能为空')
    return
  }
  try {
    await updateKnowledgeDocument(editingDocument.value.id, {
      title: editingDocument.value.title.trim(),
      category: editingDocument.value.category,
      status: editingDocument.value.status,
      content: editingDocument.value.content,
    })
    await loadKnowledgeData()
    editDialog.value = false
    ElMessage.success('文档信息已保存')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '文档保存失败')
  }
}

async function removeDocument(document) {
  try {
    await ElMessageBox.confirm(`确定删除「${document.title}」吗？此操作不可撤销。`, '删除文档', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch (error) {
    if (error === 'cancel' || error === 'close') return
    ElMessage.error(error instanceof Error ? error.message : '删除操作未能完成')
    return
  }
  try {
    await deleteKnowledgeDocument(document.id)
    await loadKnowledgeData()
    ElMessage.success('文档已删除')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '文档删除失败')
  }
}

async function addCategory() {
  const name = newCategoryName.value.trim()
  if (!name) {
    ElMessage.warning('请输入分类名称')
    return
  }
  if (allCategoryNames.value.includes(name)) {
    ElMessage.warning('分类名称已存在')
    return
  }
  try {
    await addKnowledgeCategory(name)
    await loadKnowledgeData()
  } catch (error) {
    ElMessage.error(error.response?.status === 409 ? '分类已存在' : '分类保存失败')
    return
  }
  newCategoryName.value = ''
  addCategoryDialog.value = false
  ElMessage.success('分类已添加')
}

function openDetails(document) {
  detailDocument.value = document
  detailDialog.value = true
}

function statusLabel(status) {
  return { active: '已生效', pending: '待审核', disabled: '已停用' }[status] ?? status
}

onMounted(loadKnowledgeData)
usePageRefresh('knowledge', loadKnowledgeData)
</script>

<template>
  <section class="knowledge-page">
    <header class="knowledge-heading">
      <el-icon><Notebook /></el-icon>
      <h1>知识库</h1>
      <p>管理商品知识、常见问题和业务文档，构建更专业的 AI 客服知识库</p>
    </header>

    <KnowledgeSearchDrawer v-model="searchVisible" @detail="openDetails" />

    <nav class="knowledge-tabs" aria-label="文档类型">
      <button
        v-for="tab in topTabs"
        :key="tab.id"
        :class="{ active: activeTab === tab.id }"
        @click="chooseTab(tab.id)"
      >{{ tab.label }}</button>
    </nav>

    <div class="knowledge-layout">
      <aside class="knowledge-card category-panel">
        <div class="category-title">
          <h2>知识分类</h2>
          <el-button type="primary" plain size="small" @click="addCategoryDialog = true">
            <el-icon><Plus /></el-icon>新增分类
          </el-button>
        </div>
        <el-input v-model="categorySearch" class="category-search" clearable placeholder="搜索分类名称...">
          <template #suffix><el-icon><Search /></el-icon></template>
        </el-input>
        <div class="category-tree">
          <div
            v-for="category in filteredCategories"
            :key="category.id"
            class="category-group"
          >
            <button
              class="category-entry"
              :class="{ selected: selectedCategory === category.name }"
              @click="chooseCategory(category.name)"
            >
              <el-icon class="category-caret"><ArrowDown /></el-icon>
              <el-icon class="category-folder"><component :is="categoryIcon(category)" /></el-icon>
              <span>{{ category.name }}</span><small>({{ category.count }})</small>
            </button>
            <button
              v-for="child in category.children"
              :key="child.id"
              class="category-entry category-child"
              :class="{ selected: selectedCategory === child.name }"
              @click="chooseCategory(child.name)"
            >
              <el-icon class="child-marker"><Document /></el-icon>
              <span>{{ child.name }}</span><small>({{ child.count }})</small>
            </button>
          </div>
          <el-empty v-if="!filteredCategories.length" description="没有找到分类" :image-size="56" />
        </div>
      </aside>

      <main class="knowledge-main">
        <section class="knowledge-card document-card">
          <div class="document-toolbar">
            <el-input
              v-model="keyword"
              class="document-search"
              clearable
              placeholder="搜索知识内容、关键词..."
              @keyup.enter="loadKnowledgeData"
            >
              <template #suffix><el-icon><Search /></el-icon></template>
            </el-input>
            <el-select v-model="statusFilter" class="toolbar-select">
              <el-option v-for="option in statusOptions" :key="option.value" :label="option.label" :value="option.value" />
            </el-select>
            <el-select v-model="sourceFilter" class="toolbar-select source-select">
              <el-option v-for="source in sourceOptions" :key="source" :label="source" :value="source" />
            </el-select>
            <div class="toolbar-actions">
              <el-button type="primary" :icon="Upload" @click="importCategory = selectedCategory || '商品参数'; importDialog = true">批量导入</el-button>
              <el-button type="primary" :icon="Search" @click="searchVisible = true">检索测试</el-button>
              <el-button :loading="loading" aria-label="刷新知识库" @click="loadKnowledgeData"><el-icon><Refresh /></el-icon></el-button>
            </div>
          </div>

          <div class="document-table-scroll list-viewport">
            <table class="knowledge-table">
              <thead>
                <tr>
                  <th class="select-col">
                    <el-checkbox
                      aria-label="选择全部文档"
                      :model-value="filteredDocuments.length > 0 && pageRows.every((document) => selectedDocumentIds.includes(document.id))"
                      :indeterminate="pageRows.some((document) => selectedDocumentIds.includes(document.id)) && !pageRows.every((document) => selectedDocumentIds.includes(document.id))"
                      @change="toggleSelectDocuments"
                    />
                  </th>
                  <th>文档标题</th>
                  <th>分类</th>
                  <th>来源</th>
                  <th>状态</th>
                  <th>更新人</th>
                  <th>更新时间</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="document in pageRows" :key="document.id">
                  <td class="select-col">
                    <el-checkbox
                      :model-value="selectedDocumentIds.includes(document.id)"
                      :aria-label="`选择${document.title}`"
                      @change="(checked) => toggleSelectDocument(document.id, checked)"
                    />
                  </td>
                  <td class="document-title-cell">
                    <el-icon><Document /></el-icon>
                    <span>{{ document.title }}</span>
                  </td>
                  <td><span class="document-category">{{ document.category }}</span></td>
                  <td><span class="source-pill" :class="{ 'source-ai': document.source === 'AI 生成' }">{{ document.source }}</span></td>
                  <td><span class="document-status" :class="`document-status-${document.status}`"><i></i>{{ statusLabel(document.status) }}</span></td>
                  <td>{{ document.updatedBy }}</td>
                  <td class="updated-date">{{ document.updatedAt }}</td>
                  <td class="document-actions">
                    <button @click="openDetails(document)"><el-icon><View /></el-icon>查看</button>
                    <button v-if="!document.taskId" @click="openEdit(document)"><el-icon><EditPen /></el-icon>编辑</button>
                    <button v-if="!document.taskId" class="delete-action" @click="removeDocument(document)"><el-icon><Delete /></el-icon>删除</button>
                  </td>
                </tr>
                <tr v-if="!filteredDocuments.length">
                  <td colspan="8" class="no-documents">暂无匹配的知识文档</td>
                </tr>
              </tbody>
            </table>
          </div>
          <footer class="document-footer">
            <span>共 {{ filteredDocuments.length }} 条文档<span v-if="selectedDocumentIds.length">，已选 {{ selectedDocumentIds.length }} 条</span></span>
            <el-pagination v-model:current-page="page" size="small" layout="prev, pager, next" :total="filteredDocuments.length" :page-size="10" />
          </footer>
        </section>

        <div class="knowledge-bottom-grid">
          <section class="knowledge-card stats-card">
            <h2>知识库统计</h2>
            <div class="stats-items">
              <div class="stat-item">
                <span class="stat-icon stat-blue"><el-icon><Files /></el-icon></span>
                <div><strong>{{ stats.total }}</strong><span>文档总数</span></div>
              </div>
              <div class="stat-item">
                <span class="stat-icon stat-green"><el-icon><CircleCheckFilled /></el-icon></span>
                <div><strong>{{ stats.active }}</strong><span>已生效</span></div>
              </div>
              <div class="stat-item">
                <span class="stat-icon stat-orange"><el-icon><Clock /></el-icon></span>
                <div><strong>{{ stats.pending }}</strong><span>待审核</span></div>
              </div>
            </div>
          </section>
          <section class="knowledge-card recent-card">
            <div class="recent-heading"><h2>最近更新</h2><button @click="chooseTab('全部文档')">更多 <el-icon><ArrowRight /></el-icon></button></div>
            <div v-for="document in recentDocuments.slice(0, 2)" :key="document.id" class="recent-row">
              <i></i><span>{{ document.title }}</span><time>{{ shortTime(document.updatedAt) }}</time>
            </div>
          </section>
        </div>
      </main>
    </div>

    <el-dialog v-model="addCategoryDialog" title="新增知识分类" width="420px">
      <el-input v-model="newCategoryName" maxlength="24" show-word-limit placeholder="请输入分类名称" @keyup.enter="addCategory" />
      <template #footer>
        <el-button @click="addCategoryDialog = false">取消</el-button>
        <el-button type="primary" @click="addCategory">确定新增</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="importDialog" title="批量导入知识文档" width="min(520px, 94vw)" destroy-on-close @closed="importFiles = []">
      <el-select v-model="importCategory" aria-label="导入分类" style="margin-bottom: 14px">
        <el-option v-for="category in allCategoryNames" :key="category" :value="category" />
      </el-select>
      <el-upload v-model:file-list="importFiles" drag multiple :auto-upload="false" :disabled="loading"
        accept=".docx,.txt,.md,.xlsx,.csv">
        <el-icon class="import-upload-icon"><Upload /></el-icon>
        <div class="el-upload__text">拖拽文件到此处，或 <em>点击上传</em></div>
        <template #tip><div class="upload-tip">支持 DOCX、XLSX 和 UTF-8 编码的 TXT、MD、CSV。每次最多 10 个文件，每个不超过 5 MB、15000 字。导入后立即生效。</div></template>
      </el-upload>
      <template #footer>
        <el-button @click="importDialog = false">取消</el-button>
        <el-button type="primary" :loading="loading" @click="importKnowledgeFiles">开始导入</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="editDialog" title="编辑知识文档" width="520px">
      <el-form v-if="editingDocument" label-position="top">
        <el-form-item label="文档标题"><el-input v-model="editingDocument.title" maxlength="160" /></el-form-item>
        <el-form-item label="分类">
          <el-select v-model="editingDocument.category" class="full-width">
            <el-option v-for="category in allCategoryNames" :key="category" :label="category" :value="category" />
          </el-select>
        </el-form-item>
        <el-form-item label="正文"><el-input v-model="editingDocument.content" type="textarea" :rows="6" maxlength="15000" /></el-form-item>
        <el-form-item label="状态">
          <el-select v-model="editingDocument.status" class="full-width">
            <el-option v-for="option in statusOptions.filter((item) => item.value !== 'all')" :key="option.value" :label="option.label" :value="option.value" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialog = false">取消</el-button>
        <el-button type="primary" @click="saveDocument">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog append-to-body v-model="detailDialog" title="知识文档详情" width="520px">
      <div v-if="detailDocument" class="document-detail">
        <h3>{{ detailDocument.title }}</h3>
        <p v-if="detailDocument.taskId">审核任务 #{{ detailDocument.taskId }} · V{{ detailDocument.version }}</p>
        <pre style="white-space:pre-wrap;overflow-wrap:anywhere">{{ detailDocument.content }}</pre>
        <div><span>所属分类</span><strong>{{ detailDocument.category }}</strong></div>
        <div><span>文档来源</span><strong>{{ detailDocument.source }}</strong></div>
        <div><span>当前状态</span><strong>{{ statusLabel(detailDocument.status) }}</strong></div>
        <div><span>最近更新</span><strong>{{ detailDocument.updatedAt }}</strong></div>
        <p v-if="detailDocument.taskId">如需修改，请在审核中心创建新版本。</p>
      </div>
      <template #footer><el-button type="primary" @click="detailDialog = false">关闭</el-button></template>
    </el-dialog>
  </section>
</template>

<style scoped>
.knowledge-page {
  max-width: 1720px;
  margin: 0 auto;
  color: var(--color-text);
  font-size: 15px;
  font-weight: 500;
}

.knowledge-heading {
  display: flex;
  min-height: clamp(88px, 6.76vw, 120px);
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  overflow: hidden;
  margin: -14px -22px 0;
  padding: 8px 22px;
  background: #e4efff url('../assets/knowledge-header.png') center top / 100% 100% no-repeat;
}

.knowledge-heading > .el-icon {
  color: #397cc9;
  font-size: 28px;
}

.knowledge-heading h1 {
  flex: 0 0 auto;
  margin: 0;
  color: #173a75;
  font-size: 30px;
  font-weight: 700;
}

.knowledge-heading p {
  margin: 4px 0 0 2px;
  color: #6c7d98;
  font-size: 15px;
}



.knowledge-tabs {
  display: flex;
  min-height: 54px;
  align-items: stretch;
  gap: 8px;
  padding: 0 8px;
  border-bottom: 1px solid #e5eaf3;
  background: rgba(255, 255, 255, 0.62);
}

.knowledge-tabs button {
  position: relative;
  min-width: 112px;
  padding: 0 16px;
  border: 0;
  background: transparent;
  color: #354765;
  cursor: pointer;
  font: inherit;
  font-size: 16px;
  font-weight: 600;
}

.knowledge-tabs button.active {
  color: #1769d2;
  font-weight: 700;
}

.knowledge-tabs button.active::after {
  position: absolute;
  right: 3px;
  bottom: -1px;
  left: 3px;
  height: 3px;
  border-radius: 3px 3px 0 0;
  background: #287cf0;
  content: "";
}

.knowledge-layout {
  display: grid;
  grid-template-columns: minmax(250px, 0.29fr) minmax(0, 1fr);
  gap: 14px;
  margin-top: 12px;
}

.knowledge-card {
  min-width: 0;
  border: 1px solid var(--color-border);
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 3px 12px rgba(37, 76, 133, 0.035);
}

.category-panel {
  min-height: 570px;
  padding: 16px 14px;
}

.category-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 12px;
}

.category-title h2,
.stats-card h2,
.recent-heading h2 {
  margin: 0;
  color: #273d62;
  font-size: 18px;
  font-weight: 700;
}

.category-title .el-button {
  font-size: 13px;
}

.category-title .el-icon {
  margin-right: 3px;
}

.category-search :deep(.el-input__wrapper) {
  min-height: 40px;
}

.category-tree {
  display: flex;
  flex-direction: column;
  gap: 11px;
  margin-top: 14px;
}

.category-group {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.category-entry {
  display: flex;
  min-width: 0;
  min-height: 34px;
  align-items: center;
  gap: 7px;
  padding: 4px 6px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: #344563;
  cursor: pointer;
  font: inherit;
  font-size: 14px;
  text-align: left;
}

.category-entry:hover,
.category-entry.selected {
  background: #edf4ff;
  color: #1769d2;
}

.category-entry span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.category-entry small {
  flex: 0 0 auto;
  color: #6c7d98;
  font-size: 13px;
}

.category-caret {
  color: #7385a0;
  font-size: 13px;
}

.category-folder {
  color: #4387dc;
  font-size: 16px;
}

.category-child {
  padding-left: 32px;
}

.child-marker {
  color: #94a4bc;
  font-size: 14px;
}

.knowledge-main {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 14px;
}

.document-card {
  padding: 14px 14px 8px;
}

.document-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
}

.document-search {
  min-width: 200px;
  flex: 1;
}

.document-search :deep(.el-input__wrapper),
.toolbar-select :deep(.el-select__wrapper) {
  min-height: 42px;
}

.toolbar-select {
  width: 150px;
  flex: 0 0 auto;
}

.source-select {
  width: 160px;
}

.toolbar-actions {
  display: flex;
  gap: 10px;
  flex: 0 0 auto;
  margin-left: auto;
}

.toolbar-actions .el-button {
  height: 42px;
  margin: 0;
  flex: 1;
  font-size: 15px;
}

.document-table-scroll {
  overflow-x: auto;
}

.knowledge-table {
  width: 100%;
  min-width: 840px;
  border-collapse: collapse;
  color: #344563;
  font-size: 14px;
  text-align: left;
  white-space: nowrap;
}

.knowledge-table thead {
  height: 44px;
  background: #f0f4fc;
}

.knowledge-table th {
  color: #405578;
  font-size: 14px;
  font-weight: 700;
}

.knowledge-table td,
.knowledge-table th {
  padding: 8px 9px;
}

.knowledge-table tbody tr {
  height: 52px;
  border-bottom: 1px solid #edf1f6;
}

.knowledge-table tbody tr:last-child {
  border-bottom: 0;
}

.select-col {
  width: 40px;
  text-align: center;
}

.document-title-cell {
  display: table-cell;
  max-width: 270px;
  overflow: hidden;
  color: #2d4265;
  text-overflow: ellipsis;
}

.document-title-cell .el-icon {
  margin-right: 6px;
  color: #6c8fbf;
  vertical-align: -2px;
  font-size: 16px;
}

.document-category,
.source-pill {
  display: inline-block;
  max-width: 130px;
  overflow: hidden;
  padding: 4px 8px;
  border-radius: 14px;
  background: #edf4ff;
  color: #3475c6;
  font-size: 13px;
  font-weight: 600;
  text-overflow: ellipsis;
  vertical-align: middle;
}

.source-pill {
  background: #f1f3f7;
  color: #586a83;
}

.source-pill.source-ai {
  background: #eaf3ff;
  color: #3475c6;
}

.document-status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #20966b;
  font-size: 13px;
  font-weight: 600;
}

.document-status i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #34b984;
}

.document-status-pending {
  color: #d78c35;
}

.document-status-pending i {
  background: #f1a43b;
}

.document-status-disabled {
  color: #7b8799;
}

.document-status-disabled i {
  background: #9ba5b4;
}

.updated-date {
  font-variant-numeric: tabular-nums;
}

.document-actions {
  display: flex;
  align-items: center;
  gap: 11px;
}

.document-actions button {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 0;
  border: 0;
  background: transparent;
  color: #2874cc;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  font-weight: 600;
}

.document-actions .el-icon {
  font-size: 14px;
}

.document-actions .delete-action {
  color: #df6969;
}

.no-documents {
  height: 100px;
  color: #8795ac;
  text-align: center;
}

.document-footer {
  display: flex;
  min-height: 42px;
  align-items: center;
  justify-content: space-between;
  padding: 0 7px;
  color: #6c7d98;
  font-size: 13px;
}

.knowledge-bottom-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.stats-card,
.recent-card {
  min-height: 160px;
  padding: 15px 18px;
}

.stats-items {
  display: flex;
  min-height: 99px;
  align-items: center;
  justify-content: space-around;
  gap: 10px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 11px;
}

.stat-icon {
  display: grid;
  width: 46px;
  height: 46px;
  place-items: center;
  border-radius: 11px;
  font-size: 22px;
}

.stat-blue {
  background: #edf4ff;
  color: #347ce0;
}

.stat-green {
  background: #eaf8f1;
  color: #40b383;
}

.stat-orange {
  background: #fff5e8;
  color: #e9a43c;
}

.stat-item > div {
  display: flex;
  flex-direction: column;
}

.stat-item strong {
  color: #253e69;
  font-size: 25px;
  font-weight: 700;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
}

.stat-item:first-child strong {
  color: #2874d6;
}

.stat-item span:not(.stat-icon) {
  color: #72829a;
  font-size: 13px;
}

.recent-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.recent-heading button {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  border: 0;
  background: transparent;
  color: #72829a;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
}

.recent-row {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 9px;
  padding: 8px 2px;
  color: #354765;
  font-size: 14px;
}

.recent-row > i {
  width: 9px;
  height: 9px;
  flex: 0 0 auto;
  border: 2px solid #72a8e1;
  border-radius: 50%;
  background: #edf5ff;
}

.recent-row span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.recent-row time {
  flex: 0 0 auto;
  margin-left: auto;
  color: #7b8aa1;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}

.import-upload-icon {
  color: #3a85e3;
  font-size: 38px;
}

.upload-tip {
  margin-top: 7px;
  color: #8795ac;
  font-size: 13px;
}

.full-width {
  width: 100%;
}

.document-detail h3 {
  margin: 0 0 15px;
  color: #203a68;
  font-size: 19px;
}

.document-detail > div {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid #eef1f6;
  font-size: 14px;
}

.document-detail > div span {
  color: #7a8aa2;
}

.document-detail > div strong {
  color: #344563;
  font-weight: 600;
}

.document-detail > p {
  margin: 15px 0 0;
  color: #63748f;
  font-size: 14px;
  line-height: 1.7;
}

@media (max-width: 1300px) {
  .document-search {
    flex-basis: 100%;
  }

  .knowledge-layout {
    grid-template-columns: minmax(220px, 0.28fr) minmax(0, 1fr);
    gap: 10px;
  }
}

@media (max-width: 850px) {
  .knowledge-layout {
    grid-template-columns: 1fr;
  }

  .category-panel {
    min-height: 0;
  }

  .category-tree {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .knowledge-bottom-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 600px) {
  .knowledge-heading {
    min-height: 0;
    flex-wrap: wrap;
    gap: 7px;
    margin-right: -12px;
    margin-left: -12px;
    padding: 10px 12px;
    background-position: center top;
  }

  .knowledge-heading h1 {
    font-size: 25px;
  }

  .knowledge-heading p {
    order: 4;
    width: 100%;
    margin: -4px 0 0;
    font-size: 13px;
  }

  .knowledge-tabs {
    overflow-x: auto;
    gap: 0;
    padding: 0;
  }

  .knowledge-tabs button {
    min-width: 88px;
    padding: 0 9px;
    font-size: 14px;
  }

  .category-tree {
    grid-template-columns: 1fr;
    gap: 6px;
  }

  .document-toolbar {
    gap: 8px;
  }

  .toolbar-select {
    width: calc(50% - 4px);
  }

  .source-select {
    width: calc(50% - 4px);
  }

  .toolbar-actions {
    width: 100%;
    gap: 8px;
  }

  .toolbar-actions .el-button {
    padding-inline: 6px;
  }

  .document-card {
    padding: 10px 8px 6px;
  }

  .knowledge-table {
    min-width: 840px;
  }

  .stats-card,
  .recent-card {
    padding-right: 12px;
    padding-left: 12px;
  }

  .stats-items {
    gap: 5px;
  }

  .stat-item {
    gap: 6px;
  }

  .stat-icon {
    width: 36px;
    height: 36px;
    font-size: 18px;
  }

  .stat-item strong {
    font-size: 20px;
  }
}

.toolbar-actions .el-button[aria-label] { flex: none; width: 42px; padding: 0; }
.document-table-scroll { --list-height: clamp(300px, calc(100dvh - 515px), 610px); }
@media (max-width: 1450px) {
  .document-search { flex-basis: 100%; }
}
@media (max-width: 1200px) {
  .toolbar-actions { width: 100%; }
  .toolbar-select { width: calc(50% - 6px); }
}
@media (max-width: 700px) {
  .toolbar-actions { gap: 5px; }
  .toolbar-actions .el-button { padding: 0 4px; font-size: 13px; }
  .toolbar-actions .el-button[aria-label] { width: 34px; }
}
</style>

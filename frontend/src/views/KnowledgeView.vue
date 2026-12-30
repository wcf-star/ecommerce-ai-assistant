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
  deleteKnowledgeCategory,
  importKnowledge, checkKnowledgeFile,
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

const pageRows = documents
const total = ref(0)
const recentDocuments = ref([])
let request = 0
watch([keyword, activeTab, selectedCategory, statusFilter, sourceFilter], (_, __, cleanup) => {
  selectedDocumentIds.value = []
  if (page.value !== 1) { page.value = 1; return }
  const timer = setTimeout(loadKnowledgeData, 220)
  cleanup(() => clearTimeout(timer))
})
watch(page, loadKnowledgeData)

async function loadKnowledgeData() {
  const id = ++request
  loading.value = true
  try {
    const name = selectedCategory.value
    const group = categories.value.find(g => g.name === name)
    const data = await fetchKnowledgeData({ page: page.value, tab: activeTab.value, q: keyword.value,
      status: statusFilter.value, source: sourceFilter.value,
      categories: name ? [name, ...(group?.children || []).map(c => c.name)] : [] })
    if (id !== request) return
    total.value = data.total
    recentDocuments.value = data.recent
    if (page.value > 1 && !data.items.length) page.value = Math.max(1, Math.ceil(data.total / 10))
    categories.value = data.categories
    documents.value = data.items
    stats.value = data.stats
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '知识库数据加载失败')
  } finally {
    if (id === request) loading.value = false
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

const checks = ref({})
const ready = computed(() => importFiles.value.length > 0 &&
  importFiles.value.every(f => checks.value[f.uid]?.length > 0))
async function validateFile(file) {
  checks.value[file.uid] = {}
  try { checks.value[file.uid] = { length: await checkKnowledgeFile(file.raw) } }
  catch (e) { checks.value[file.uid] = { error: e.response?.data?.detail || e.message } }
}

async function importKnowledgeFiles() {
  if (!importFiles.value.length) return ElMessage.warning('请先选择需要导入的文件')
  loading.value = true
  try {
    await importKnowledge(importFiles.value.map(file => file.raw), importCategory.value)
    importDialog.value = false
    page.value = 1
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

async function removeCategory({ name, count }) {
  if (count) return ElMessage.warning(`「${name}」下还有 ${count} 篇文档，请先移至其他分类`)
  try {
    await ElMessageBox.confirm(`确定删除空分类「${name}」吗？`, '删除分类', {
      confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning',
    })
    await deleteKnowledgeCategory(name)
    if (importCategory.value === name) importCategory.value = '商品参数'
    if (selectedCategory.value === name) selectedCategory.value = ''
    categorySearch.value = ''
    await loadKnowledgeData()
    ElMessage.success('分类已删除')
  } catch (error) {
    if (error === 'cancel' || error === 'close') return
    ElMessage.error(error.response?.data?.detail || '分类删除失败')
    await loadKnowledgeData()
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
            <div class="category-row">
            <button
              class="category-entry"
              :class="{ selected: selectedCategory === category.name }"
              @click="chooseCategory(category.name)"
            >
              <el-icon class="category-caret"><ArrowDown /></el-icon>
              <el-icon class="category-folder"><component :is="categoryIcon(category)" /></el-icon>
              <span>{{ category.name }}</span><small>({{ category.count }})</small>
            </button>
            <button v-if="category.id.startsWith('custom-')" class="category-delete"
              :aria-label="'删除分类：' + category.name" title="删除分类" :disabled="loading"
              @click="removeCategory(category)"><el-icon><Delete /></el-icon></button>
            </div>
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
                      :model-value="total > 0 && pageRows.every((document) => selectedDocumentIds.includes(document.id))"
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
                <tr v-if="!total">
                  <td colspan="8" class="no-documents">暂无匹配的知识文档</td>
                </tr>
              </tbody>
            </table>
          </div>
          <footer class="document-footer">
            <span>共 {{ total }} 条文档<span v-if="selectedDocumentIds.length">，已选 {{ selectedDocumentIds.length }} 条</span></span>
            <el-pagination v-model:current-page="page" size="small" layout="prev, pager, next" :total="total" :page-size="10" />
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

    <el-dialog v-model="importDialog" title="批量导入知识文档" width="min(520px, 94vw)" destroy-on-close @closed="importFiles = []; checks = {}">
      <el-select v-model="importCategory" aria-label="导入分类" style="margin-bottom: 14px">
        <el-option v-for="category in allCategoryNames" :key="category" :value="category" />
      </el-select>
      <el-upload v-model:file-list="importFiles" drag multiple :auto-upload="false" :disabled="loading"
        @change="validateFile" :limit="10" :on-exceed="() => ElMessage.warning('每批最多 10 个文件')"
        accept=".docx,.txt,.md,.xlsx,.csv">
        <el-icon class="import-upload-icon"><Upload /></el-icon>
        <div class="el-upload__text">拖拽文件到此处，或 <em>点击上传</em></div>
        <template #tip><div class="upload-tip">支持 DOCX、XLSX 和 UTF-8 编码的 TXT、MD、CSV。每次最多 10 个文件，每个不超过 5 MB、50 万字符。导入后可先用关键词检索，向量索引在后台更新。</div></template>
      </el-upload>
      <div v-for="f in importFiles" :key="f.uid" class="upload-tip" style="overflow-wrap:anywhere">
        {{ f.name }}　<span v-if="checks[f.uid]?.error" style="color:var(--el-color-danger)">{{ checks[f.uid].error }}</span>
        <span v-else>{{ checks[f.uid]?.length ? checks[f.uid].length.toLocaleString() + ' 字符，校验通过' : '校验中…' }}</span>
      </div>
      <template #footer>
        <el-button @click="importDialog = false">取消</el-button>
        <el-button type="primary" :loading="loading"  :disabled="!ready" @click="importKnowledgeFiles">开始导入</el-button>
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
        <el-form-item label="正文"><el-input v-model="editingDocument.content" type="textarea" :rows="6" maxlength="500000" /></el-form-item>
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

<style scoped src="./Knowledge.css"></style>

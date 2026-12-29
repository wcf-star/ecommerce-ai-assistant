<script setup>
import { usePageRefresh } from '../api/client'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import MaterialHistoryDetail from '../components/MaterialHistoryDetail.vue'
import {
  Aim,
  PriceTag, Star, Tickets, Grid, Reading, ChatDotRound,
  ArrowDown,
  ArrowRight,
  CircleCheckFilled,
  Clock,
  CopyDocument,
  Document,
  MagicStick,
  UploadFilled,
} from '@element-plus/icons-vue'
import {
  parseAttachment,
  fetchGeneratedMaterials,
  fetchPositioningHistory,
  generateProductMaterials,
  submitMaterialForReview,
} from '../api/positioning'
import {
  fetchPageStrategyAttachments,
  removePageStrategyAttachment,
} from '../api/strategy'

const exampleParams = '无线蓝牙耳机，支持降噪，续航 30 小时，Type-C 充电'
const productParameters = ref(exampleParams)
const category = ref('无线蓝牙耳机')
const generationError = ref('')
const usingExampleCategory = ref(true)
function checkExampleCategory(value) {
  if (usingExampleCategory.value && !value.includes('耳机')) {
    category.value = ''
    usingExampleCategory.value = false
  }
}
function generationWarning(message) {
  generationError.value = message
  ElMessage.warning(message)
}
const actor = ref(localStorage.getItem('workflow-actor') || '')
const targetMarket = ref('国内市场')
const targetAudience = ref('18-35 岁 年轻用户')
const selectedFiles = ref([])
const strategyAttachments = ref([])
const isExample = computed(() => category.value === '无线蓝牙耳机' && productParameters.value === exampleParams)
function clearExample() {
  if (!isExample.value) return
  category.value = ''
  productParameters.value = ''
  usingExampleCategory.value = false
}
const history = ref([])
const generated = ref(null)
const activeTab = ref('title')
const expanded = ref(false)
const operation = ref('')
const loading = computed(() => !!operation.value)
const historyError = ref(false)
const previewLimit = computed(() => activeTab.value === 'title' ? 100 : 190)
const hasPreview = computed(() => !!previewText.value &&
  (activeTab.value !== 'title' || !!generated.value?.title) &&
  (activeTab.value !== 'instructions' || !!generated.value?.instructions))

function resetPreview() {
  activeTab.value = 'title'
  expanded.value = false
  showBasis.value = false
}

const showBasis = ref(false)
const detailVisible = ref(false)
const selectedRecord = ref(null)
const detail = ref(null)
const detailError = ref('')
const resultCard = ref(null)
let focusResult = false
let detailRequest
const historyFilter = ref('all')
const filteredHistory = history
const historyPage = ref(1)
const historyTotal = ref(0)
watch(historyFilter, () => {
  if (historyPage.value === 1) loadHistory()
  else historyPage.value = 1
})
watch(historyPage, loadHistory)
const previewText = computed(() => {
  if (!generated.value) return ''
  if (activeTab.value === 'title') return generated.value.title || '标题缺失，请在审核中心补充'
  if (activeTab.value === 'sellingPoints') return generated.value.sellingPoints?.join('\n') || ''
  if (activeTab.value === 'instructions') return generated.value.instructions || '暂无使用说明'
  if (activeTab.value === 'detail') return generated.value.detail || ''
  if (activeTab.value === 'parameters') {
    return generated.value.parameters?.map((item) => `${item.label}：${item.value}`).join('\n') || ''
  }
  return generated.value.faq?.map((item) => `Q：${item.question}\nA：${item.answer}`).join('\n\n') || ''
})
const previewTabs = [
  { id: 'title', icon: PriceTag, hint: '突出商品品类、规格与主要卖点', label: '商品标题' },
  { id: 'sellingPoints', icon: Star, hint: '结合使用场景说明产品优势', label: '卖点文案' },
  { id: 'detail', icon: Tickets, hint: '规划详情页的展示顺序与重点', label: '详情页提纲' },
  { id: 'parameters', icon: Grid, hint: '整理规格、功能与关键参数', label: '参数表' },
  { id: 'instructions', icon: Reading, hint: '说明操作步骤和使用注意事项', label: '使用说明' },
  { id: 'faq', icon: ChatDotRound, hint: '整理买家常见问题与参考答复', label: 'FAQ' },
]
const STATUS_LABELS = {
  draft: '待提交审核',
  pending_review: '待审核',
  reviewing: '审核中',
  approved: '已通过',
  rejected: '已驳回',
}
function statusLabel(status) {
  return STATUS_LABELS[status] || status || '草稿'
}

async function loadHistory() {
  if (loading.value) return
  operation.value = 'history'
  try {
    const { items: rows, total } = await fetchPositioningHistory({ page: historyPage.value, status: historyFilter.value })
    historyTotal.value = total
    historyError.value = false
    history.value = rows
  } catch (error) {
    historyError.value = true
    ElMessage.error('历史记录加载失败，请检查后端服务并重试')
  } finally {
    operation.value = ''
  }
}

async function loadStrategyAttachments() {
  try {
    strategyAttachments.value = await fetchPageStrategyAttachments('materials')
  } catch (error) {
    ElMessage.error(typeof error.response?.data?.detail === 'string' ? error.response.data.detail : error instanceof Error ? error.message : '市场策略加载失败')
  }
}

async function removeStrategyAttachment(attachment) {
  try {
    await removePageStrategyAttachment(attachment.id)
    strategyAttachments.value = strategyAttachments.value.filter((item) => item.id !== attachment.id)
    ElMessage.success('已移除市场策略')
  } catch (error) {
    ElMessage.error(typeof error.response?.data?.detail === 'string' ? error.response.data.detail : error instanceof Error ? error.message : '移除市场策略失败')
  }
}

function onFileChange(file) {
  if (!/\.(xlsx|csv|txt)$/i.test(file.name) || file.size > 2000000 || (selectedFiles.value.length >= 5 && !selectedFiles.value.some(f => f.name === file.name))) {
    return ElMessage.warning('支持 5 个以内的 XLSX、CSV 或 TXT，每个最多 2 MB')
  }
  selectedFiles.value = [...selectedFiles.value.filter(f => f.name !== file.name), file]
}

async function generate(saved = null) {
  if (loading.value && !saved) return
  generationError.value = ''
  const selected = strategyAttachments.value.filter(a => a.category === category.value.trim())
  if (!category.value.trim()) return generationWarning('请填写商品品类')
  if (!saved && strategyAttachments.value.length && selected.length !== 1) {
    return generationWarning('请保留一份与商品品类匹配的市场策略，或移除附件')
  }
  const strategy = saved || selected[0]
  if (!productParameters.value.trim()) {
    generationWarning('请先填写产品参数')
    return
  }
  operation.value = 'generate'
  try {
    const analysisAttachments = await Promise.all(selectedFiles.value.map(parseAttachment))
    if (analysisAttachments.reduce((sum, f) => sum + f.text.length, 0) > 24000) {
      return generationWarning('竞品资料合计不能超过 24000 字')
    }
    generated.value = await generateProductMaterials({
      product: productParameters.value.trim(),
      market: targetMarket.value,
      audience: targetAudience.value,
      category: category.value.trim(),
      strategyMarkdown: strategy?.markdown,
      strategyId: strategy?.reportId || undefined,
      attachments: analysisAttachments,
    })
    resetPreview()
    operation.value = ''
    if (historyPage.value === 1) await loadHistory()
    else historyPage.value = 1
    ElMessage.success('商品定位与上架资料已生成')
  } catch (error) {
    const detail = error.response?.data?.detail
    generationError.value = typeof detail === 'string' ? detail :
      error.response?.status >= 500 ? '生成服务暂时不可用，请检查后端后重试' :
      error.code === 'ECONNABORTED' ? '等待生成超时，请先刷新历史记录确认是否已保存' :
      '生成失败，请检查产品参数、附件及网络连接后重试'
    ElMessage.error(generationError.value)
  } finally {
    operation.value = ''
  }
}

function viewHistory(item) {
  if (loading.value || detailVisible.value) return
  selectedRecord.value = item
  detailVisible.value = true
  loadDetail()
}

async function loadDetail() {
  detailRequest?.abort()
  const request = new AbortController()
  detailRequest = request
  const item = selectedRecord.value
  detail.value = null
  detailError.value = ''
  try {
    const data = await fetchGeneratedMaterials(item.id, request.signal)
    if (request.signal.aborted) return
    detail.value = data
    item.status = data.status
    item.position = data.position
  } catch (error) {
    if (request.signal.aborted) return
    detailError.value = error.response?.status === 404
      ? '这条记录已不存在，请返回并刷新列表。'
      : '暂时无法加载商品资料，请稍后重试。'
  }
}

watch(detailVisible, visible => {
  if (!visible) detailRequest?.abort()
})

function openInResult() {
  generated.value = detail.value
  resetPreview()
  focusResult = true
  detailVisible.value = false
}

// 等弹窗恢复焦点后再定位，避免浏览器把页面重新滚回历史记录。
function afterDialogClosed() {
  if (!focusResult) return
  focusResult = false
  resultCard.value?.focus({ preventScroll: true })
  resultCard.value?.scrollIntoView({ block: 'start' })
}

async function submitForReview(record) {
  if (loading.value || record?.status !== 'draft' || !record.id) return
  try {
    if (!actor.value.trim()) return ElMessage.warning('请填写操作人')
    localStorage.setItem('workflow-actor', actor.value.trim())
    operation.value = 'submit'
    const updated = await submitMaterialForReview(record.id, actor.value.trim())
    if (generated.value?.id === record.id) generated.value = updated
    if (detail.value?.id === record.id) detail.value = updated
    const row = history.value.find(item => item.id === record.id)
    if (row) row.status = updated.status
    operation.value = ''
    await loadHistory()
    ElMessage.success('已提交审核')
  } catch (error) {
    ElMessage.error(typeof error.response?.data?.detail === 'string' ? error.response.data.detail : error instanceof Error ? error.message : '提交审核失败')
  } finally {
    operation.value = ''
  }
}

async function regenerate(item) {
  if (loading.value) return
  operation.value = 'restore'
  try {
    const old = await fetchGeneratedMaterials(item.id)
    const originalParams = old.basis?.originalParams || old
    usingExampleCategory.value = false
    category.value = originalParams.category || ''
    productParameters.value = old.product
    targetMarket.value = old.market
    targetAudience.value = old.audience
    selectedFiles.value = old.basis?.files || []
    if (old.attachments?.length && !selectedFiles.value.length) {
      return ElMessage.warning('历史记录仅含附件名，请重新添加原始资料后生成')
    }
    await generate({
      markdown: old.basis?.marketStrategy,
      reportId: old.basis?.marketStrategyId,
    })
  } catch {
    ElMessage.error('无法恢复原始资料')
  } finally {
    operation.value = ''
  }
}

async function copyPreview() {
  try {
    await navigator.clipboard.writeText(previewText.value)
    ElMessage.success('已复制到剪贴板')
  } catch (error) {
    ElMessage.error(typeof error.response?.data?.detail === 'string' ? error.response.data.detail : error instanceof Error ? `复制失败：${error.message}` : '复制失败，请检查浏览器剪贴板权限')
  }
}

onMounted(() => {
  loadHistory()
  loadStrategyAttachments()
  window.addEventListener('strategy-attachments-changed', loadStrategyAttachments)
})

onUnmounted(() => {
  detailRequest?.abort()
  window.removeEventListener('strategy-attachments-changed', loadStrategyAttachments)
})
usePageRefresh('materials', () => { loadHistory(); loadStrategyAttachments() })
</script>

<template>
  <section class="materials-page">
    <header class="materials-heading">
      <el-icon class="materials-heading-icon"><Aim /></el-icon>
      <div>
        <h1>商品定位与上架资料生成</h1>
        <p>结合产品参数与竞品资料，生成定位建议和上架文案</p>
      </div>
    </header>

    <div class="materials-grid">
      <section class="materials-card product-form-card">
        <div class="card-title-row form-title">
          <h2><el-icon><Document /></el-icon>商品信息</h2>
          <button v-if="isExample" class="example-clear" :disabled="loading" @click="clearExample">清空示例</button>
        </div>
        <el-form :disabled="loading" label-position="top" @submit.prevent="generate()">
          <div class="field-pair">
            <el-form-item required label="商品品类">
              <el-input v-model="category" @input="usingExampleCategory = false" maxlength="100" placeholder="与市场分析品类一致" />
            </el-form-item>
            <el-form-item label="操作人">
              <el-input v-model="actor" maxlength="64" placeholder="提交审核时必填" />
            </el-form-item>
          </div>
          <el-form-item required label="产品参数">
            <el-input
              v-model="productParameters" @input="checkExampleCategory"
              type="textarea"
              maxlength="500"
              show-word-limit
              :autosize="{ minRows: 4, maxRows: 6 }"
              placeholder="填写产品名称、功能、材质、规格等关键信息"
            />
          </el-form-item>

          <el-form-item required label="目标市场">
            <el-radio-group v-model="targetMarket" class="market-radio-group">
              <el-radio value="国内市场">国内市场</el-radio>
              <el-radio value="海外市场">海外市场</el-radio>
              <el-radio value="其他">其他</el-radio>
            </el-radio-group>
          </el-form-item>

          <el-form-item required label="目标人群">
            <el-select v-model="targetAudience" class="full-width">
              <el-option label="18-35 岁 年轻用户" value="18-35 岁 年轻用户" />
              <el-option label="家庭用户" value="家庭用户" />
              <el-option label="学生群体" value="学生群体" />
              <el-option label="职场人群" value="职场人群" />
              <el-option label="运动爱好者" value="运动爱好者" />
            </el-select>
          </el-form-item>

          <el-form-item label="竞品资料（选填）">
            <el-upload
              class="competitor-upload"
              drag
              multiple
              :auto-upload="false"
              :show-file-list="false"
              accept=".xlsx,.csv,.txt"
              :on-change="onFileChange"
            >
              <div class="upload-prompt">
                <el-icon><UploadFilled /></el-icon>
                <strong>点击上传或拖入竞品文件</strong>
                <span>支持 XLSX、UTF-8 CSV/TXT，合计最多 24000 字</span>
              </div>
            </el-upload>
            <div v-if="selectedFiles.length" class="selected-files">
              <el-tag v-for="file in selectedFiles" :key="file.name" :closable="!loading" @close="selectedFiles = selectedFiles.filter((item) => item.name !== file.name)">
                {{ file.name }}
              </el-tag>
            </div>
            <div v-if="strategyAttachments.length" class="attached-strategies">
              <div class="attached-strategies-heading">
                <el-icon><Document /></el-icon>
                <strong>已添加的市场策略</strong>
              </div>
              <el-tag
                v-for="attachment in strategyAttachments"
                :key="attachment.id"
                type="primary"
                :closable="!loading"
                effect="plain"
                @close="removeStrategyAttachment(attachment)"
              >
                {{ attachment.title }}
              </el-tag>
            </div>
          </el-form-item>

          <el-alert v-if="generationError" type="error" :title="generationError" show-icon @close="generationError = ''" />
          <el-button class="generate-button" type="primary" :loading="operation === 'generate'" @click="generate()">
            <el-icon v-if="!loading"><MagicStick /></el-icon>
            {{ operation === 'generate' ? '正在生成...' : '生成定位与上架资料' }}
            <el-icon v-if="!loading"><ArrowRight /></el-icon>
          </el-button>
        </el-form>
      </section>

      <section ref="resultCard" class="materials-card result-card" tabindex="-1">
        <div class="card-title-row">
          <h2>
            <el-icon><MagicStick /></el-icon>
            {{ generated ? '定位建议' : '定位与上架资料' }}
          </h2>
          <div class="result-actions">
            <span v-if="generated" class="generated-label">#{{ generated.id }} · {{ statusLabel(generated.status) }}</span>
            <el-button
              v-if="generated?.status === 'draft'"
              type="primary"
              size="small"
              :disabled="loading"
              :loading="operation === 'submit'"
              @click="submitForReview(generated)"
            >
              提交审核
            </el-button>
          </div>
        </div>

        <el-alert v-if="operation === 'generate'" type="info" title="正在生成商品资料，请稍候。完成后将在这里显示新结果。" :closable="false" />
        <template v-if="generated">
          <p class="result-source">当前资料 · {{ generated.product }}</p>
          <div class="position-summary">
            <div class="position-core">
              <el-icon><Aim /></el-icon>
              <div>
                <strong>核心定位：{{ generated.position }}</strong>
                <p>{{ generated.concept }}</p>
              </div>
            </div>
            <ul>
              <li><el-icon><CircleCheckFilled /></el-icon><span>目标人群：{{ generated.audience }}</span></li>
              <li><el-icon><CircleCheckFilled /></el-icon><span>价格区间：{{ generated.priceRange }}</span></li>
              <li><el-icon><CircleCheckFilled /></el-icon><span>核心卖点：{{ generated.highlights?.join('、') || '未记录' }}</span></li>
            </ul>
          </div>

          <section class="preview-section">
            <h3>生成内容预览</h3>
            <div class="preview-tabs" role="tablist">
              <button
                v-for="tab in previewTabs"
                :key="tab.id"
                :class="{ active: activeTab === tab.id }"
                role="tab"
                :aria-selected="activeTab === tab.id"
                @click="activeTab = tab.id; expanded = false"
              >
                {{ tab.label }}
              </button>
            </div>
            <div class="preview-content">
              <div class="preview-copy-row">
                <div class="preview-copy-text" :class="{ 'preview-copy-text--multiline': activeTab !== 'title', 'is-expanded': expanded }">
                  {{ expanded ? previewText : previewText.slice(0, previewLimit) }}
                  <span v-if="!expanded && previewText.length > previewLimit">...</span>
                </div>
                <el-button class="copy-button" :disabled="!hasPreview" plain @click="copyPreview">
                  <el-icon><CopyDocument /></el-icon>复制
                </el-button>
              </div>
              <button
                v-if="previewText.length > previewLimit"
                class="expand-button"
                @click="expanded = !expanded"
              >
                {{ expanded ? '收起内容' : '查看更多内容' }}
                <el-icon><ArrowDown :class="{ 'rotate-up': expanded }" /></el-icon>
              </button>
            </div>
          </section>

          <section v-if="generated?.basis" class="basis-section">
            <button class="basis-heading" type="button" @click="showBasis = !showBasis">
              <h3>生成依据</h3>
              <el-icon><ArrowDown :class="{ 'rotate-up': showBasis }" /></el-icon>
            </button>
            <div v-if="showBasis" class="basis-content">
              <div class="basis-block">
                <h4>原始参数</h4>
                <p>{{ generated.basis.originalParams?.product }}</p>
                <p class="basis-muted">
                  市场：{{ generated.basis.originalParams?.market }} · 人群：{{ generated.basis.originalParams?.audience }}
                </p>
                <p v-if="generated.basis.originalParams?.attachments?.length" class="basis-muted">
                  竞品资料：{{ generated.basis.originalParams.attachments.join('、') }}
                </p>
              </div>
              <div v-if="generated.basis.competitorAnalysis" class="basis-block">
                <h4>竞品分析摘要</h4>
                <p>
                  样本量 {{ generated.basis.competitorAnalysis['样本量'] ?? '—' }} ·
                  价格中位数 {{ generated.basis.competitorAnalysis['价格中位数'] ?? '—' }} 元
                </p>
                <p v-if="generated.basis.competitorAnalysis['高频卖点']?.length">
                  高频卖点：{{ generated.basis.competitorAnalysis['高频卖点'].join('、') }}
                </p>
              </div>
              <div v-if="generated.basis.marketStrategy" class="basis-block">
                <h4>市场策略报告</h4>
                <div class="basis-markdown">{{ generated.basis.marketStrategy }}</div>
              </div>
            </div>
          </section>
        </template>

        <div v-else-if="operation !== 'generate'" class="brief">
          <div class="brief-summary">
            <div class="brief-title">
              <strong>{{ category.trim() || '待填写商品品类' }}</strong>
              <span>{{ isExample ? '示例输入' : '待生成' }}</span>
            </div>
            <p>{{ productParameters.trim() || '填写商品名称、主要功能、规格和材质，作为定位依据。' }}</p>
            <div class="brief-tags">
              <span>{{ targetMarket }}</span><span>{{ targetAudience }}</span>
              <span v-if="selectedFiles.length">{{ selectedFiles.length }} 份竞品文件</span>
              <span v-if="strategyAttachments.length">{{ strategyAttachments.length }} 份市场策略</span>
            </div>
          </div>
          <h3>商品定位建议</h3>
          <div class="position-plan">
            <el-icon><Aim /></el-icon>
            <span>核心定位</span><span>目标人群</span><span>建议价格区间</span><span>核心卖点</span>
          </div>
          <h3>上架资料清单</h3>
          <div class="output-list">
            <div v-for="tab in previewTabs" :key="tab.id">
              <el-icon><component :is="tab.icon" /></el-icon>
              <div><strong>{{ tab.label }}</strong><p>{{ tab.hint }}</p></div>
            </div>
          </div>
          <p class="brief-note">生成后自动保存为草稿，确认内容后可提交审核。</p>
        </div>
        <el-skeleton v-else animated :rows="6" style="margin-top: 24px" />
      </section>

      <section class="materials-card history-card">
        <div class="card-title-row history-title-row">
          <h2><el-icon><Clock /></el-icon>历史记录</h2>
          <div class="history-filter">
            <el-radio-group v-model="historyFilter" :disabled="loading" size="small">
              <el-radio-button value="all">全部</el-radio-button>
              <el-radio-button value="draft">待提交审核</el-radio-button>
              <el-radio-button value="pending_review">待审核</el-radio-button>
              <el-radio-button value="reviewing">审核中</el-radio-button>
              <el-radio-button value="approved">已通过</el-radio-button>
              <el-radio-button value="rejected">已驳回</el-radio-button>
            </el-radio-group>
          </div>
          <el-button :loading="operation === 'history'" :disabled="loading" @click="loadHistory()">刷新</el-button>
        </div>
        <el-alert v-if="historyError" title="历史记录加载失败，请点击刷新重试" type="error" :closable="false" />
        <div class="history-table-scroll list-viewport">
          <table class="materials-table history-table">
            <thead>
              <tr><th>编号 / 生成时间</th><th>产品参数</th><th>定位建议</th><th>状态</th><th>操作</th></tr>
            </thead>
            <tbody>
              <tr v-for="item in filteredHistory" :key="item.id">
                <td :title="item.createdAt"><strong>#{{ item.id }}</strong><time>{{ item.createdAt }}</time></td>
                <td :title="item.product">{{ item.product }}</td>
                <td :title="item.position">{{ item.position }}</td>
                <td><span class="history-status" :class="item.status">{{ statusLabel(item.status) }}</span></td>
                <td class="history-actions">
                  <button :disabled="loading" @click="viewHistory(item)">查看</button>
                  <button :disabled="loading" @click="regenerate(item)">重新生成</button>
                </td>
              </tr>
              <tr v-if="!filteredHistory.length"><td colspan="5" class="empty-table">暂无符合条件的历史记录</td></tr>
            </tbody>
          </table>
        </div>
        <el-pagination v-if="historyTotal > 10" v-model:current-page="historyPage"
          :total="historyTotal" :disabled="loading" layout="total, prev, pager, next" />
      </section>
    </div>

    <el-dialog
      v-model="detailVisible"
      :title="`商品资料详情 #${selectedRecord?.id ?? ''}`"
      width="min(800px, 94vw)"
      top="6vh"
      append-to-body
      destroy-on-close
      @closed="afterDialogClosed"
    >
      <div class="detail-scroll" tabindex="0">
        <MaterialHistoryDetail v-if="detail" :material="detail" />
        <el-result v-else-if="detailError" icon="warning" :title="detailError">
          <template #extra><el-button @click="loadDetail">重试</el-button></template>
        </el-result>
        <el-skeleton v-else animated :rows="6" aria-label="正在加载商品资料" />
      </div>
      <template #footer>
        <div class="detail-footer">
          <span v-if="detail" class="generated-label">{{ statusLabel(detail.status) }}</span>
          <el-input v-if="detail?.status === 'draft'" v-model="actor" class="submit-actor" maxlength="64"
            aria-label="操作人" placeholder="填写操作人姓名" :disabled="loading" />
          <el-button @click="detailVisible = false">关闭</el-button>
          <el-button v-if="detail" :disabled="loading" @click="openInResult">载入结果区</el-button>
          <el-button v-if="detail?.status === 'draft'" type="primary" :loading="operation === 'submit'"
            @click="submitForReview(detail)">提交审核</el-button>
        </div>
      </template>
    </el-dialog>
  </section>
</template>

<style scoped src="./Materials.css"></style>

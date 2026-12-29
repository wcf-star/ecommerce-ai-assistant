<script setup>
import PriceDistribution from '../components/PriceDistribution.vue'
import { usePageRefresh } from '../api/client'
usePageRefresh('market', loadAnalysis)
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ArrowRight,
  ChatDotRound,
  CircleCheckFilled,
  Download,
  Document,
  FolderAdd,
  Headset, Loading, Box, EditPen, Lightning,
  Histogram,
  List,
  MagicStick,
  Monitor,
  Opportunity,
  PieChart,
  PriceTag,
  Refresh,
  StarFilled,
  Trophy,
  WarningFilled,
} from '@element-plus/icons-vue'
import { fetchMarketAnalysis, fetchMarketProduct } from '../api/market'
import { attachStrategyToPage, fetchMarketStrategyReport } from '../api/strategy'
import marketStrategyArt from '../assets/market-strategy-art.png'
import { renderStrategyMarkdown } from '../utils/marketStrategy'

const categories = ['无线蓝牙耳机', '行李箱', '记号笔', '充电宝']
const priceBuyerColors = ['#4388ec', '#57b6df', '#5cc5ae', '#9bce71', '#f2bb62', '#ef936e', '#a18be0', '#e17cb2', '#91a3ba']
const selectedCategory = ref(categories[0])
const activeTab = ref('analysis')
const analysis = ref(null)
const loading = ref(false)
const loadFailed = ref(false)
const dataState = computed(() => {
  if (loading.value) return '正在获取数据'
  if (loadFailed.value) return '数据获取失败'
  if (!analysis.value) return '等待获取数据'
  return analysis.value.total ? '数据获取成功' : '暂无竞品数据'
})
const categoryIcons = { '无线蓝牙耳机': Headset, '充电宝': Lightning, '记号笔': EditPen }
let requestId = 0
const strategyDialogVisible = ref(false)
const addStrategyDialogVisible = ref(false)
const negativeReviewsDialogVisible = ref(false)
const productDialogVisible = ref(false)
const reviewsDialogVisible = ref(false)
const productDetail = ref(null)
const productDetailLoading = ref(false)
const buyerSortOrder = ref('')
const strategyLoading = ref(false)
const strategyError = ref('')
const strategyReport = ref(null)
const strategyContentRef = ref(null)
const targetPage = ref('')
const attachingStrategy = ref(false)
const targetPages = [
  { name: 'materials', label: '商品定位与上架资料生成' },
  { name: 'review', label: '审核中心' },
  { name: 'knowledge', label: '知识库' },
  { name: 'chat', label: '智能问答' },
]

const tableRows = computed(() => {
  const rows = [...(analysis.value?.products ?? [])]
  if (buyerSortOrder.value === 'asc') {
    return rows.sort((a, b) => Number(a.buyerCount || 0) - Number(b.buyerCount || 0))
  }
  if (buyerSortOrder.value === 'desc') {
    return rows.sort((a, b) => Number(b.buyerCount || 0) - Number(a.buyerCount || 0))
  }
  return rows
})
const priceBuyerDistribution = computed(() => analysis.value?.priceBuyerDistribution ?? [])
const totalBuyerCount = computed(() => priceBuyerDistribution.value
  .reduce((total, band) => total + Number(band.buyerCount || 0), 0))
const priceBuyerGradient = computed(() => {
  const total = priceBuyerDistribution.value.reduce((sum, band) => sum + Math.max(0, Number(band.value) || 0), 0)
  if (!total) return '#edf2f8'

  let position = 0
  const slices = priceBuyerDistribution.value
    .map((band, index) => {
      const value = Math.max(0, Number(band.value) || 0)
      if (!value) return null
      const start = position / total * 100
      position += value
      const end = position / total * 100
      return `${priceBuyerColors[index % priceBuyerColors.length]} ${start}% ${end}%`
    })
    .filter(Boolean)

  return `conic-gradient(${slices.join(', ')})`
})
const hoveredPriceBand = ref(null)
const buyerDonutTooltipPosition = ref({ x: 0, y: 0 })
const negativeReviewQuotes = computed(() => analysis.value?.negativeReviews ?? [])
const negativeReviewPreview = computed(() => negativeReviewQuotes.value.slice(0, 4))
const renderedStrategy = computed(() => strategyReport.value
  ? renderStrategyMarkdown(strategyReport.value.markdown)
  : '')

function formatBuyerCount(count) {
  if (count >= 10000) return `${(count / 10000).toFixed(1)}万`
  return Number(count).toLocaleString()
}

function toggleBuyerSort() {
  buyerSortOrder.value = buyerSortOrder.value === 'desc' ? 'asc' : 'desc'
}

function handleBuyerDonutHover(event) {
  const rect = event.currentTarget.getBoundingClientRect()
  const x = event.clientX - rect.left
  const y = event.clientY - rect.top
  const radius = Math.hypot(x - rect.width / 2, y - rect.height / 2) / Math.min(rect.width, rect.height)
  if (radius < 0.35 || radius > 0.5) {
    hoveredPriceBand.value = null
    return
  }

  const total = priceBuyerDistribution.value.reduce((sum, band) => sum + Math.max(0, Number(band.value) || 0), 0)
  if (!total) {
    hoveredPriceBand.value = null
    return
  }

  const angle = (Math.atan2(y - rect.height / 2, x - rect.width / 2) * 180 / Math.PI + 450) % 360
  const point = angle / 360 * total
  let position = 0
  hoveredPriceBand.value = priceBuyerDistribution.value.find((band) => {
    const value = Math.max(0, Number(band.value) || 0)
    const matches = value > 0 && point >= position && point < position + value
    position += value
    return matches
  }) ?? null
  buyerDonutTooltipPosition.value = { x, y }
}

async function loadAnalysis(isRefresh = false) {
  const id = ++requestId
  loading.value = true
  loadFailed.value = false
  analysis.value = null
  strategyReport.value = null
  try {
    const data = await fetchMarketAnalysis(selectedCategory.value)
    if (id !== requestId) return
    analysis.value = data
    if (isRefresh && data.total) ElMessage.success('市场数据已刷新')
  } catch {
    if (id === requestId) loadFailed.value = true
  } finally {
    if (id === requestId) loading.value = false
  }
}

async function openProductDetail(product) {
  productDialogVisible.value = true
  productDetailLoading.value = true
  productDetail.value = null
  try {
    productDetail.value = await fetchMarketProduct(product.id)
  } catch (error) {
    productDialogVisible.value = false
    ElMessage.error(error instanceof Error ? error.message : '商品详情加载失败')
  } finally {
    productDetailLoading.value = false
  }
}

async function openProductReviews(product) {
  reviewsDialogVisible.value = true
  productDetailLoading.value = true
  productDetail.value = null
  try {
    productDetail.value = await fetchMarketProduct(product.id)
  } catch (error) {
    reviewsDialogVisible.value = false
    ElMessage.error(error instanceof Error ? error.message : '商品评价加载失败')
  } finally {
    productDetailLoading.value = false
  }
}

onMounted(() => loadAnalysis())

let reportRequest
function stopPolling() {
  reportRequest?.abort()
  strategyLoading.value = false
}
onUnmounted(stopPolling)

async function openStrategyReport(refresh = false) {
  strategyDialogVisible.value = true
  strategyError.value = ''
  if (!refresh && strategyReport.value?.category === selectedCategory.value) return
  stopPolling()
  const request = new AbortController()
  reportRequest = request
  strategyLoading.value = true
  try {
    const report = await fetchMarketStrategyReport(selectedCategory.value, refresh, request.signal)
    if (!request.signal.aborted) strategyReport.value = report
  } catch {
    if (!request.signal.aborted) strategyError.value = '暂时无法获取报告，请检查网络后重试。'
  } finally {
    if (!request.signal.aborted) strategyLoading.value = false
  }
}

function retryStrategyReport() {
  openStrategyReport(!!strategyReport.value?.fallback)
}

function openAddStrategyDialog() {
  targetPage.value = ''
  addStrategyDialogVisible.value = true
}

async function confirmAddStrategy() {
  if (!strategyReport.value) {
    ElMessage.error('策略报告尚未加载，无法添加')
    return
  }
  if (!targetPage.value) {
    ElMessage.warning('请选择目标页面')
    return
  }
  attachingStrategy.value = true
  try {
    await attachStrategyToPage(strategyReport.value, targetPage.value)
    addStrategyDialogVisible.value = false
    ElMessage.success('策略已添加到目标页面')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '添加策略失败')
  } finally {
    attachingStrategy.value = false
  }
}

function reportFileName(extension) {
  const category = strategyReport.value?.category ?? 'market-strategy'
  const safeCategory = category.replace(/[\\/:*?"<>|]/g, '_')
  return `${safeCategory}-市场策略.${extension}`
}

async function downloadStrategyPdf() {
  await nextTick()
  if (!strategyContentRef.value || strategyLoading.value || strategyError.value) {
    ElMessage.error('策略报告尚未准备好，无法导出 PDF')
    return
  }
  const content = strategyContentRef.value
  const previousMaxHeight = content.style.maxHeight
  const previousOverflow = content.style.overflow
  try {
    content.style.maxHeight = 'none'
    content.style.overflow = 'visible'
    await nextTick()
    const { default: html2pdf } = await import('html2pdf.js')
    await html2pdf()
      .set({
        margin: [12, 12, 14, 12],
        filename: reportFileName('pdf'),
        image: { type: 'jpeg', quality: 0.98 },
        html2canvas: { scale: 2, useCORS: true, backgroundColor: '#ffffff' },
        jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' },
        pagebreak: { mode: ['css', 'legacy'] },
      })
      .from(content)
      .save()
  } catch (error) {
    ElMessage.error(error instanceof Error ? `PDF 导出失败：${error.message}` : 'PDF 导出失败')
  } finally {
    content.style.maxHeight = previousMaxHeight
    content.style.overflow = previousOverflow
  }
}

function downloadStrategyWord() {
  if (!strategyReport.value || strategyLoading.value || strategyError.value) {
    ElMessage.error('策略报告尚未准备好，无法导出 Word')
    return
  }
  try {
    const documentHtml = `<!doctype html><html><head><meta charset="utf-8"><style>
      body{font-family:"Microsoft YaHei",sans-serif;color:#344563;line-height:1.7}
      h1,h2,h3{color:#213e70}table{width:100%;border-collapse:collapse}
      th,td{border:1px solid #dce5f2;padding:8px;text-align:left}
      blockquote{border-left:4px solid #8bb8f5;padding-left:12px;color:#687d9c}
    @media (max-width: 700px) {
  .products-heading, .products-heading h2 { flex-wrap: wrap; height: auto; }
  .products-panel, .source-card, .data-status { min-width: 0; }
}
</style></head><body>${renderedStrategy.value}</body></html>`
    const blob = new Blob(['\ufeff', documentHtml], { type: 'application/msword;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = reportFileName('doc')
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  } catch (error) {
    ElMessage.error(error instanceof Error ? `Word 导出失败：${error.message}` : 'Word 导出失败')
  }
}
</script>

<template>
  <section class="market-page">
    <header class="page-heading">
      <div class="heading-copy">
        <h1>市场分析</h1>
        <p>导入竞品数据，分析市场趋势、价格分布与用户关注点</p>
      </div>
    </header>

    <div class="source-row">
      <section class="source-card">
        <label for="category-select">商品品类 <b>*</b></label>
        <el-select id="category-select" v-model="selectedCategory" class="category-select" @change="loadAnalysis()">
          <el-option v-for="category in categories" :key="category" :label="category" :value="category" />
        </el-select>
        <el-button class="fetch-button" type="primary" :loading="loading" @click="loadAnalysis()">
          <el-icon v-if="!loading"><MagicStick /></el-icon>
          获取竞品数据
        </el-button>
      </section>
      <section class="data-status">
        <div class="status-copy" aria-live="polite" :class="{ failed: loadFailed, muted: !analysis?.total }">
          <el-icon class="status-icon" :class="{ 'is-loading': loading }">
            <component :is="loading ? Loading : analysis?.total ? CircleCheckFilled : WarningFilled" />
          </el-icon>
          <strong>{{ dataState }}</strong>
          <template v-if="analysis">
            <span class="status-divider"></span>
            <span>共 {{ analysis.total }} 条商品</span>
            <span v-if="analysis.total && analysis.updatedAt">更新于 {{ analysis.updatedAt }}</span>
          </template>
        </div>
        <button class="refresh-button" type="button" aria-label="刷新数据" :disabled="loading" @click="loadAnalysis(true)">
          <el-icon :class="{ spinning: loading }"><Refresh /></el-icon>
        </button>
      </section>
    </div>

    <el-skeleton v-if="loading" animated :rows="6" style="margin-top:24px" />
    <el-empty v-else-if="!analysis?.total" :description="loadFailed ? '获取失败，请检查服务连接后重试' : selectedCategory + '暂无竞品数据'">
      <el-button v-if="loadFailed" type="primary" @click="loadAnalysis()">重新获取</el-button>
    </el-empty>
    <template v-else>
    <nav class="result-tabs" aria-label="分析数据类型">
      <button :class="{ active: activeTab === 'analysis' }" @click="activeTab = 'analysis'">分析结果</button>
      <button :class="{ active: activeTab === 'raw' }" @click="activeTab = 'raw'">原始数据</button>
    </nav>

    <template v-if="activeTab === 'analysis'">
      <div class="overview-grid">
        <section class="panel price-panel">
          <h2><el-icon class="heading-icon"><Histogram /></el-icon>价格区间分布</h2>
          <PriceDistribution :ranges="analysis.priceRanges" />
        </section>

        <section class="panel buyer-panel">
          <h2><el-icon class="heading-icon"><PieChart /></el-icon>付款人数占比（按价格区间）</h2>
          <div class="buyer-content">
            <div
              class="buyer-donut"
              :style="{ background: priceBuyerGradient }"
              role="img"
              :aria-label="`各价格区间付款人数占比，总付款人数${formatBuyerCount(totalBuyerCount)}`"
              @pointermove="handleBuyerDonutHover"
              @pointerleave="hoveredPriceBand = null"
            >
              <div class="buyer-donut-hole">
                <span>总付款人数</span>
                <strong>{{ formatBuyerCount(totalBuyerCount) }}</strong>
              </div>
              <div
                v-if="hoveredPriceBand"
                class="buyer-hover-tooltip"
                :style="{ left: `${buyerDonutTooltipPosition.x}px`, top: `${buyerDonutTooltipPosition.y}px` }"
              >
                <strong>{{ hoveredPriceBand.label }} 元</strong>
                <span>付款人数占比 {{ hoveredPriceBand.value }}%</span>
              </div>
            </div>
            <div class="buyer-legend">
              <div
                v-for="(band, index) in priceBuyerDistribution"
                :key="band.label"
                class="buyer-legend-item"
              >
                <i :style="{ backgroundColor: priceBuyerColors[index % priceBuyerColors.length] }"></i>
                <span>{{ band.label }} 元</span>
                <strong>{{ band.value }}%</strong>
              </div>
            </div>
          </div>
        </section>

        <section class="panel insight-panel">
          <div class="insight-copy">
            <h2><el-icon class="heading-icon"><Opportunity /></el-icon>市场分析结论</h2>
            <ul>
              <li v-for="finding in analysis?.findings ?? []" :key="finding">{{ finding }}</li>
            </ul>
          </div>
          <div class="earbud-art">
            <img :src="marketStrategyArt" alt="市场趋势上升示意图" />
          </div>
        </section>
      </div>

      <section class="panel tag-panel">
        <div class="tag-group">
          <h2><el-icon class="heading-icon"><PriceTag /></el-icon>高频关键词</h2>
          <div class="tag-list">
            <span v-for="keyword in analysis?.keywords ?? []" :key="keyword.label" class="keyword-tag">
              {{ keyword.label }} <small>({{ keyword.count }})</small>
            </span>
          </div>
        </div>
        <div class="tag-divider"></div>
        <div class="tag-group highlight-group">
          <h2><el-icon class="heading-icon"><StarFilled /></el-icon>高频卖点</h2>
          <div class="tag-list">
            <span v-for="highlight in analysis?.highlights ?? []" :key="highlight" class="keyword-tag">{{ highlight }}</span>
          </div>
        </div>
      </section>

      <div class="feedback-grid">
        <section class="panel word-panel">
          <h2><el-icon class="heading-icon"><ChatDotRound /></el-icon>评价词云</h2>
          <div class="word-cloud">
            <span
              v-for="word in analysis?.reviewTerms ?? []"
              :key="word.label"
              :class="[`word-${word.size}`, `word-${word.color}`]"
            >{{ word.label }}</span>
          </div>
        </section>

        <section class="panel risk-panel">
          <div class="risk-summary">
            <h2><el-icon class="heading-icon"><WarningFilled /></el-icon>差评风险汇总</h2>
            <div class="risk-ring"><span>中风险</span></div>
            <ul>
              <li v-for="risk in analysis?.risks ?? []" :key="risk.label">
                <el-icon><WarningFilled /></el-icon><span>{{ risk.label }}</span><strong>{{ risk.value }}%</strong>
              </li>
            </ul>
          </div>
          <div class="risk-reasons">
            <div class="risk-reasons-heading">
              <h3>典型差评原因</h3>
              <button type="button" @click="negativeReviewsDialogVisible = true">
                查看更多<el-icon><ArrowRight /></el-icon>
              </button>
            </div>
            <div class="negative-review-list">
              <div v-for="review in negativeReviewPreview" :key="review.id" class="negative-review">
                <el-icon><ChatDotRound /></el-icon>
                <span>{{ review.text }}</span>
              </div>
            </div>
          </div>
        </section>
      </div>
    </template>

    <section v-if="activeTab === 'analysis'" class="panel strategy-panel">
      <div class="strategy-heading">
        <h2><el-icon><Trophy /></el-icon>市场机会与产品策略 <span>核心建议</span></h2>
        <el-button type="primary" round @click="openStrategyReport()">
          查看完整策略<el-icon><ArrowRight /></el-icon>
        </el-button>
      </div>
      <div class="strategy-content">
        <section class="opportunity-card">
          <div class="opportunity-copy">
            <span class="opportunity-rank"><el-icon><Opportunity /></el-icon>机会方向 {{ analysis?.strategy?.opportunityRank }}</span>
            <div class="opportunity-title">
              <h3>{{ analysis?.strategy?.opportunityTitle }}</h3>
              <span>{{ analysis?.strategy?.priority }}</span>
            </div>
            <p>{{ analysis?.strategy?.opportunitySummary }}</p>
          </div>
          <el-icon class="opportunity-art" aria-hidden="true"><component :is="categoryIcons[selectedCategory] || Box" /></el-icon>
        </section>
        <section class="strategy-price">
          <h3><el-icon><PriceTag /></el-icon>建议测试价格带</h3>
          <strong>{{ analysis?.strategy?.recommendedPriceRange }}</strong>
          <p>{{ analysis?.strategy?.priceBasis }}</p>
        </section>
        <section class="strategy-reasons">
          <h3>机会依据</h3>
          <ul>
            <li v-for="reason in analysis?.strategy?.opportunityReasons ?? []" :key="reason">
              <el-icon><CircleCheckFilled /></el-icon>{{ reason }}
            </li>
          </ul>
        </section>
        <section class="strategy-product">
          <h3>产品画像建议</h3>
          <dl>
            <div><dt>产品形态：</dt><dd>{{ analysis?.strategy?.productForm }}</dd></div>
            <div><dt>核心卖点：</dt><dd>{{ analysis?.strategy?.coreSellingPoints }}</dd></div>
            <div><dt>价格定位：</dt><dd>{{ analysis?.strategy?.pricePositioning }}</dd></div>
          </dl>
        </section>
      </div>
    </section>

    <section v-else class="panel products-panel">
      <div class="products-heading">
        <h2>
          <el-icon class="heading-icon"><List /></el-icon>
          原始竞品数据
          <span class="product-count">（共 {{ analysis?.total ?? 0 }} 条）</span>
        </h2>
        <span class="raw-hint">共展示 {{ tableRows.length }} 款竞品</span>
      </div>
      <div class="table-scroll list-viewport">
        <table class="product-table">
          <thead>
            <tr>
              <th class="serial-col">序号</th>
              <th class="name-col">商品标题</th>
              <th>价格（元）</th>
              <th
                class="sortable-buyer-header"
                :aria-sort="buyerSortOrder === 'asc' ? 'ascending' : buyerSortOrder === 'desc' ? 'descending' : 'none'"
              >
                <button type="button" @click="toggleBuyerSort">
                  付款人数
                  <span class="sort-indicator" :class="{ active: buyerSortOrder }">
                    <i :class="{ active: buyerSortOrder === 'asc' }">▲</i>
                    <i :class="{ active: buyerSortOrder === 'desc' }">▼</i>
                  </span>
                </button>
              </th>
              <th>商品分类</th>
              <th class="highlights-col">核心卖点</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="product in tableRows" :key="product.id">
              <td>{{ product.id }}</td>
              <td class="product-name">
                <span class="product-thumb" aria-hidden="true">
                  <img v-if="product.image" :src="product.image" alt="" loading="lazy" />
                  <el-icon v-else><Monitor /></el-icon>
                </span>
                <span>{{ product.name }}</span>
              </td>
              <td>{{ product.price }}</td>
              <td>{{ product.buyers }}</td>
              <td><span class="category-pill">{{ product.category }}</span></td>
              <td class="product-highlights">{{ product.highlights }}</td>
              <td class="actions">
                <button @click="openProductDetail(product)">查看</button>
                <i></i>
                <button @click="openProductReviews(product)">查看评价</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    </template>
    <el-dialog
      v-model="strategyDialogVisible"
      @close="stopPolling"
      title="AI 市场分析报告"
      width="min(1120px, 94vw)"
      top="4vh"
      class="strategy-report-dialog"
      :close-on-click-modal="false"
    >
      <div class="strategy-report-toolbar">
        <span>品类：{{ selectedCategory }}</span>
        <div>
          <el-button :disabled="strategyLoading || !!strategyError" @click="downloadStrategyPdf">
            <el-icon><Download /></el-icon>下载 PDF
          </el-button>
          <el-button :disabled="strategyLoading || !!strategyError" @click="downloadStrategyWord">
            <el-icon><Document /></el-icon>下载 Word
          </el-button>
          <el-button type="primary" :disabled="strategyLoading || !!strategyError" @click="openAddStrategyDialog">
            <el-icon><FolderAdd /></el-icon>添加到其它页面
          </el-button>
        </div>
      </div>
      <div v-if="strategyLoading" class="report-progress" aria-live="polite">
        <el-alert type="info" :closable="false">
          <template #title><el-icon class="is-loading"><Refresh /></el-icon> 正在生成 AI 报告，可关闭窗口，稍后重新打开查看。</template>
        </el-alert>
        <h3>市场数据速览</h3>
        <p v-for="finding in analysis?.findings" :key="finding">{{ finding }}</p>
        <h3>建议测试价格带 · {{ analysis?.strategy?.recommendedPriceRange }}</h3>
        <p>{{ analysis?.strategy?.priceBasis }}</p>
        <p v-for="reason in analysis?.strategy?.opportunityReasons" :key="reason">{{ reason }}</p>
      </div>
      <el-result
        v-else-if="strategyError"
        icon="error"
        title="报告加载失败"
        :sub-title="strategyError"
      >
        <template #extra><el-button type="primary" @click="retryStrategyReport">重试</el-button></template>
      </el-result>
      <template v-else>
        <el-alert v-if="strategyReport?.fallback" type="warning" :closable="false">
          <template #title>模型暂未返回完整报告，以下为统计版。
            <el-button link type="primary" @click="retryStrategyReport">重新生成 AI 报告</el-button>
          </template>
        </el-alert>
        <article ref="strategyContentRef" class="strategy-markdown-body" v-html="renderedStrategy"></article>
      </template>
    </el-dialog>

    <el-dialog
      v-model="addStrategyDialogVisible"
      title="添加策略到其它页面"
      width="480px"
      append-to-body
    >
      <p class="add-strategy-description">选择需要引用这份市场策略的目标页面。</p>
      <el-radio-group v-model="targetPage" class="target-page-options">
        <el-radio v-for="page in targetPages" :key="page.name" :value="page.name">
          {{ page.label }}
        </el-radio>
      </el-radio-group>
      <template #footer>
        <el-button @click="addStrategyDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="attachingStrategy" @click="confirmAddStrategy">确认添加</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="negativeReviewsDialogVisible"
      title="所有差评"
      width="min(760px, 94vw)"
      append-to-body
    >
      <div class="negative-reviews-all">
        <div v-for="review in negativeReviewQuotes" :key="review.id" class="negative-review-item">
          <el-tag size="small" type="danger" effect="plain">{{ review.reason }}</el-tag>
          <span class="negative-review-text">{{ review.text }}</span>
        </div>
        <el-empty v-if="!negativeReviewQuotes.length" description="暂无差评" />
      </div>
    </el-dialog>

    <el-dialog
      v-model="productDialogVisible"
      title="商品详情"
      width="min(720px, 94vw)"
      append-to-body
      :close-on-click-modal="false"
    >
      <div v-if="productDetailLoading" class="detail-loading">
        <el-icon class="is-loading"><Refresh /></el-icon>正在加载商品详情...
      </div>
      <div v-else-if="productDetail" class="product-detail">
        <div class="product-detail-main">
          <div class="product-detail-image">
            <img v-if="productDetail.mainImage" :src="productDetail.mainImage" alt="商品主图" />
            <el-icon v-else><Monitor /></el-icon>
          </div>
          <div class="product-detail-summary">
            <h3>{{ productDetail.name }}</h3>
            <p v-if="productDetail.subTitle">{{ productDetail.subTitle }}</p>
            <dl>
              <div><dt>价格</dt><dd><strong>￥{{ productDetail.price }}</strong><span v-if="productDetail.priceDesc"> {{ productDetail.priceDesc }}</span></dd></div>
              <div><dt>付款人数</dt><dd>{{ productDetail.buyersRaw || productDetail.buyers }}</dd></div>
              <div><dt>店铺</dt><dd>{{ productDetail.shopName || '—' }}</dd></div>
              <div><dt>评价数</dt><dd>{{ productDetail.reviewCountFuzzy || productDetail.reviewTotal || 0 }}</dd></div>
              <div><dt>商品排名</dt><dd>{{ productDetail.rank || '—' }}</dd></div>
            </dl>
          </div>
        </div>
        <div class="product-detail-tags">
          <span v-for="tag in productDetail.tags" :key="tag">{{ tag }}</span>
        </div>
        <el-link v-if="productDetail.itemUrl" :href="productDetail.itemUrl" target="_blank" type="primary">
          查看商品原链接
        </el-link>
      </div>
    </el-dialog>

    <el-dialog
      v-model="reviewsDialogVisible"
      :title="productDetail ? `${productDetail.name} - 商品评价` : '商品评价'"
      width="min(820px, 94vw)"
      append-to-body
      :close-on-click-modal="false"
    >
      <div v-if="productDetailLoading" class="detail-loading">
        <el-icon class="is-loading"><Refresh /></el-icon>正在加载商品评价...
      </div>
      <div v-else class="product-reviews">
        <article v-for="review in productDetail?.reviews ?? []" :key="review.id" class="product-review-item">
          <header>
            <div>
              <strong>{{ review.user || '匿名用户' }}</strong>
              <span v-if="review.sku">{{ review.sku }}</span>
            </div>
            <time>{{ review.date || '—' }}</time>
          </header>
          <p>{{ review.content || '暂无评价内容' }}</p>
          <div v-if="review.photos?.length" class="review-photos">
            <img v-for="(photo, index) in review.photos" :key="`${review.id}-${index}`" :src="photo" :alt="`评价图片 ${index + 1}`" />
          </div>
          <div v-if="review.appendComment" class="append-comment">
            <strong>追评</strong>
            <span>{{ typeof review.appendComment === 'string' ? review.appendComment : review.appendComment.content }}</span>
          </div>
          <div v-if="review.sellerReply" class="seller-reply">
            <strong>商家回复：</strong>{{ review.sellerReply }}
          </div>
        </article>
        <el-empty v-if="!productDetail?.reviews?.length" description="暂无商品评价" />
      </div>
    </el-dialog>
  </section>
</template>

<style scoped src="./Market.css"></style>

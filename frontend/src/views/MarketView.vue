<script setup>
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
const axisMax = computed(() => {
  const peak = Math.max(0, ...(analysis.value?.priceRanges || []).map(row => row.value))
  return Math.min(100, Math.max(20, Math.ceil(peak / 20) * 20))
})
const ticks = computed(() => [4, 3, 2, 1, 0].map(i => axisMax.value * i / 4))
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
          <div class="bar-chart" :style="{ '--columns': analysis.priceRanges.length }">
            <div class="y-axis">
              <span v-for="tick in ticks" :key="tick">{{ tick }}%</span>
            </div>
            <div class="bar-plot">
              <div class="grid-lines"><i v-for="tick in 5" :key="tick"></i></div>
              <div class="bar-columns">
                <div v-for="item in analysis?.priceRanges ?? []" :key="item.label" class="bar-column">
                  <div class="bar-track" :style="{ '--bar-height': `${Math.min(100, item.value / axisMax * 100)}%` }">
                    <strong>{{ item.value }}%</strong>
                    <i></i>
                  </div>
                  <span>{{ item.label }}</span>
                </div>
              </div>
            </div>
          </div>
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

<style scoped>
.report-progress { padding: 16px; max-height: 60vh; overflow: auto; color: #456184; }
.report-progress h3 { color: #183c73; margin: 20px 0 10px; }
.report-progress p { margin: 6px 0; line-height: 1.7; font-weight: 500; }

.market-page {
  position: relative;
  max-width: 1720px;
  margin: 0 auto;
  color: var(--color-text);
  font-size: 16px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.page-heading {
  position: relative;
  display: flex;
  min-height: clamp(88px, 6.76vw, 120px);
  align-items: center;
  overflow: hidden;
  margin: -14px -22px 0;
  padding: 5px 22px;
  background: #e4efff url('../assets/market-header.png') center top / 100% 100% no-repeat;
}

.heading-copy {
  position: relative;
  z-index: 1;
}

.heading-copy h1 {
  margin: 0 0 3px;
  color: var(--color-title);
  font-size: 34px;
  font-weight: 700;
  line-height: 1.25;
  letter-spacing: 0.4px;
}

.heading-copy p {
  margin: 0;
  color: #5e6f8d;
  font-size: 16px;
  font-weight: 500;
  line-height: 1.6;
}

.source-row {
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  gap: 18px;
  margin-top: 2px;
}

.source-card,
.data-status,
.panel {
  border: 1px solid var(--color-border);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.88);
  box-shadow: 0 2px 8px rgba(42, 83, 143, 0.025);
}

.source-card {
  display: flex;
  min-width: 0;
  height: 70px;
  align-items: center;
  gap: 16px;
  padding: 9px 17px 9px 23px;
}

.source-card label {
  flex: 0 0 auto;
  font-size: 17px;
  font-weight: 600;
  white-space: nowrap;
}

.source-card label b {
  color: #ed6666;
}

.category-select {
  min-width: 90px;
  flex: 1;
}

.category-select :deep(.el-input__wrapper) {
  min-height: 44px;
  border-radius: 9px;
  background: #f8faff;
  box-shadow: 0 0 0 1px #e1e9f6 inset;
}

.fetch-button.el-button {
  height: 48px;
  flex: 0 0 auto;
  padding: 0 17px;
  border: 0;
  border-radius: 9px;
  background: linear-gradient(110deg, #2785f5, #1768e6);
  font-size: 16px;
  font-weight: 600;
  box-shadow: 0 4px 9px rgba(26, 105, 220, 0.16);
}

.fetch-button .el-icon {
  margin-right: 5px;
  font-size: 16px;
}

.data-status {
  display: flex;
  min-width: 0;
  height: 70px;
  align-items: center;
  justify-content: space-between;
  padding: 0 21px 0 25px;
}

.status-copy {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 11px;
  color: #364c71;
  white-space: nowrap;
}

.status-copy strong {
  color: #388665;
  font-size: 16px;
}

.status-divider {
  width: 1px;
  height: 15px;
  flex: 0 0 auto;
  background: #d8e0ee;
}

.status-icon {
  width: 19px;
  height: 19px;
  flex: 0 0 auto;
  color: #18a879;
  font-size: 19px;
}

.refresh-button {
  display: grid;
  width: 32px;
  height: 32px;
  flex: 0 0 auto;
  place-items: center;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: #2877dc;
  cursor: pointer;
}

.refresh-button:hover {
  background: #edf5ff;
}

.refresh-button:disabled {
  cursor: wait;
}

.refresh-button .el-icon {
  font-size: 20px;
}

.spinning {
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.result-tabs {
  display: flex;
  height: 50px;
  align-items: stretch;
  gap: 15px;
  padding-left: 2px;
}

.result-tabs button {
  position: relative;
  min-width: 105px;
  padding: 0 14px;
  border: 0;
  background: transparent;
  color: #20375e;
  cursor: pointer;
  font-size: 17px;
  font-weight: 600;
}

.result-tabs button.active {
  color: #1671df;
  font-size: 18px;
}

.result-tabs button.active::after {
  position: absolute;
  right: 8px;
  bottom: 0;
  left: 8px;
  height: 3px;
  border-radius: 4px;
  background: #2c8df5;
  content: "";
}

.overview-grid {
  display: grid;
  grid-template-columns: 1.2fr 0.96fr 1.2fr;
  gap: 12px;
}

.panel {
  min-width: 0;
}

.panel h2 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  color: var(--color-title);
  font-size: 18px;
  font-weight: 700;
  line-height: 1.4;
}

.heading-icon {
  width: 19px;
  height: 19px;
  flex: 0 0 auto;
  color: var(--color-primary);
  font-size: 18px;
}

.price-panel,
.buyer-panel,
.insight-panel {
  height: 210px;
  padding: 14px 17px 12px;
}

.bar-chart {
  display: flex;
  height: 147px;
  margin-top: 8px;
}

.y-axis {
  display: flex;
  width: 44px;
  flex: 0 0 auto;
  flex-direction: column;
  justify-content: space-between;
  padding: 12px 8px 13px 0;
  color: #4a5b7c;
  font-size: 14px;
  text-align: right;
}

.bar-plot {
  position: relative;
  min-width: 0;
  flex: 1;
  margin-top: 24px;
  border-bottom: 1px solid #d7e1f0;
}

.grid-lines {
  position: absolute;
  inset: 0 0 24px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.grid-lines i {
  display: block;
  height: 1px;
  background: #e5ebf5;
}

.bar-columns {
  position: absolute;
  inset: 0 5px 0;
  display: flex;
  align-items: stretch;
  justify-content: space-around;
  gap: 4px;
}

.bar-column {
  position: relative;
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
  align-items: center;
  justify-content: flex-end;
}

.bar-column strong {
  position: absolute;
  bottom: calc(var(--bar-height) + 4px);
  left: 50%;
  z-index: 1;
  transform: translateX(-50%);
  color: var(--color-primary);
  font-size: 14px;
  white-space: nowrap;
}

.bar-track {
  position: absolute;
  right: 15%;
  bottom: 24px;
  left: 15%;
  height: calc(100% - 24px);
  display: flex;
  align-items: flex-end;
}

.bar-track i {
  display: block;
  width: 100%;
  height: var(--bar-height);
  border-radius: 4px 4px 0 0;
  background: linear-gradient(180deg, #68aff7, #3685ed);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.35);
}

.bar-column > span {
  position: relative;
  z-index: 1;
  height: 22px;
  padding-top: 5px;
  color: #394b6c;
  font-size: 13px;
  white-space: nowrap;
}

.buyer-content {
  display: flex;
  height: 160px;
  align-items: center;
  justify-content: center;
  gap: clamp(10px, 1.4vw, 20px);
}

.buyer-donut {
  position: relative;
  display: grid;
  width: clamp(108px, 10vw, 132px);
  aspect-ratio: 1;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 50%;
  filter: drop-shadow(0 5px 8px rgba(49, 88, 145, 0.12));
  cursor: crosshair;
}

.buyer-donut::before {
  position: absolute;
  width: 70%;
  height: 70%;
  border: 1px solid #edf2f8;
  border-radius: 50%;
  background: #fff;
  content: "";
  pointer-events: none;
}

.buyer-donut-hole {
  position: relative;
  display: flex;
  max-width: 78%;
  flex-direction: column;
  align-items: center;
  gap: 3px;
}

.buyer-donut-hole span {
  color: #7889a2;
  font-size: 11px;
  white-space: nowrap;
}

.buyer-donut-hole strong {
  color: #233b65;
  font-size: clamp(14px, 1.3vw, 18px);
  font-weight: 700;
  line-height: 1.1;
}

.buyer-hover-tooltip {
  position: absolute;
  z-index: 2;
  display: flex;
  min-width: max-content;
  flex-direction: column;
  gap: 3px;
  padding: 7px 9px;
  transform: translate(9px, -50%);
  border: 1px solid #dce7f7;
  border-radius: 7px;
  background: #fff;
  box-shadow: 0 4px 12px rgba(35, 59, 101, 0.14);
  color: #526581;
  font-size: 11px;
  pointer-events: none;
}

.buyer-hover-tooltip strong {
  color: #2d4269;
  font-size: 12px;
}

.buyer-legend {
  display: flex;
  min-width: 0;
  max-height: 158px;
  flex-direction: column;
  justify-content: center;
  gap: 3px;
}

.buyer-legend-item {
  display: grid;
  min-width: 0;
  grid-template-columns: 8px minmax(0, 1fr) auto;
  align-items: center;
  gap: 6px;
  color: #526581;
  font-size: 12px;
  line-height: 1.45;
  white-space: nowrap;
}

.buyer-legend-item i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.buyer-legend-item strong {
  color: #2d4269;
  font-size: 12px;
  text-align: right;
}

.insight-panel {
  display: flex;
  align-items: stretch;
  gap: 8px;
  padding-right: 11px;
}

.insight-copy {
  min-width: 0;
  flex: 1;
}

.insight-copy ul {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin: 10px 0 0;
  padding: 0 0 0 17px;
  list-style: none;
}

.insight-copy li {
  position: relative;
  color: var(--color-text);
  font-size: 14px;
  line-height: 1.55;
}

.insight-copy li::before {
  position: absolute;
  top: 5px;
  left: -13px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #4c9af2;
  content: "";
}

.earbud-art {
  display: grid;
  width: 29%;
  aspect-ratio: 1;
  min-width: 105px;
  flex: 0 0 auto;
  overflow: hidden;
  place-items: center;
  border-radius: 10px;
  background: #b8d2fa;
}

.earbud-art img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.tag-panel {
  display: grid;
  min-height: 80px;
  grid-template-columns: 1.3fr 1px 0.85fr;
  align-items: start;
  gap: 17px;
  margin-top: 12px;
  padding: 9px 16px;
}

.tag-group {
  min-width: 0;
}

.tag-group h2 {
  min-height: 25px;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 6px;
}

.keyword-tag {
  display: inline-flex;
  min-height: 29px;
  align-items: center;
  justify-content: center;
  padding: 0 10px;
  border-radius: 8px;
  background: #edf4ff;
  color: #2670d3;
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
}

.keyword-tag small {
  margin-left: 4px;
  color: inherit;
  font-size: 12px;
}

.tag-divider {
  width: 1px;
  height: 100%;
  min-height: 50px;
  background: #e5ebf4;
}

.feedback-grid {
  display: grid;
  grid-template-columns: 0.95fr 1.75fr;
  gap: 12px;
  margin-top: 12px;
}

.word-panel,
.risk-panel {
  height: 160px;
  padding: 14px 17px;
}

.word-cloud {
  display: flex;
  height: 102px;
  flex-wrap: wrap;
  align-content: center;
  align-items: center;
  justify-content: space-evenly;
  column-gap: 14px;
  padding: 4px 8px 0;
}

.word-cloud span {
  display: inline-block;
  font-weight: 700;
  line-height: 1;
  white-space: nowrap;
}

.word-small { font-size: 14px; }
.word-medium { font-size: 18px; }
.word-large { font-size: 26px; }
.word-hero { font-size: 36px; }
.word-green { color: #328b66; }
.word-blue { color: #267ce8; }
.word-orange { color: #e79a56; }
.word-purple { color: #8395d1; }
.word-lavender { color: #b0a7e6; }

.risk-panel {
  display: flex;
  align-items: center;
  gap: 17px;
}

.risk-summary {
  display: grid;
  min-width: 0;
  height: 100%;
  flex: 1.18;
  grid-template-columns: 82px minmax(0, 1fr);
  align-items: center;
  gap: 8px 10px;
}

.risk-summary h2 {
  align-self: start;
  grid-column: 1 / -1;
}

.risk-ring {
  position: relative;
  display: grid;
  width: 80px;
  height: 80px;
  place-items: center;
  border-radius: 50%;
  background: conic-gradient(#f08a6e 0 30%, #f6bd8e 30% 78%, #f08a6e 78% 100%);
}

.risk-ring::before {
  position: absolute;
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: #fff;
  content: "";
}

.risk-ring span {
  position: relative;
  color: #c95830;
  font-size: 15px;
  font-weight: 700;
}

.risk-summary ul {
  display: flex;
  min-width: 0;
  flex-wrap: wrap;
  align-content: center;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.risk-summary li {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 5px 8px;
  border: 1px solid #f5e3e0;
  border-radius: 7px;
  background: #fff8f6;
  color: #3c4d70;
  font-size: 12px;
  white-space: nowrap;
}

.risk-summary li > .el-icon {
  flex: 0 0 auto;
  color: #e96868;
  font-size: 16px;
}

.risk-summary li strong {
  font-size: 14px;
  font-weight: 500;
}

.risk-reasons {
  display: flex;
  height: 100%;
  min-width: 225px;
  flex: 0.92;
  flex-direction: column;
  justify-content: center;
  padding: 0 12px 0 20px;
  border-left: 1px solid #edf0f6;
}

.risk-reasons-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 9px;
}

.risk-reasons-heading h3 {
  margin: 0;
  color: #20355d;
  font-size: 16px;
}

.risk-reasons-heading button {
  display: flex;
  flex: 0 0 auto;
  align-items: center;
  gap: 2px;
  padding: 0;
  border: 0;
  background: transparent;
  color: #4c83d5;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
}

.risk-reasons-heading button .el-icon {
  font-size: 14px;
}

.negative-review-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.negative-review {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 8px;
  color: #455875;
  font-size: 14px;
  line-height: 1.35;
}

.negative-review > .el-icon {
  flex: 0 0 auto;
  color: #a9c5ee;
  font-size: 17px;
}

.negative-review > span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.negative-reviews-all {
  display: flex;
  max-height: 60vh;
  flex-direction: column;
  gap: 12px;
  overflow-y: auto;
}

.negative-review-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding-bottom: 12px;
  border-bottom: 1px solid #eef1f6;
}

.negative-review-item:last-child {
  border-bottom: 0;
}

.negative-review-item .el-tag {
  flex: 0 0 auto;
  margin-top: 2px;
}

.negative-review-text {
  color: #455875;
  font-size: 14px;
  line-height: 1.6;
  word-break: break-all;
}

.detail-loading {
  display: flex;
  min-height: 180px;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #6680a6;
}

.product-detail-main {
  display: grid;
  grid-template-columns: 180px 1fr;
  gap: 20px;
}

.product-detail-image {
  display: grid;
  width: 180px;
  height: 180px;
  place-items: center;
  overflow: hidden;
  border-radius: 10px;
  background: #edf3fc;
  color: #7895bb;
}

.product-detail-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.product-detail-summary h3 {
  margin: 2px 0 8px;
  color: #233b67;
  font-size: 18px;
  line-height: 1.5;
}

.product-detail-summary p {
  margin: 0 0 10px;
  color: #6b7d99;
  font-size: 14px;
  line-height: 1.5;
}

.product-detail-summary dl {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 16px;
  margin: 0;
}

.product-detail-summary dl div {
  display: flex;
  gap: 8px;
  color: #61748f;
  font-size: 14px;
}

.product-detail-summary dt {
  flex: 0 0 auto;
  color: #8795aa;
}

.product-detail-summary dd {
  margin: 0;
}

.product-detail-summary dd strong {
  color: #ed6868;
  font-size: 17px;
}

.product-detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 16px 0 10px;
}

.product-detail-tags span {
  padding: 4px 9px;
  border-radius: 12px;
  background: #edf4ff;
  color: #3977c7;
  font-size: 13px;
}

.product-reviews {
  display: flex;
  max-height: 62vh;
  flex-direction: column;
  gap: 12px;
  overflow-y: auto;
}

.product-review-item {
  padding: 14px;
  border: 1px solid #edf0f5;
  border-radius: 10px;
  background: #fcfdff;
}

.product-review-item header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: #6f8099;
  font-size: 13px;
}

.product-review-item header div {
  display: flex;
  gap: 10px;
}

.product-review-item header strong {
  color: #354d73;
  font-size: 14px;
}

.product-review-item p {
  margin: 10px 0;
  color: #405474;
  font-size: 14px;
  line-height: 1.7;
  word-break: break-word;
}

.review-photos {
  display: flex;
  gap: 8px;
  margin: 8px 0;
}

.review-photos img {
  width: 72px;
  height: 72px;
  object-fit: cover;
  border-radius: 7px;
}

.append-comment,
.seller-reply {
  margin-top: 8px;
  padding: 9px 10px;
  border-radius: 7px;
  background: #fff7e8;
  color: #7a6642;
  font-size: 13px;
  line-height: 1.6;
}

.seller-reply {
  background: #eef5ff;
  color: #526d91;
}

.strategy-panel,
.products-panel {
  margin-top: 12px;
}

.strategy-panel {
  padding: 14px 16px 16px;
  border-color: #e1eaf8;
  background: linear-gradient(120deg, #fff 0%, #f6f9ff 100%);
}

.strategy-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 12px;
}

.strategy-heading h2 {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 0;
  color: #203b70;
  font-size: 20px;
  font-weight: 700;
}

.strategy-heading h2 > .el-icon {
  color: #e7a844;
  font-size: 24px;
}

.strategy-heading h2 > span {
  padding: 4px 10px;
  border-radius: 14px;
  background: #e8f0ff;
  color: #3977db;
  font-size: 13px;
  font-weight: 600;
}

.strategy-heading .el-button {
  height: 34px;
  padding: 0 16px;
  font-size: 14px;
  font-weight: 600;
}

.strategy-heading .el-button .el-icon {
  margin-left: 5px;
}

.strategy-content {
  display: grid;
  min-height: 150px;
  grid-template-columns: 1.55fr 0.82fr 1.15fr 1.12fr;
  align-items: stretch;
  gap: 12px;
  padding: 0 1px;
}

.opportunity-card {
  position: relative;
  display: flex;
  min-width: 0;
  align-items: center;
  overflow: hidden;
  padding: 15px 18px;
  border: 1px solid #e4edfc;
  border-radius: 11px;
  background:
    radial-gradient(circle at 85% 50%, rgba(153, 190, 245, 0.45), transparent 31%),
    linear-gradient(115deg, #e7f0ff, #f3f7ff);
}

.opportunity-art {
  position: absolute;
  right: 16px;
  bottom: 13px;
  color: rgba(65, 126, 210, 0.28);
  font-size: 76px;
  filter: drop-shadow(0 5px 8px rgba(65, 117, 188, 0.14));
}

.opportunity-copy {
  position: relative;
  z-index: 1;
  min-width: 0;
}

.opportunity-rank {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 9px;
  color: #365b96;
  font-size: 15px;
  font-weight: 700;
}

.opportunity-rank .el-icon {
  color: #ed8d50;
  font-size: 20px;
}

.opportunity-title {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 9px;
}

.opportunity-title h3 {
  margin: 0;
  color: #244b8c;
  font-size: 22px;
  font-weight: 700;
  line-height: 1.35;
}

.opportunity-title > span {
  padding: 4px 10px;
  border-radius: 14px;
  background: #fff0e4;
  color: #d78349;
  font-size: 13px;
  font-weight: 700;
  white-space: nowrap;
}

.opportunity-copy p {
  max-width: calc(100% - 54px);
  margin: 11px 0 0;
  color: #52698d;
  font-size: 14px;
  line-height: 1.5;
}

.strategy-price,
.strategy-reasons,
.strategy-product {
  min-width: 0;
  padding: 8px 12px;
}

.strategy-price,
.strategy-reasons {
  border-right: 1px solid #dbe5f4;
}

.strategy-price h3,
.strategy-reasons h3,
.strategy-product h3 {
  margin: 0 0 12px;
  color: #2a4778;
  font-size: 16px;
  font-weight: 700;
}

.strategy-price h3 {
  display: flex;
  align-items: center;
  gap: 7px;
}

.strategy-price h3 .el-icon {
  color: #4888e7;
}

.strategy-price > strong {
  display: block;
  color: #2f66bd;
  font-size: 27px;
  font-weight: 700;
  line-height: 1.2;
  white-space: nowrap;
}

.strategy-price p {
  margin: 9px 0 0;
  color: #687d9c;
  font-size: 13px;
  line-height: 1.5;
}

.strategy-reasons ul {
  display: flex;
  flex-direction: column;
  gap: 9px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.strategy-reasons li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  color: #415676;
  font-size: 13px;
  line-height: 1.5;
}

.strategy-reasons li .el-icon {
  flex: 0 0 auto;
  margin-top: 2px;
  color: #62ad9c;
  font-size: 16px;
}

.strategy-product dl {
  display: flex;
  flex-direction: column;
  gap: 9px;
  margin: 0;
}

.strategy-product dl > div {
  display: flex;
  align-items: flex-start;
  color: #415676;
  font-size: 13px;
  line-height: 1.5;
}

.strategy-product dt {
  flex: 0 0 auto;
  color: #526a91;
  font-weight: 700;
}

.strategy-product dd {
  min-width: 0;
  margin: 0;
}

.strategy-report-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin: -6px 0 14px;
  padding-bottom: 12px;
  border-bottom: 1px solid #e8edf5;
}

.strategy-report-toolbar > span {
  color: #667995;
  font-size: 14px;
}

.strategy-report-toolbar > div {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.strategy-report-state {
  display: flex;
  min-height: 260px;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: #627795;
}

.strategy-markdown-body {
  max-height: 68vh;
  overflow: auto;
  padding: 4px 12px 18px;
  color: #344563;
  font-size: 15px;
  line-height: 1.8;
}

.strategy-markdown-body :deep(h1),
.strategy-markdown-body :deep(h2),
.strategy-markdown-body :deep(h3),
.strategy-markdown-body :deep(h4) {
  margin: 1.25em 0 0.6em;
  color: #213e70;
  font-weight: 700;
  line-height: 1.4;
  break-after: avoid;
}

.strategy-markdown-body :deep(h1) {
  margin-top: 0;
  font-size: 27px;
}

.strategy-markdown-body :deep(h2) {
  padding-bottom: 7px;
  border-bottom: 1px solid #e3eaf5;
  font-size: 21px;
}

.strategy-markdown-body :deep(h3) {
  font-size: 17px;
}

.strategy-markdown-body :deep(p),
.strategy-markdown-body :deep(li) {
  color: #465a78;
}

.strategy-markdown-body :deep(blockquote) {
  margin: 12px 0;
  padding: 8px 14px;
  border-left: 4px solid #71a6ef;
  background: #f3f7fd;
  color: #637793;
}

.strategy-markdown-body :deep(table) {
  width: 100%;
  margin: 14px 0;
  border-collapse: collapse;
}

.strategy-markdown-body :deep(th),
.strategy-markdown-body :deep(td) {
  padding: 8px 10px;
  border: 1px solid #dce5f2;
  text-align: left;
}

.strategy-markdown-body :deep(th) {
  background: #f1f5fc;
  color: #294876;
}

.strategy-markdown-body :deep(pre) {
  overflow-x: auto;
  padding: 12px;
  border-radius: 8px;
  background: #f2f5fa;
}

.add-strategy-description {
  margin: 0 0 14px;
  color: #687b96;
}

.target-page-options {
  display: flex;
  align-items: flex-start;
  flex-direction: column;
  gap: 12px;
}

@media (max-width: 600px) {
  .strategy-report-toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .strategy-report-toolbar > div {
    justify-content: flex-start;
  }

  .strategy-markdown-body {
    padding-right: 2px;
    padding-left: 2px;
    font-size: 14px;
  }
}

.products-panel {
  padding: 13px 16px 9px;
}

.products-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 0 1px 10px;
}

.products-heading h2 {
  font-size: 18px;
}

.product-count {
  margin-left: -4px;
  color: #34476a;
  font-size: 15px;
  font-weight: 500;
}

.raw-hint {
  color: #8090aa;
  font-size: 14px;
}

.table-scroll {
  overflow-x: auto;
}

.product-table {
  width: 100%;
  border-collapse: collapse;
  color: #253858;
  font-size: 15px;
  text-align: center;
  white-space: nowrap;
}

.product-table thead {
  height: 38px;
  background: #eef3fc;
  color: #405578;
}

.product-table th {
  font-weight: 700;
}

.sortable-buyer-header button {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 4px;
  border: 0;
  background: transparent;
  color: inherit;
  cursor: pointer;
  font: inherit;
}

.sortable-buyer-header button:hover {
  color: #2678dc;
}

.sort-indicator {
  display: inline-flex;
  flex-direction: column;
  gap: 0;
  line-height: 7px;
  color: #9eacc0;
  font-size: 8px;
}

.sort-indicator i {
  font-style: normal;
  opacity: 0.45;
}

.sort-indicator i.active {
  color: #2678dc;
  opacity: 1;
}

.product-table th:first-child {
  border-radius: 7px 0 0 7px;
}

.product-table th:last-child {
  border-radius: 0 7px 7px 0;
}

.product-table td {
  height: 48px;
  border-bottom: 1px solid #eef1f6;
}

.product-table tbody tr:last-child td {
  border-bottom: 0;
}

.serial-col { width: 6%; }
.name-col { width: 37%; }
.highlights-col { width: 22%; }

.product-name {
  display: table-cell;
  text-align: left;
}

.product-thumb {
  display: inline-grid;
  width: 30px;
  height: 30px;
  margin: 0 10px 0 5px;
  place-items: center;
  vertical-align: middle;
  border-radius: 5px;
  background: #eef4ff;
  color: #5d8dcc;
}

.product-thumb .el-icon {
  font-size: 18px;
}

.product-thumb img {
  display: block;
  width: 30px;
  height: 30px;
  object-fit: cover;
  border-radius: 5px;
}

.category-pill {
  padding: 4px 9px;
  border-radius: 5px;
  background: #edf5ff;
  color: #2578df;
  font-size: 14px;
  font-weight: 600;
}

.product-highlights {
  text-align: left;
}

.actions {
  color: #2678dc;
}

.actions button {
  padding: 0;
  border: 0;
  background: transparent;
  color: inherit;
  cursor: pointer;
  font: inherit;
}

.actions button:hover {
  color: #105bb8;
}

.actions i {
  display: inline-block;
  width: 1px;
  height: 13px;
  margin: 0 8px;
  vertical-align: middle;
  background: #d8e1ef;
}

@media (max-width: 1250px) {
  .source-row {
    grid-template-columns: 1.08fr 1fr;
    gap: 10px;
  }

  .source-card {
    gap: 10px;
    padding-right: 10px;
    padding-left: 14px;
  }

  .status-copy {
    gap: 7px;
    font-size: 14px;
  }

  .status-copy strong {
    font-size: 14px;
  }

  .overview-grid {
    grid-template-columns: 1.05fr 0.95fr;
  }

  .insight-panel {
    grid-column: 1 / -1;
    height: 160px;
  }

  .earbud-art {
    width: 150px;
  }

  .strategy-content {
    grid-template-columns: 1fr 1fr;
  }

  .opportunity-card {
    min-height: 150px;
  }

  .opportunity-art {
    font-size: 66px;
  }

  .strategy-reasons {
    border-right: 0;
  }

  .risk-summary {
    grid-template-columns: 72px minmax(0, 1fr);
  }
}

@media (max-width: 900px) {
  .source-row {
    grid-template-columns: 1fr;
  }

  .overview-grid {
    grid-template-columns: 1fr 1fr;
  }

  .price-panel,
  .buyer-panel {
    height: 210px;
  }

  .tag-panel {
    grid-template-columns: 1fr;
    gap: 12px;
  }

  .tag-divider {
    width: 100%;
    height: 1px;
  }

  .feedback-grid {
    grid-template-columns: 1fr;
  }

  .word-panel {
    height: 150px;
  }

  .risk-panel {
    min-height: 160px;
  }

  .strategy-content {
    grid-template-columns: 1fr;
    gap: 8px;
  }

  .opportunity-art {
    right: 11px;
    bottom: 8px;
    font-size: 58px;
  }

  .strategy-heading {
    align-items: flex-start;
  }

  .strategy-heading h2 {
    flex-wrap: wrap;
    font-size: 17px;
  }

  .strategy-heading .el-button {
    flex: 0 0 auto;
    padding: 0 10px;
    font-size: 12px;
  }

  .strategy-price,
  .strategy-reasons,
  .strategy-product {
    padding: 10px 5px;
    border-right: 0;
    border-bottom: 1px solid #e5ebf4;
  }

  .strategy-product {
    border-bottom: 0;
  }

  .strategy-price > strong {
    font-size: 24px;
  }
}

@media (max-width: 600px) {
  .page-heading {
    min-height: 0;
    margin-right: -12px;
    margin-left: -12px;
    padding-right: 12px;
    padding-left: 14px;
  }

  .heading-copy h1 {
    font-size: 27px;
  }

  .heading-copy p {
    max-width: 260px;
    font-size: 13px;
  }

  .source-card {
    flex-wrap: wrap;
    height: auto;
    min-height: 62px;
    gap: 8px;
    padding: 10px;
  }

  .source-card label {
    font-size: 15px;
  }

  .category-select {
    min-width: 120px;
  }

  .fetch-button.el-button {
    width: 100%;
  }

  .data-status {
    height: auto;
    min-height: 68px;
    gap: 6px;
    padding: 8px 10px;
  }

  .status-copy {
    flex-wrap: wrap;
    gap: 5px 7px;
    font-size: 14px;
    white-space: normal;
  }

  .status-divider {
    display: none;
  }

  .overview-grid {
    grid-template-columns: 1fr;
  }

  .price-panel,
  .buyer-panel {
    height: 205px;
  }

  .insight-panel {
    grid-column: auto;
    height: 175px;
  }

  .tag-list {
    gap: 6px;
  }

  .keyword-tag {
    min-height: 32px;
    padding: 0 9px;
    font-size: 14px;
  }

  .risk-panel {
    align-items: stretch;
    flex-direction: column;
    gap: 8px;
    padding: 11px 13px;
  }

  .risk-summary {
    flex: auto;
    grid-template-columns: 72px minmax(0, 1fr);
    gap: 6px 8px;
  }

  .risk-ring {
    width: 68px;
    height: 68px;
  }

  .risk-ring::before {
    width: 56px;
    height: 56px;
  }

  .risk-summary li {
    gap: 4px;
    padding: 4px 6px;
    font-size: 12px;
  }

  .risk-summary li > .el-icon {
    font-size: 14px;
  }

  .risk-reasons {
    min-width: 0;
    flex: auto;
    padding: 8px 0 0;
    border-top: 1px solid #edf0f6;
    border-left: 0;
  }

  .risk-reasons-heading {
    margin-bottom: 7px;
  }

  .product-table {
    min-width: 850px;
  }
}
@media (max-width: 700px) {
  .products-heading, .products-heading h2 { flex-wrap: wrap; height: auto; }
  .products-panel, .source-card, .data-status { min-width: 0; }
}
.status-copy.muted :is(strong,.status-icon) { color: #627692; }
.status-copy.failed :is(strong,.status-icon) { color: #b53838; }
.bar-chart { overflow-x: auto; overflow-y: hidden; }
.bar-plot { min-width: calc(var(--columns) * 64px); }
</style>

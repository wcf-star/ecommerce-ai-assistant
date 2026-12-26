<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ChatDotRound,
  CircleCheckFilled,
  DataAnalysis,
  Headset,
  Histogram,
  List,
  MagicStick,
  Monitor,
  Opportunity,
  PieChart,
  PriceTag,
  Refresh,
  StarFilled,
  WarningFilled,
} from '@element-plus/icons-vue'
import { fetchMarketAnalysis } from '../api/market'

const categories = ['无线蓝牙耳机', '智能手表', '机械键盘', '电竞显示器']
const selectedCategory = ref(categories[0])
const activeTab = ref('analysis')
const analysis = ref(null)
const loading = ref(false)
const refreshedAt = ref('')

const tableRows = computed(() => analysis.value?.products ?? [])

async function loadAnalysis(isRefresh = false) {
  loading.value = true
  try {
    analysis.value = await fetchMarketAnalysis(selectedCategory.value)
    if (isRefresh) {
      refreshedAt.value = new Date().toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
      })
      ElMessage.success('市场数据已刷新')
    }
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '市场数据获取失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

onMounted(() => loadAnalysis())
</script>

<template>
  <section class="market-page">
    <header class="page-heading">
      <div class="heading-copy">
        <h1>市场分析</h1>
        <p>导入竞品数据，分析市场趋势、价格分布与用户关注点</p>
      </div>
      <el-icon class="heading-visual" aria-hidden="true"><DataAnalysis /></el-icon>
    </header>

    <div class="source-row">
      <section class="source-card">
        <label for="category-select">商品品类 <b>*</b></label>
        <el-select id="category-select" v-model="selectedCategory" class="category-select">
          <el-option v-for="category in categories" :key="category" :label="category" :value="category" />
        </el-select>
        <el-button class="fetch-button" type="primary" :loading="loading" @click="loadAnalysis()">
          <el-icon v-if="!loading"><MagicStick /></el-icon>
          获取竞品数据
        </el-button>
      </section>
      <section class="data-status">
        <div class="status-copy">
          <el-icon class="status-icon"><CircleCheckFilled /></el-icon>
          <strong>数据获取成功</strong>
          <span class="status-divider"></span>
          <span>共 {{ analysis?.total ?? 0 }} 条商品</span>
          <span class="status-divider"></span>
          <span>更新于 {{ analysis?.updatedAt ?? '--' }}<template v-if="refreshedAt"> · {{ refreshedAt }}</template></span>
        </div>
        <button class="refresh-button" type="button" aria-label="刷新数据" :disabled="loading" @click="loadAnalysis(true)">
          <el-icon :class="{ spinning: loading }"><Refresh /></el-icon>
        </button>
      </section>
    </div>

    <nav class="result-tabs" aria-label="分析数据类型">
      <button :class="{ active: activeTab === 'analysis' }" @click="activeTab = 'analysis'">分析结果</button>
      <button :class="{ active: activeTab === 'raw' }" @click="activeTab = 'raw'">原始数据</button>
    </nav>

    <template v-if="activeTab === 'analysis'">
      <div class="overview-grid">
        <section class="panel price-panel">
          <h2><el-icon class="heading-icon"><Histogram /></el-icon>价格区间分布</h2>
          <div class="bar-chart">
            <div class="y-axis">
              <span v-for="tick in [40, 30, 20, 10, 0]" :key="tick">{{ tick }}%</span>
            </div>
            <div class="bar-plot">
              <div class="grid-lines"><i v-for="tick in 5" :key="tick"></i></div>
              <div class="bar-columns">
                <div v-for="item in analysis?.priceRanges ?? []" :key="item.label" class="bar-column">
                  <strong>{{ item.value }}%</strong>
                  <div class="bar-track"><i :style="{ height: `${item.value * 2.5}%` }"></i></div>
                  <span>{{ item.label }}</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section class="panel buyer-panel">
          <h2><el-icon class="heading-icon"><PieChart /></el-icon>付款人数分布</h2>
          <div class="buyer-content">
            <div class="donut" aria-label="付款人数分布图">
              <div class="donut-hole">
                <strong>{{ analysis?.total ?? 0 }}</strong>
                <span>件商品</span>
              </div>
            </div>
            <div class="buyer-legend">
              <div v-for="segment in analysis?.buyerSegments ?? []" :key="segment.label">
                <i :style="{ backgroundColor: segment.color }"></i>
                <span>{{ segment.label }}</span>
                <strong>{{ segment.value }}%</strong>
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
          <div class="earbud-art" role="img" aria-label="商品示意图">
            <el-icon><Headset /></el-icon>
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
            <h3>典型差评原因</h3>
            <div>
              <span v-for="reason in analysis?.riskReasons ?? []" :key="reason">{{ reason }}</span>
            </div>
          </div>
        </section>
      </div>
    </template>

    <section class="panel products-panel">
      <div class="products-heading">
        <h2>
          <el-icon class="heading-icon"><List /></el-icon>
          {{ activeTab === 'analysis' ? '竞品商品列表' : '原始竞品数据' }}
          <span class="product-count">（共 {{ analysis?.total ?? 0 }} 条）</span>
        </h2>
        <span v-if="activeTab === 'raw'" class="raw-hint">当前展示部分竞品数据</span>
      </div>
      <div class="table-scroll">
        <table class="product-table">
          <thead>
            <tr>
              <th class="serial-col">序号</th>
              <th class="name-col">商品标题</th>
              <th>价格（元）</th>
              <th>付款人数</th>
              <th>商品分类</th>
              <th class="highlights-col">核心卖点</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="product in tableRows" :key="product.id">
              <td>{{ product.id }}</td>
              <td class="product-name">
                <span class="product-thumb" aria-hidden="true"><el-icon><Monitor /></el-icon></span>
                <span>{{ product.name }}</span>
              </td>
              <td>{{ product.price }}</td>
              <td>{{ product.buyers }}</td>
              <td><span class="category-pill">{{ product.category }}</span></td>
              <td class="product-highlights">{{ product.highlights }}</td>
              <td class="actions">
                <button @click="ElMessage.info(`查看商品：${product.name}`)">查看</button>
                <i></i>
                <button @click="ElMessage.info('评价详情将在接入后端接口后开放')">查看评价</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </section>
</template>

<style scoped>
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
  min-height: 82px;
  align-items: center;
  overflow: hidden;
  margin: -14px -22px 0;
  padding: 11px 22px;
  background:
    linear-gradient(90deg, rgba(241, 246, 255, 0.98) 0%, rgba(241, 246, 255, 0.86) 43%, rgba(213, 231, 255, 0.44) 100%),
    linear-gradient(120deg, #eff5ff, #d9eaff);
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

.heading-visual {
  position: absolute;
  top: 50%;
  right: 9%;
  width: 84px;
  height: 84px;
  transform: translateY(-50%);
  color: rgba(39, 125, 231, 0.56);
  font-size: 76px;
  filter: drop-shadow(0 5px 10px rgba(64, 133, 222, 0.18));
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
  height: 160px;
  margin-top: 8px;
}

.y-axis {
  display: flex;
  width: 44px;
  flex: 0 0 auto;
  flex-direction: column;
  justify-content: space-between;
  padding: 5px 8px 25px 0;
  color: #4a5b7c;
  font-size: 14px;
  text-align: right;
}

.bar-plot {
  position: relative;
  min-width: 0;
  flex: 1;
  margin-top: 3px;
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
  z-index: 1;
  margin-bottom: 3px;
  color: var(--color-primary);
  font-size: 14px;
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
  min-height: 5px;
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
  justify-content: space-around;
  gap: 10px;
  padding: 1px 2px 0 8px;
}

.donut {
  display: grid;
  width: 132px;
  height: 132px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 50%;
  background: conic-gradient(#2879ed 0 52%, #70b6ee 52% 90%, #c9b7ef 90% 100%);
  transform: rotate(-1deg);
}

.donut-hole {
  display: flex;
  width: 94px;
  height: 94px;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: #fff;
  transform: rotate(1deg);
}

.donut-hole strong {
  color: #17366c;
  font-size: 26px;
  line-height: 1.1;
}

.donut-hole span {
  margin-top: 3px;
  color: #364c72;
  font-size: 14px;
}

.buyer-legend {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
  gap: 15px;
}

.buyer-legend > div {
  display: grid;
  grid-template-columns: 11px minmax(0, 1fr) auto;
  align-items: center;
  gap: 7px;
  color: #3f5275;
  font-size: 13px;
  white-space: nowrap;
}

.buyer-legend i {
  width: 11px;
  height: 11px;
  border-radius: 50%;
}

.buyer-legend strong {
  color: #2d4269;
  font-size: 14px;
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
  min-width: 105px;
  flex: 0 0 auto;
  overflow: hidden;
  place-items: center;
  border-radius: 10px;
  background: linear-gradient(145deg, #c7e0ff, #9ec8fa);
}

.earbud-art .el-icon {
  color: rgba(255, 255, 255, 0.94);
  font-size: 76px;
  filter: drop-shadow(0 8px 8px rgba(69, 117, 180, 0.24));
}

.tag-panel {
  display: grid;
  min-height: 94px;
  grid-template-columns: 1fr 1px 1.08fr;
  align-items: center;
  gap: 23px;
  margin-top: 12px;
  padding: 12px 16px;
}

.tag-group {
  min-width: 0;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 11px;
}

.keyword-tag {
  display: inline-flex;
  min-height: 35px;
  align-items: center;
  justify-content: center;
  padding: 0 13px;
  border-radius: 8px;
  background: #edf4ff;
  color: #2670d3;
  font-size: 15px;
  font-weight: 600;
  white-space: nowrap;
}

.keyword-tag small {
  margin-left: 4px;
  color: inherit;
  font-size: 14px;
}

.tag-divider {
  width: 1px;
  height: 60px;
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
  grid-template-columns: 120px 112px minmax(132px, 1fr);
  align-items: center;
  gap: 11px;
}

.risk-summary h2 {
  align-self: start;
  grid-column: 1 / -1;
}

.risk-ring {
  position: relative;
  display: grid;
  width: 94px;
  height: 94px;
  place-items: center;
  border-radius: 50%;
  background: conic-gradient(#f08a6e 0 30%, #f6bd8e 30% 78%, #f08a6e 78% 100%);
}

.risk-ring::before {
  position: absolute;
  width: 76px;
  height: 76px;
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
  flex-direction: column;
  gap: 8px;
  margin: 0;
  padding: 0 0 0 13px;
  border-left: 1px solid #e5ebf4;
  list-style: none;
}

.risk-summary li {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #3c4d70;
  font-size: 14px;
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

.risk-reasons h3 {
  margin: 0 0 11px;
  color: #20355d;
  font-size: 16px;
}

.risk-reasons > div {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.risk-reasons span {
  padding: 7px 10px;
  border-radius: 8px;
  background: #f0f4fb;
  color: #34517d;
  font-size: 14px;
  white-space: nowrap;
}

.products-panel {
  margin-top: 12px;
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

  .risk-summary {
    grid-template-columns: 100px 100px minmax(125px, 1fr);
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
}

@media (max-width: 600px) {
  .page-heading {
    min-height: 66px;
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

  .heading-visual {
    right: -18px;
    opacity: 0.5;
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
    grid-template-columns: 82px 88px minmax(120px, 1fr);
    gap: 6px;
  }

  .risk-ring {
    width: 76px;
    height: 76px;
  }

  .risk-ring::before {
    width: 62px;
    height: 62px;
  }

  .risk-summary ul {
    padding-left: 8px;
  }

  .risk-summary li {
    gap: 4px;
    font-size: 13px;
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

  .risk-reasons h3 {
    margin-bottom: 7px;
  }

  .product-table {
    min-width: 850px;
  }
}
</style>

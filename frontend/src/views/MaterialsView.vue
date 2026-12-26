<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Aim,
  ArrowDown,
  ArrowRight,
  Check,
  CircleCheckFilled,
  Clock,
  CopyDocument,
  Document,
  MagicStick,
  Position,
  UploadFilled,
} from '@element-plus/icons-vue'
import {
  fetchGeneratedMaterials,
  fetchPositioningHistory,
  generateProductMaterials,
} from '../api/positioning'

const productParameters = ref('无线蓝牙耳机，支持降噪，续航 30 小时，Type-C 充电')
const targetMarket = ref('国内市场')
const targetAudience = ref('18-35 岁 年轻用户')
const selectedFiles = ref([])
const history = ref([])
const generated = ref(null)
const activeTab = ref('title')
const expanded = ref(false)
const loading = ref(false)
const previewText = computed(() => {
  if (!generated.value) return ''
  if (activeTab.value === 'title') return generated.value.title
  if (activeTab.value === 'sellingPoints') return generated.value.sellingPoints.join('\n')
  if (activeTab.value === 'detail') return generated.value.detail
  if (activeTab.value === 'parameters') {
    return generated.value.parameters.map((item) => `${item.label}：${item.value}`).join('\n')
  }
  return generated.value.faq.map((item) => `Q：${item.question}\nA：${item.answer}`).join('\n\n')
})
const previewTabs = [
  { id: 'title', label: '商品标题' },
  { id: 'sellingPoints', label: '卖点文案' },
  { id: 'detail', label: '详情页提纲' },
  { id: 'parameters', label: '参数表' },
  { id: 'faq', label: 'FAQ' },
]

async function loadHistory() {
  try {
    history.value = await fetchPositioningHistory()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '历史记录加载失败')
  }
}

function onFileChange(_file, fileList) {
  selectedFiles.value = fileList.map(({ name, size }) => ({ name, size }))
}

function onFileRemove(_file, fileList) {
  selectedFiles.value = fileList.map(({ name, size }) => ({ name, size }))
}

async function generate() {
  if (!productParameters.value.trim()) {
    ElMessage.warning('请先填写产品参数')
    return
  }
  loading.value = true
  try {
    generated.value = await generateProductMaterials({
      product: productParameters.value.trim(),
      market: targetMarket.value,
      audience: targetAudience.value,
      attachments: selectedFiles.value.map((file) => file.name),
    })
    activeTab.value = 'title'
    expanded.value = false
    history.value.unshift({
      id: Date.now(),
      createdAt: new Date().toLocaleString('zh-CN', { hour12: false }).replaceAll('/', '-'),
      product: productParameters.value.split(/[，,。；;]/)[0].slice(0, 20),
      position: generated.value.position,
    })
    ElMessage.success('商品定位与上架资料已生成')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '生成失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function viewHistory(item) {
  loading.value = true
  try {
    generated.value = await fetchGeneratedMaterials()
    generated.value.product = item.product
    activeTab.value = 'title'
    expanded.value = false
    ElMessage.success(`已载入「${item.product}」的生成结果`)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '历史资料加载失败')
  } finally {
    loading.value = false
  }
}

async function regenerate(item) {
  productParameters.value = item.product
  await generate()
}

async function copyPreview() {
  try {
    await navigator.clipboard.writeText(previewText.value)
    ElMessage.success('已复制到剪贴板')
  } catch (error) {
    ElMessage.error(error instanceof Error ? `复制失败：${error.message}` : '复制失败，请检查浏览器剪贴板权限')
  }
}

onMounted(loadHistory)
</script>

<template>
  <section class="materials-page">
    <header class="materials-heading">
      <el-icon class="materials-heading-icon"><Aim /></el-icon>
      <div>
        <h1>商品定位与上架资料生成</h1>
        <p>基于竞品分析和产品特点，生成精准的商品定位与完整上架资料</p>
      </div>
      <el-icon class="materials-heading-art"><Position /></el-icon>
    </header>

    <div class="materials-grid">
      <section class="materials-card product-form-card">
        <h2><el-icon><Document /></el-icon>商品信息</h2>
        <el-form label-position="top" @submit.prevent="generate">
          <el-form-item required label="产品参数">
            <el-input
              v-model="productParameters"
              type="textarea"
              maxlength="500"
              show-word-limit
              :autosize="{ minRows: 4, maxRows: 6 }"
              placeholder="填写产品名称、功能、材质、规格等关键信息"
            />
          </el-form-item>

          <el-form-item label="竞品分析结果（可选）">
            <el-upload
              class="competitor-upload"
              drag
              multiple
              :auto-upload="false"
              :show-file-list="false"
              accept=".xlsx,.xls,.csv,.pdf,.png,.jpg,.jpeg,.webp"
              :on-change="onFileChange"
              :on-remove="onFileRemove"
            >
              <div class="upload-prompt">
                <el-icon><UploadFilled /></el-icon>
                <strong>点击上传文件 或 拖拽文件到此处</strong>
                <span>支持 Excel、PDF、图片格式</span>
              </div>
            </el-upload>
            <div v-if="selectedFiles.length" class="selected-files">
              <el-tag v-for="file in selectedFiles" :key="file.name" closable @close="selectedFiles = selectedFiles.filter((item) => item.name !== file.name)">
                {{ file.name }}
              </el-tag>
            </div>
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

          <el-button class="generate-button" type="primary" :loading="loading" @click="generate">
            <el-icon v-if="!loading"><MagicStick /></el-icon>
            {{ loading ? '正在生成...' : '开始生成' }}
            <el-icon v-if="!loading"><ArrowRight /></el-icon>
          </el-button>
        </el-form>
      </section>

      <div class="materials-right">
        <section class="materials-card result-card">
          <div class="card-title-row">
            <h2>
              <el-icon><MagicStick /></el-icon>
              {{ generated ? '定位建议' : '生成结果' }}
            </h2>
            <span v-if="generated" class="generated-label">基于市场数据与产品特征生成</span>
          </div>

          <template v-if="generated">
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
                <li><el-icon><CircleCheckFilled /></el-icon><span>核心卖点：{{ generated.highlights.join('、') }}</span></li>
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
                  @click="activeTab = tab.id"
                >
                  {{ tab.label }}
                </button>
              </div>
              <div class="preview-content">
                <div class="preview-copy-row">
                  <div class="preview-copy-text" :class="{ 'preview-copy-text--multiline': activeTab !== 'title' }">
                    {{ expanded ? previewText : previewText.slice(0, activeTab === 'title' ? 100 : 190) }}
                    <span v-if="!expanded && previewText.length > (activeTab === 'title' ? 100 : 190)">...</span>
                  </div>
                  <el-button class="copy-button" plain @click="copyPreview">
                    <el-icon><CopyDocument /></el-icon>复制
                  </el-button>
                </div>
                <div v-if="activeTab === 'sellingPoints'" class="selling-points">
                  <p v-for="point in generated.sellingPoints" :key="point">
                    <el-icon><CircleCheckFilled /></el-icon>{{ point }}
                  </p>
                </div>
                <button
                  v-if="previewText.length > (activeTab === 'title' ? 100 : 190)"
                  class="expand-button"
                  @click="expanded = !expanded"
                >
                  {{ expanded ? '收起内容' : '查看更多内容' }}
                  <el-icon><ArrowDown :class="{ 'rotate-up': expanded }" /></el-icon>
                </button>
              </div>
            </section>
          </template>

          <div v-else class="empty-result">
            <el-icon><Document /></el-icon>
            <strong>等待生成商品定位建议</strong>
            <p>请先完善左侧商品信息，点击开始生成，AI 将为你分析并生成定位建议。</p>
          </div>
        </section>

        <section class="materials-card history-card">
          <div class="card-title-row history-title-row">
            <h2><el-icon><Clock /></el-icon>历史记录</h2>
            <button class="view-all-button" @click="ElMessage.info('已显示最近生成记录')">
              查看全部 <el-icon><ArrowRight /></el-icon>
            </button>
          </div>
          <div class="history-table-scroll">
            <table class="materials-table history-table">
              <thead>
                <tr><th>生成时间</th><th>产品参数</th><th>定位建议</th><th>操作</th></tr>
              </thead>
              <tbody>
                <tr v-for="item in history" :key="item.id">
                  <td>{{ item.createdAt }}</td>
                  <td>{{ item.product }}</td>
                  <td>{{ item.position }}</td>
                  <td class="history-actions">
                    <button @click="viewHistory(item)">查看</button>
                    <button @click="regenerate(item)">重新生成</button>
                  </td>
                </tr>
                <tr v-if="!history.length"><td colspan="4" class="empty-table">暂无历史记录</td></tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  </section>
</template>

<style scoped>
.materials-page {
  max-width: 1720px;
  margin: 0 auto;
  color: var(--color-text);
  font-size: 15px;
  font-weight: 500;
}

.materials-heading {
  position: relative;
  display: flex;
  min-height: 108px;
  align-items: center;
  gap: 20px;
  overflow: hidden;
  margin: -14px -22px 14px;
  padding: 18px 26px;
  background:
    linear-gradient(90deg, rgba(240, 246, 255, 0.97) 0%, rgba(234, 243, 255, 0.87) 55%, rgba(211, 231, 255, 0.72) 100%),
    #e7f1ff;
}

.materials-heading-icon {
  z-index: 1;
  color: #3282e8;
  font-size: 48px;
}

.materials-heading h1 {
  margin: 0 0 5px;
  color: var(--color-title);
  font-size: 30px;
  font-weight: 700;
  line-height: 1.3;
}

.materials-heading p {
  margin: 0;
  color: var(--color-text);
  font-size: 16px;
  line-height: 1.5;
}

.materials-heading-art {
  position: absolute;
  top: 50%;
  right: 12%;
  transform: translateY(-50%);
  color: rgba(57, 134, 231, 0.22);
  font-size: 112px;
}

.materials-grid {
  display: grid;
  grid-template-columns: minmax(390px, 0.82fr) minmax(0, 1.18fr);
  align-items: start;
  gap: 14px;
}

.materials-right {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 14px;
}

.materials-card {
  min-width: 0;
  border: 1px solid var(--color-border);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.94);
  box-shadow: 0 3px 12px rgba(37, 76, 133, 0.04);
}

.product-form-card {
  padding: 17px 19px 18px;
}

.materials-card h2 {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 0;
  color: var(--color-title);
  font-size: 19px;
  font-weight: 700;
  line-height: 1.4;
}

.materials-card h2 > .el-icon {
  color: var(--color-primary);
  font-size: 21px;
}

.product-form-card > h2 {
  margin-bottom: 15px;
}

.product-form-card :deep(.el-form-item) {
  margin-bottom: 15px;
}

.product-form-card :deep(.el-form-item__label) {
  height: auto;
  padding-bottom: 6px;
  color: #243b63;
  font-size: 16px;
  font-weight: 700;
  line-height: 1.4;
}

.product-form-card :deep(.el-form-item.is-required:not(.is-no-asterisk) > .el-form-item__label::before) {
  color: #df6e82;
}

.product-form-card :deep(.el-textarea__inner) {
  min-height: 112px !important;
  padding: 12px 14px 28px;
  border-radius: 9px;
  color: #263d66;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.65;
  box-shadow: 0 0 0 1px var(--color-border) inset;
}

.product-form-card :deep(.el-input__count) {
  right: 12px;
  bottom: 4px;
  background: transparent;
  color: var(--color-muted);
  font-size: 13px;
}

.full-width {
  width: 100%;
}

.full-width :deep(.el-input__wrapper) {
  min-height: 42px;
  border-radius: 8px;
}

.competitor-upload,
.competitor-upload :deep(.el-upload),
.competitor-upload :deep(.el-upload-dragger) {
  width: 100%;
}

.competitor-upload :deep(.el-upload-dragger) {
  display: grid;
  min-height: 112px;
  place-items: center;
  padding: 13px;
  border: 1px dashed #b9cde8;
  border-radius: 9px;
  background: #f0f6ff;
}

.competitor-upload :deep(.el-upload-dragger:hover) {
  border-color: #4a91ec;
}

.upload-prompt {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
}

.upload-prompt > .el-icon {
  color: #3788e7;
  font-size: 30px;
}

.upload-prompt strong {
  color: #263d66;
  font-size: 15px;
  font-weight: 600;
}

.upload-prompt span {
  color: var(--color-muted);
  font-size: 13px;
}

.selected-files {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.market-radio-group {
  display: flex;
  width: 100%;
  justify-content: space-between;
}

.market-radio-group :deep(.el-radio) {
  margin-right: 0;
}

.market-radio-group :deep(.el-radio__label) {
  color: #405578;
  font-size: 15px;
}

.generate-button.el-button {
  width: 100%;
  height: 50px;
  gap: 8px;
  margin-top: 1px;
  border: 0;
  border-radius: 9px;
  background: linear-gradient(105deg, #287cf0, #1264e5);
  font-size: 17px;
  font-weight: 700;
  box-shadow: 0 5px 12px rgba(35, 108, 224, 0.16);
}

.generate-button .el-icon {
  font-size: 19px;
}

.result-card {
  min-height: 446px;
  padding: 17px 18px 15px;
}

.card-title-row {
  display: flex;
  min-height: 28px;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 11px;
}

.generated-label {
  padding: 5px 10px;
  border-radius: 15px;
  background: #eef5ff;
  color: #3976c8;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
}

.position-summary {
  overflow: hidden;
  border: 1px solid #d6e2f1;
  border-radius: 11px;
  background: #fbfdff;
}

.position-core {
  display: flex;
  align-items: center;
  gap: 17px;
  padding: 15px 20px;
  background: linear-gradient(100deg, #eaf3ff, #dceaff);
}

.position-core > .el-icon {
  flex: 0 0 auto;
  color: #3787eb;
  font-size: 38px;
}

.position-core strong {
  color: #1d3768;
  font-size: 16px;
  font-weight: 700;
}

.position-core p {
  margin: 5px 0 0;
  color: #344563;
  font-size: 14px;
  line-height: 1.6;
}

.position-summary ul {
  display: grid;
  gap: 7px;
  margin: 0;
  padding: 12px 20px 14px;
  list-style: none;
}

.position-summary li {
  display: flex;
  align-items: center;
  gap: 9px;
  color: #344563;
  font-size: 15px;
  line-height: 1.5;
}

.position-summary li .el-icon {
  color: #24b487;
  font-size: 18px;
}

.preview-section {
  margin-top: 12px;
  overflow: hidden;
  border: 1px solid #e3eaf5;
  border-radius: 10px;
}

.preview-section h3 {
  margin: 0;
  padding: 9px 13px;
  background: #f3f7fd;
  color: #243b63;
  font-size: 16px;
  font-weight: 700;
}

.preview-tabs {
  display: flex;
  overflow-x: auto;
  border-bottom: 1px solid #e3eaf5;
  background: #f7f9fd;
}

.preview-tabs button {
  position: relative;
  min-width: 84px;
  flex: 1 0 auto;
  padding: 9px 8px;
  border: 0;
  background: transparent;
  color: #405578;
  cursor: pointer;
  font: inherit;
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
}

.preview-tabs button.active {
  color: #1769d2;
}

.preview-tabs button.active::after {
  position: absolute;
  right: 9px;
  bottom: 0;
  left: 9px;
  height: 3px;
  border-radius: 3px;
  background: #287cf0;
  content: "";
}

.preview-content {
  padding: 12px;
}

.preview-copy-row {
  display: flex;
  align-items: flex-start;
  gap: 9px;
}

.preview-copy-text {
  min-height: 38px;
  flex: 1;
  padding: 8px 11px;
  border: 1px solid #e2e8f1;
  border-radius: 7px;
  background: #fff;
  color: #263d66;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.65;
  white-space: pre-wrap;
}

.preview-copy-text--multiline {
  max-height: 116px;
  overflow: auto;
  font-weight: 500;
}

.copy-button.el-button {
  height: 38px;
  color: #2872cf;
  font-size: 14px;
  font-weight: 600;
}

.copy-button .el-icon {
  margin-right: 4px;
}

.selling-points {
  display: grid;
  gap: 6px;
  margin: 10px 0 0 6px;
}

.selling-points p {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  color: #344563;
  font-size: 14px;
}

.selling-points .el-icon {
  color: #448be8;
  font-size: 17px;
}

.expand-button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  width: 100%;
  margin-top: 8px;
  border: 0;
  background: transparent;
  color: #2672ce;
  cursor: pointer;
  font: inherit;
  font-size: 14px;
  font-weight: 600;
}

.rotate-up {
  transform: rotate(180deg);
}

.empty-result {
  display: flex;
  min-height: 360px;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 28px;
  border-radius: 12px;
  background: #f0f6ff;
  text-align: center;
}

.empty-result > .el-icon {
  margin-bottom: 14px;
  color: #6ea4e9;
  font-size: 72px;
  filter: drop-shadow(0 8px 12px rgba(61, 118, 190, 0.14));
}

.empty-result strong {
  color: #203a6a;
  font-size: 21px;
  font-weight: 700;
}

.empty-result p {
  max-width: 480px;
  margin: 10px 0 0;
  color: var(--color-muted);
  font-size: 15px;
  line-height: 1.7;
}

.history-card {
  padding: 14px 17px 10px;
}

.history-title-row {
  margin-bottom: 8px;
}

.history-title-row h2 {
  font-size: 18px;
}

.view-all-button,
.history-actions button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0;
  border: 0;
  background: transparent;
  color: #2872ce;
  cursor: pointer;
  font: inherit;
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
}

.history-table-scroll {
  overflow-x: auto;
}

.materials-table {
  width: 100%;
  border-collapse: collapse;
  color: #344563;
  font-size: 14px;
  text-align: left;
  white-space: nowrap;
}

.materials-table th {
  height: 34px;
  padding: 0 9px;
  background: #f0f4fc;
  color: #405578;
  font-weight: 700;
}

.materials-table th:first-child {
  border-radius: 6px 0 0 6px;
}

.materials-table th:last-child {
  border-radius: 0 6px 6px 0;
}

.materials-table td {
  max-width: 220px;
  height: 34px;
  overflow: hidden;
  padding: 0 9px;
  border-bottom: 1px solid #edf1f7;
  text-overflow: ellipsis;
}

.materials-table tbody tr:last-child td {
  border-bottom: 0;
}

.history-actions {
  display: flex;
  align-items: center;
  gap: 11px;
  height: 34px;
}

.empty-table {
  height: 60px !important;
  color: var(--color-muted);
  text-align: center;
}

@media (max-width: 1150px) {
  .materials-grid {
    grid-template-columns: minmax(330px, 0.9fr) minmax(0, 1.1fr);
    gap: 10px;
  }

  .materials-card h2 {
    font-size: 17px;
  }

  .position-core {
    padding: 12px;
  }

  .position-summary ul {
    padding: 10px 12px;
  }
}

@media (max-width: 800px) {
  .materials-grid {
    grid-template-columns: 1fr;
  }

  .result-card {
    min-height: 0;
  }
}

@media (max-width: 600px) {
  .materials-heading {
    min-height: 96px;
    margin-right: -12px;
    margin-left: -12px;
    padding: 12px 15px;
    gap: 12px;
  }

  .materials-heading-icon {
    font-size: 36px;
  }

  .materials-heading h1 {
    font-size: 23px;
  }

  .materials-heading p {
    max-width: 300px;
    font-size: 13px;
  }

  .materials-heading-art {
    right: -15px;
    font-size: 78px;
  }

  .product-form-card,
  .result-card,
  .history-card {
    padding-right: 12px;
    padding-left: 12px;
  }

  .market-radio-group :deep(.el-radio__label) {
    padding-left: 5px;
    font-size: 13px;
  }

  .generated-label {
    max-width: 48%;
    overflow: hidden;
    text-overflow: ellipsis;
    font-size: 11px;
  }

  .position-core {
    align-items: flex-start;
    gap: 9px;
    padding: 11px;
  }

  .position-core > .el-icon {
    font-size: 28px;
  }

  .position-core strong {
    font-size: 14px;
  }

  .position-core p {
    font-size: 13px;
  }

  .position-summary li {
    align-items: flex-start;
    font-size: 13px;
  }

  .preview-tabs button {
    min-width: 75px;
    padding-right: 6px;
    padding-left: 6px;
    font-size: 13px;
  }

  .preview-copy-row {
    flex-direction: column;
  }

  .preview-copy-text,
  .copy-button.el-button {
    width: 100%;
  }

  .history-table {
    min-width: 640px;
  }
}
</style>

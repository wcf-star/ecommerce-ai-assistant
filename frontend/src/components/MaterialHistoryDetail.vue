<script setup>
import { computed } from 'vue'
import { renderStrategyMarkdown } from '../utils/marketStrategy'

const props = defineProps({
  material: { type: Object, required: true },
})

const basis = computed(() => props.material.basis || {})
const original = computed(() => basis.value.originalParams || props.material)
const analysis = computed(() => basis.value.competitorAnalysis)
const report = computed(() => basis.value.marketStrategy
  ? renderStrategyMarkdown(basis.value.marketStrategy)
  : '')
</script>

<template>
  <article class="material-detail">
    <h3>{{ material.title || '此记录未保存商品标题' }}</h3>
    <p class="subtitle">{{ material.createdAt }} · {{ material.market }} · {{ material.audience }}</p>

    <section class="position">
      <strong>{{ material.position || '未记录核心定位' }}</strong>
      <p>{{ material.concept }}</p>
      <p>建议价格区间：{{ material.priceRange || '未记录' }}</p>
      <div class="highlights">
        <span v-for="(point, i) in material.highlights" :key="i">{{ point }}</span>
      </div>
    </section>

    <h4>卖点文案</h4>
    <ol v-if="material.sellingPoints?.length">
      <li v-for="(point, i) in material.sellingPoints" :key="i">{{ point }}</li>
    </ol>
    <p v-else>未记录</p>
    <h4>详情页提纲</h4>
    <p>{{ material.detail || '未记录' }}</p>
    <h4>参数表</h4>
    <table v-if="material.parameters?.length">
      <tbody>
        <tr v-for="(param, i) in material.parameters" :key="i">
          <th scope="row">{{ param.label }}</th>
          <td>{{ param.value }}</td>
        </tr>
      </tbody>
    </table>
    <p v-else>未记录</p>
    <h4>使用说明</h4>
    <p>{{ material.instructions || '此记录未提供使用说明' }}</p>
    <h4>常见问题（FAQ）</h4>
    <div v-for="(entry, i) in material.faq" :key="i" class="question">
      <strong>{{ entry.question }}</strong>
      <p>{{ entry.answer }}</p>
    </div>
    <p v-if="!material.faq?.length">未记录</p>

    <h4>生成依据</h4>
    <p>原始参数：{{ original.product || material.product }}</p>
    <p>品类：{{ original.category || '未记录' }} · 市场：{{ original.market }} · 人群：{{ original.audience }}</p>
    <p v-if="original.attachments?.length">竞品资料：{{ original.attachments.join('、') }}</p>
    <details v-for="(file, i) in basis.files" :key="i">
      <summary>{{ file.name }}</summary>
      <p>{{ file.text }}</p>
    </details>
    <details v-if="analysis">
      <summary>竞品分析摘要</summary>
      <p>样本量：{{ analysis['样本量'] ?? '—' }} · 价格中位数：{{ analysis['价格中位数'] ?? '—' }}</p>
      <p>高频卖点：{{ analysis['高频卖点']?.join('、') || '未记录' }}</p>
      <p v-if="basis.analysisReport?.findings?.length">{{ basis.analysisReport.findings.join('\n') }}</p>
    </details>
    <details v-if="report">
      <summary>市场策略报告</summary>
      <div class="strategy" v-html="report"></div>
    </details>
  </article>
</template>

<style scoped>
.material-detail {
  color: #354765;
  font-size: 14px;
  line-height: 1.7;
  overflow-wrap: anywhere;
}
h3, h4 { margin: 0; color: #1e365d; }
h3 { font-size: 19px; line-height: 1.45; }
h4 { margin: 20px 0 6px; font-size: 16px; }
p { margin: 4px 0; white-space: pre-wrap; }
.subtitle { color: #637591; font-size: 13px; }
.position { margin-top: 14px; padding: 14px; border-radius: 10px; background: #f0f6ff; }
.position strong { color: #1e467d; font-size: 15px; }
.highlights { display: flex; flex-wrap: wrap; gap: 6px; }
.highlights span { background: white; color: #225ba5; border-radius: 6px; padding: 2px 8px; }
ol { padding-left: 1.5em; margin: 0; }
li + li, .question + .question { margin-top: 8px; }
table { width: 100%; border-collapse: collapse; table-layout: fixed; }
th, td, .strategy :deep(td), .strategy :deep(th) {
  padding: 7px 10px;
  border: 1px solid #dce5f3;
  text-align: left;
  white-space: pre-wrap;
}
th { width: 30%; background: #f7f9fd; }
details { margin-top: 10px; padding: 8px 12px; background: #f7f9fd; border-radius: 6px; }
summary { cursor: pointer; font-weight: 600; color: #225ba5; }
.strategy { overflow-x: auto; }
.strategy :deep(table) { border-collapse: collapse; }
</style>

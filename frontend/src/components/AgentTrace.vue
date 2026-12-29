<script setup>
import { computed } from 'vue'
const props = defineProps({ message: Object, active: String })
const steps = computed(() => props.message?.trace || [])
const calls = computed(() => steps.value.filter(s => s.tool))
const labels = { plan: '选择工具', skills: '选择技能', tools: '调用工具', write: '准备回答', check: '校验', human: '人工介入', end: '完成' }
</script>

<template>
  <div class="agent-detail">
    <p v-if="!message">发送问题后可查看节点状态和工具结果。</p>
    <template v-else>
      <div class="metrics">
        <span>执行状态<b>{{ active ? '运行中' : message.paused ? '待人工' : '已完成' }}</b></span>
        <span>总耗时<b>{{ message.ms == null ? '—' : message.ms + ' ms' }}</b></span>
        <span>工具调用<b>{{ calls.length }} 次</b></span>
        <span>召回记录<b>{{ message.sources?.length || 0 }} 条</b></span>
        <span v-if="message.tokens">Token 消耗<b>{{ message.tokens }}</b></span>
      </div>
      <h4>执行流程</h4>
      <div v-for="(step,i) in steps" :key="i" class="step" :class="{ failed: step.failed }">
        <strong>{{ step.name }}</strong><small>{{ step.ms }} ms</small>
        <div>{{ labels[step.summary] || step.summary }}</div>
        <details v-if="step.tool">
          <summary>调用详情</summary>
          <div>输入 · {{ step.query }}</div>
          <div v-for="title in step.titles" :key="title">{{ title }}</div>
        </details>
      </div>
      <div v-if="active" class="step">{{ active }}…</div>
    </template>
  </div>
</template>

<style scoped>
.agent-detail { font-size:13px; overflow-wrap:anywhere; color:#576984; }
.metrics { display:grid; grid-template-columns:1fr 1fr; gap:10px; padding:12px; background:#f3f7ff; border-radius:8px; }
b,strong,h4 { color:#17345e; }
b { display:block; font-size:15px; }
h4 { margin:16px 0 9px; font-size:15px; }
.step { padding:0 0 15px 15px; position:relative; border-left:1px solid #cdddf6; margin-left:6px; }
.step::before { content:''; position:absolute; width:9px; height:9px; border-radius:50%; background:#286bed; left:-5px; top:6px; }
.failed::before { background:#e46842; }
small { float:right; }
summary { cursor:pointer; color:#1769d2; }
</style>

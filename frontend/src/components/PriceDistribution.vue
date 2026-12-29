<script setup>
import { computed } from 'vue'
const props = defineProps({ ranges: { type: Array, required: true } })
const axisMax = computed(() => {
  const peak = Math.max(0, ...(props.ranges || []).map(row => row.value))
  return Math.min(100, Math.max(20, Math.ceil(peak / 20) * 20))
})
const ticks = computed(() => [4, 3, 2, 1, 0].map(i => axisMax.value * i / 4))
</script>

<template>
<div class="bar-chart" :style="{ '--columns': ranges.length }">
    <div class="y-axis">
      <span v-for="tick in ticks" :key="tick">{{ tick }}%</span>
    </div>
    <div class="bar-plot">
      <div class="grid-lines"><i v-for="tick in 5" :key="tick"></i></div>
      <div class="bar-columns">
        <div v-for="item in ranges" :key="item.label" class="bar-column">
          <div class="bar-track" :style="{ '--bar-height': `${Math.min(100, item.value / axisMax * 100)}%` }">
            <strong>{{ item.value }}%</strong>
            <i></i>
          </div>
          <span>{{ item.label }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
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

.bar-chart { overflow-x: auto; overflow-y: hidden; }
.bar-plot { min-width: calc(var(--columns) * 64px); }
</style>

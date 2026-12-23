<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()
const menu = [
  { index: '/market', label: '市场分析' },
  { index: '/materials', label: '上架资料包' },
  { index: '/review', label: '人工审核' },
  { index: '/knowledge', label: '知识库' },
  { index: '/chat', label: '智能客服' },
  { index: '/dashboard', label: '效果看板' },
]
</script>

<template>
  <el-container class="layout">
    <el-aside width="220px">
      <div class="brand">运营客服助手</div>
      <el-menu :default-active="route.path" router>
        <el-menu-item v-for="item in menu" :key="item.index" :index="item.index">
          {{ item.label }}
        </el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header height="56px">
        <span>产品工作台</span>
      </el-header>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style>
html, body, #app { height: 100%; margin: 0; }
.layout { height: 100%; }
.el-aside { border-right: 1px solid #ebeef5; background: #fff; }
.el-header { display: flex; align-items: center; border-bottom: 1px solid #ebeef5; font-weight: 600; }
.brand { height: 56px; display: flex; align-items: center; padding: 0 20px; font-size: 16px; font-weight: 700; }
.el-main { background: #f5f7fa; }
</style>

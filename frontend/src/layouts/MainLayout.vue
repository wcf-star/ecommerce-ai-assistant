<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import NotificationCenter from '../components/NotificationCenter.vue'
import StrategyAttachmentNotice from '../components/StrategyAttachmentNotice.vue'
import {
  ArrowDown,
  Box,
  ChatDotRound,
  CircleCheckFilled,
  DataAnalysis,
  Fold,
  Notebook,
  ShoppingCart,
  UserFilled,
} from '@element-plus/icons-vue'

const route = useRoute()
const main = ref(null)
const positions = new Map()
watch(() => route.name, (_, previous) => {
  const el = main.value.$el
  positions.set(previous, [el.scrollLeft, el.scrollTop])
}, { flush: 'pre' })
watch(() => route.name, name => {
  main.value.$el.scrollTo(...(positions.get(name) || [0, 0]))
}, { flush: 'post' })
const collapsed = ref(false)
const menu = [
  { index: '/market', label: '市场分析', icon: DataAnalysis },
  { index: '/materials', label: '商品定位', icon: Box },
  { index: '/review', label: '审核中心', icon: CircleCheckFilled },
  { index: '/knowledge', label: '知识库', icon: Notebook },
  { index: '/chat', label: '智能问答', icon: ChatDotRound },
]
const activeMenu = computed(() => route.path)
</script>

<template>
  <el-container class="layout">
    <el-aside :width="collapsed ? '76px' : '208px'" class="sidebar">
      <div class="brand" :class="{ 'brand--collapsed': collapsed }">
        <el-icon class="brand-cart"><ShoppingCart /></el-icon>
        <div v-if="!collapsed" class="brand-copy">
          <strong>电商 AI 智能</strong>
          <span>运营与问答助手</span>
        </div>
      </div>

      <el-menu
        class="side-menu"
        :default-active="activeMenu"
        :collapse="collapsed"
        :collapse-transition="false"
        router
      >
        <el-menu-item v-for="item in menu" :key="item.index" :index="item.index">
          <el-icon class="menu-icon"><component :is="item.icon" /></el-icon>
          <template #title>{{ item.label }}</template>
        </el-menu-item>
      </el-menu>

      <div v-if="!collapsed" class="sidebar-art">
        <img src="../assets/ai-sidebar.png" alt="" />
      </div>
    </el-aside>

    <el-container class="workspace">
      <el-header class="topbar" height="54px">
        <button class="collapse-button" type="button" aria-label="折叠导航" @click="collapsed = !collapsed">
          <el-icon><Fold /></el-icon>
        </button>
        <div class="topbar-spacer"></div>
        <NotificationCenter />
        <el-dropdown trigger="click">
          <button class="user-button" type="button">
            <span class="user-avatar"><el-icon><UserFilled /></el-icon></span>
            <span>吴晨飞</span>
            <el-icon><ArrowDown /></el-icon>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item>个人资料</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </el-header>

      <el-main ref="main" class="main-content">
        <StrategyAttachmentNotice />
        <router-view v-slot="{ Component }">
          <KeepAlive>
            <component :is="Component" />
          </KeepAlive>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<style>
.layout {
  width: 100%;
  height: 100%;
  min-height: 600px;
}

.sidebar {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #151b39;
  transition: width 0.2s ease;
}

.brand {
  display: flex;
  height: 80px;
  flex: 0 0 80px;
  align-items: center;
  gap: 10px;
  padding: 0 17px;
  color: #f4f8ff;
}

.brand--collapsed {
  justify-content: center;
  padding: 0;
}

.brand-cart {
  width: 40px;
  height: 40px;
  flex: 0 0 auto;
  color: #3e9aff;
  font-size: 34px;
}

.brand-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
  white-space: nowrap;
  letter-spacing: 0.3px;
}

.brand-copy strong {
  font-size: 16px;
  font-weight: 700;
}

.brand-copy span {
  font-size: 15px;
  font-weight: 500;
}

.side-menu.el-menu {
  position: relative;
  z-index: 1;
  flex: 0 0 auto;
  border-right: 0;
  background: transparent;
}

.side-menu .el-menu-item {
  height: 48px;
  margin: 4px 8px;
  padding: 0 14px !important;
  border-radius: 11px;
  color: #e5edfb;
  font-size: 16px;
  font-weight: 600;
}

.side-menu .el-menu-item:hover {
  background: rgba(61, 130, 232, 0.24);
  color: #fff;
}

.side-menu .el-menu-item.is-active {
  background: #1767df;
  color: #fff;
  font-weight: 600;
}

.menu-icon {
  width: 20px !important;
  height: 20px !important;
  margin-right: 12px;
  flex: 0 0 auto;
  font-size: 18px;
}

.sidebar-art {
  position: absolute;
  right: 8px;
  bottom: 0;
  left: 8px;
  height: 230px;
  overflow: hidden;
}

.sidebar-art img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center;
}

.workspace {
  min-width: 0;
  background: #f2f6ff;
}

.topbar.el-header {
  display: flex;
  align-items: center;
  padding: 0 24px;
  border-bottom: 1px solid #e9eff9;
  background: #fff;
}

.collapse-button,
.notification-button,
.user-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  border: 0;
  background: transparent;
  color: #173765;
  cursor: pointer;
}

.collapse-button .el-icon {
  font-size: 22px;
}

.topbar-spacer {
  flex: 1;
}

.notification-button {
  position: relative;
  width: 36px;
  height: 36px;
  margin-right: 22px;
}

.notification-button .el-icon {
  font-size: 22px;
}

.notification-button span {
  position: absolute;
  top: 0;
  right: 0;
  display: grid;
  width: 17px;
  height: 17px;
  place-items: center;
  border-radius: 50%;
  background: #f25555;
  color: white;
  font-size: 10px;
}

.user-button {
  gap: 10px;
  color: #1b2f53;
  font-size: 17px;
  font-weight: 600;
}

.user-avatar {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  border: 2px solid #e4eaf5;
  border-radius: 50%;
  background: #edf2fb;
  color: #55739f;
  font-size: 19px;
}

.user-button .el-icon {
  font-size: 12px;
}

.main-content.el-main {
  min-width: 0;
  padding: 14px 22px 20px;
  overflow: auto;
  background:
    radial-gradient(ellipse at 70% 0%, rgba(209, 228, 255, 0.56), transparent 40%),
    #f2f6ff;
}

@media (max-width: 700px) {
  .sidebar {
    width: 76px !important;
  }

  .brand {
    justify-content: center;
    padding: 0;
  }

  .brand-copy,
  .sidebar-art,
  .side-menu .el-menu-item .el-menu-tooltip__trigger span {
    display: none;
  }

  .side-menu .el-menu-item {
    justify-content: center;
    padding: 0 !important;
  }

  .menu-icon {
    margin: 0;
  }

  .main-content.el-main {
    padding: 12px;
  }

  .topbar.el-header {
    padding: 0 14px;
  }
}
</style>

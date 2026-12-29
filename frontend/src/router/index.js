import { createRouter, createWebHistory } from 'vue-router'
import MainLayout from '../layouts/MainLayout.vue'

const routes = [
  { path: '/login', redirect: '/market' },
  {
    path: '/',
    component: MainLayout,
    redirect: '/market',
    children: [
      { path: 'market', name: 'market', component: () => import('../views/MarketView.vue') },
      { path: 'materials', name: 'materials', component: () => import('../views/MaterialsView.vue') },
      { path: 'review', name: 'review', component: () => import('../views/ReviewView.vue') },
      { path: 'knowledge', name: 'knowledge', component: () => import('../views/KnowledgeView.vue') },
      { path: 'chat', name: 'chat', component: () => import('../views/ChatView.vue') },
      { path: 'dashboard', name: 'dashboard', component: () => import('../views/DashboardView.vue') },
    ],
  },
]

export default createRouter({ history: createWebHistory(), routes })

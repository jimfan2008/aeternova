import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/startup'
  },
  {
    path: '/startup',
    name: 'ProgenitorStartup',
    component: () => import('@/pages/ProgenitorStartup.vue'),
    meta: {
      title: '始祖数字员工 - 系统冷启动',
      requiresAuth: false
    }
  },
  {
    path: '/dialog',
    name: 'Dialog',
    component: () => import('@/views/DialogView.vue'),
    meta: {
      title: 'Aeternova 对话框',
      requiresAuth: true
    }
  },
  {
    path: '/dialog/:sessionId',
    name: 'DialogSession',
    component: () => import('@/views/DialogView.vue'),
    meta: {
      title: '对话会话',
      requiresAuth: true
    }
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/pages/Dashboard.vue'),
    meta: {
      title: 'Aeternova 仪表板',
      requiresAuth: true
    }
  },
  {
    path: '/agents',
    name: 'Agents',
    component: () => import('@/pages/Agents.vue'),
    meta: {
      title: 'AI 数字员工管理',
      requiresAuth: true
    }
  },
  {
    path: '/workflows',
    name: 'Workflows',
    component: () => import('@/pages/Workflows.vue'),
    meta: {
      title: '流程管理',
      requiresAuth: true
    }
  },
  {
    path: '/knowledge',
    name: 'Knowledge',
    component: () => import('@/pages/Knowledge.vue'),
    meta: {
      title: '知识库',
      requiresAuth: true
    }
  },
  {
    path: '/tickets',
    name: 'Tickets',
    component: () => import('@/pages/Tickets.vue'),
    meta: {
      title: '工单管理',
      requiresAuth: true
    }
  },
  {
    path: '/monitoring',
    name: 'Monitoring',
    component: () => import('@/pages/Monitoring.vue'),
    meta: {
      title: '系统监控',
      requiresAuth: true
    }
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/pages/NotFound.vue'),
    meta: {
      title: '页面未找到'
    }
  }
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const isAuthenticated = !!localStorage.getItem('auth_token')

  // 检查认证
  if (to.meta.requiresAuth && !isAuthenticated) {
    next('/startup')
    return
  }

  // 更新页面标题
  document.title = (to.meta.title as string) || 'Aeternova'

  next()
})

export default router

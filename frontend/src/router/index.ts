import { createRouter, createWebHistory } from 'vue-router'

import { tokenStorage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { public: true },
    },
    {
      path: '/',
      component: () => import('@/layouts/AdminLayout.vue'),
      meta: { requiresAuth: true, staffOnly: true },
      children: [
        {
          path: '',
          name: 'dashboard',
          component: () => import('@/views/DashboardView.vue'),
        },
        {
          path: 'reception',
          name: 'reception',
          component: () => import('@/views/ReceptionView.vue'),
        },
        {
          path: 'workshop',
          name: 'workshop',
          component: () => import('@/views/WorkshopView.vue'),
        },
        {
          path: 'jobs',
          name: 'jobs',
          component: () => import('@/views/JobsView.vue'),
        },
        {
          path: 'jobs/:id',
          name: 'job-detail',
          component: () => import('@/views/JobDetailView.vue'),
        },
        {
          path: 'customers',
          name: 'customers',
          component: () => import('@/views/CustomersView.vue'),
        },
        {
          path: 'customers/:id',
          name: 'customer-detail',
          component: () => import('@/views/CustomerDetailView.vue'),
        },
        {
          path: 'vehicles',
          name: 'vehicles',
          component: () => import('@/views/VehiclesView.vue'),
        },
      ],
    },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  const hasToken = Boolean(tokenStorage.getAccess())

  if (to.meta.public) {
    if (hasToken) {
      if (!auth.user) {
        try {
          await auth.fetchMe()
        } catch {
          await auth.logout()
          return true
        }
      }
      if (auth.isStaff) return { name: 'dashboard' }
    }
    return true
  }

  if (!hasToken) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  if (!auth.user) {
    try {
      await auth.fetchMe()
    } catch {
      await auth.logout()
      return { name: 'login' }
    }
  }

  if (to.meta.staffOnly && !auth.isStaff) {
    return { name: 'login' }
  }

  return true
})

export default router

import { createRouter, createWebHistory } from 'vue-router'

import { tokenStorage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'landing',
      component: () => import('@/views/LandingView.vue'),
      meta: { public: true },
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { public: true },
    },
    {
      path: '/book',
      name: 'book',
      component: () => import('@/views/BookAppointmentView.vue'),
      meta: { public: true },
    },
    {
      path: '/forgot-password',
      name: 'forgot-password',
      component: () => import('@/views/ForgotPasswordView.vue'),
      meta: { public: true },
    },
    {
      path: '/reset-password',
      name: 'reset-password',
      component: () => import('@/views/ResetPasswordView.vue'),
      meta: { public: true },
    },
    {
      path: '/app',
      component: () => import('@/layouts/AdminLayout.vue'),
      meta: { requiresAuth: true, staffOnly: true },
      children: [
        {
          path: '',
          name: 'dashboard',
          component: () => import('@/views/DashboardView.vue'),
        },
        {
          path: 'profile',
          name: 'staff-profile',
          component: () => import('@/views/StaffProfileView.vue'),
        },
        {
          path: 'reception',
          name: 'reception',
          component: () => import('@/views/ReceptionView.vue'),
          meta: { anyOf: ['work_orders.create'] },
        },
        {
          path: 'queues',
          name: 'queues',
          component: () => import('@/views/QueuesView.vue'),
          meta: { anyOf: ['appointments.read', 'appointments.update'] },
        },
        {
          path: 'appointments',
          name: 'appointments',
          component: () => import('@/views/AppointmentsView.vue'),
          meta: { anyOf: ['appointments.read'] },
        },
        {
          path: 'workshop',
          name: 'workshop',
          component: () => import('@/views/WorkshopView.vue'),
          meta: { anyOf: ['work_orders.read'] },
        },
        {
          path: 'jobs',
          name: 'jobs',
          component: () => import('@/views/JobsView.vue'),
          meta: { anyOf: ['work_orders.read'] },
        },
        {
          path: 'jobs/:id',
          name: 'job-detail',
          component: () => import('@/views/JobDetailView.vue'),
          meta: { anyOf: ['work_orders.read'] },
        },
        {
          path: 'customers',
          name: 'customers',
          component: () => import('@/views/CustomersView.vue'),
          meta: { anyOf: ['customers.read'] },
        },
        {
          path: 'customers/:id',
          name: 'customer-detail',
          component: () => import('@/views/CustomerDetailView.vue'),
          meta: { anyOf: ['customers.read'] },
        },
        {
          path: 'vehicles',
          name: 'vehicles',
          component: () => import('@/views/VehiclesView.vue'),
          meta: { anyOf: ['vehicles.read'] },
        },
        {
          path: 'inventory',
          name: 'inventory',
          component: () => import('@/views/InventoryView.vue'),
          meta: { anyOf: ['inventory.read'] },
        },
        {
          path: 'procurement',
          name: 'procurement',
          component: () => import('@/views/ProcurementView.vue'),
          meta: { anyOf: ['procurement.read'] },
        },
        {
          path: 'billing',
          name: 'billing',
          component: () => import('@/views/BillingView.vue'),
          meta: { anyOf: ['invoices.read', 'payments.create'] },
        },
        {
          path: 'analytics',
          name: 'analytics',
          component: () => import('@/views/AnalyticsView.vue'),
          meta: { anyOf: ['analytics.read'] },
        },
        {
          path: 'users',
          name: 'users-admin',
          component: () => import('@/views/UsersAdminView.vue'),
          meta: { anyOf: ['staff.read', 'roles.manage'] },
        },
        {
          path: 'site',
          name: 'site-control',
          component: () => import('@/views/SiteControlView.vue'),
          meta: { anyOf: ['site.manage'] },
        },
      ],
    },
    {
      path: '/portal',
      component: () => import('@/layouts/PortalLayout.vue'),
      meta: { requiresAuth: true, portalOnly: true },
      children: [
        {
          path: '',
          name: 'portal-home',
          component: () => import('@/views/portal/PortalHomeView.vue'),
        },
        {
          path: 'jobs/:id',
          name: 'portal-job',
          component: () => import('@/views/portal/PortalJobView.vue'),
        },
        {
          path: 'quotations/:id',
          name: 'portal-quotation',
          component: () => import('@/views/portal/PortalQuotationView.vue'),
        },
        {
          path: 'appointments',
          name: 'portal-appointments',
          component: () => import('@/views/portal/PortalAppointmentsView.vue'),
        },
        {
          path: 'invoices',
          name: 'portal-invoices',
          component: () => import('@/views/portal/PortalInvoicesView.vue'),
        },
        {
          path: 'invoices/:id',
          name: 'portal-invoice',
          component: () => import('@/views/portal/PortalInvoiceView.vue'),
        },
        {
          path: 'profile',
          name: 'portal-profile',
          component: () => import('@/views/portal/PortalProfileView.vue'),
        },
      ],
    },
    // Legacy staff paths → /app/*
    {
      path: '/reception',
      redirect: '/app/reception',
    },
    {
      path: '/queues',
      redirect: '/app/queues',
    },
    {
      path: '/workshop',
      redirect: '/app/workshop',
    },
    {
      path: '/jobs/:pathMatch(.*)*',
      redirect: (to) => `/app/jobs${to.params.pathMatch ? `/${Array.isArray(to.params.pathMatch) ? to.params.pathMatch.join('/') : to.params.pathMatch}` : ''}`,
    },
    {
      path: '/customers/:pathMatch(.*)*',
      redirect: (to) => `/app/customers${to.params.pathMatch ? `/${Array.isArray(to.params.pathMatch) ? to.params.pathMatch.join('/') : to.params.pathMatch}` : ''}`,
    },
    {
      path: '/vehicles',
      redirect: '/app/vehicles',
    },
    {
      path: '/inventory',
      redirect: '/app/inventory',
    },
    {
      path: '/procurement',
      redirect: '/app/procurement',
    },
    {
      path: '/billing',
      redirect: '/app/billing',
    },
    {
      path: '/analytics',
      redirect: '/app/analytics',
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
      // Stay on landing if they explicitly opened it while logged out path... when logged in, send to workspace.
      if (to.name === 'landing') {
        return auth.isStaff ? { name: 'dashboard' } : { name: 'portal-home' }
      }
      if (to.name === 'login') {
        if (auth.isStaff) return { name: 'dashboard' }
        const redirect = typeof to.query.redirect === 'string' ? to.query.redirect : null
        if (redirect && redirect.startsWith('/') && !redirect.startsWith('//')) {
          return redirect
        }
        return { name: 'portal-home' }
      }
    }
    return true
  }

  if (!hasToken) {
    return { name: 'login', query: { redirect: to.fullPath, intent: to.meta.portalOnly ? 'portal' : 'staff' } }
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
    return { name: 'portal-home' }
  }

  if (to.meta.portalOnly && auth.isStaff) {
    return { name: 'dashboard' }
  }

  const required = to.meta.anyOf as string[] | undefined
  if (required?.length && !required.some((code) => auth.hasPermission(code))) {
    return { name: 'dashboard' }
  }

  return true
})

export default router

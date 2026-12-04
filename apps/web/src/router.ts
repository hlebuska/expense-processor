import { createRouter, createWebHistory } from 'vue-router'
import LoginCard from '@/components/LoginCard.vue'
import SignupCard from '@/components/SignupCard.vue'
import AuthenticatedLayout from '@/components/AuthenticatedLayout.vue'
import DashboardPage from '@/components/DashboardPage.vue'
import UploadStatementsPage from '@/components/UploadStatementsPage.vue'
import UploadDetailPage from '@/components/UploadDetailPage.vue'
import TransactionDetailPage from '@/components/TransactionDetailPage.vue'
import TransactionsPage from '@/components/TransactionsPage.vue'
import ProcessingPage from '@/components/ProcessingPage.vue'
import { authService } from '@/api/auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      component: AuthenticatedLayout,
      children: [
        { path: '', redirect: { name: 'dashboard' } },
        { path: 'dashboard', name: 'dashboard', component: DashboardPage },
        { path: 'uploads', name: 'upload-statements', component: UploadStatementsPage },
        { path: 'processing', name: 'processing', component: ProcessingPage },
        { path: 'transactions', name: 'transactions', component: TransactionsPage },
        { path: 'transactions/:transactionId', name: 'transaction-detail', component: TransactionDetailPage },
        { path: 'uploads/:uploadId', name: 'upload-detail', component: UploadDetailPage },
      ],
    },
    {
      path: '/auth',
      redirect: { name: 'auth-login' },
      children: [
        { path: 'login', name: 'auth-login', component: LoginCard },
        { path: 'signup', name: 'auth-signup', component: SignupCard },
      ],
    },
    { path: '/:pathMatch(.*)*', redirect: { name: 'auth-login' } },
  ],
})

router.beforeEach((to) => {
  if (to.name?.toString().startsWith('auth-') && authService.getAccessToken()) {
    return { name: 'dashboard' }
  }
})

export { router }

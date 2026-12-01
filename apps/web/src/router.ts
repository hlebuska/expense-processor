import { createRouter, createWebHistory } from 'vue-router'
import LoginCard from '@/components/LoginCard.vue'
import SignupCard from '@/components/SignupCard.vue'
import AuthenticatedLayout from '@/components/AuthenticatedLayout.vue'
import HomePage from '@/components/HomePage.vue'
import UploadStatementsPage from '@/components/UploadStatementsPage.vue'
import UploadDetailPage from '@/components/UploadDetailPage.vue'
import TransactionsPage from '@/components/TransactionsPage.vue'
import ProcessingPage from '@/components/ProcessingPage.vue'

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      component: AuthenticatedLayout,
      children: [
        { path: '', name: 'home', component: HomePage },
        { path: 'upload-statements', name: 'upload-statements', component: UploadStatementsPage },
        { path: 'processing', name: 'processing', component: ProcessingPage },
        { path: 'transactions', name: 'transactions', component: TransactionsPage },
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

import { createRouter, createWebHistory } from 'vue-router'
import LoginCard from '@/components/LoginCard.vue'
import SignupCard from '@/components/SignupCard.vue'

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: { name: 'auth-login' } },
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

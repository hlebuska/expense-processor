<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter, RouterLink, RouterView } from 'vue-router'
import { File as FileIcon, HandCoins, LayoutGridCircles, LogOut, Moon, ReceiptText, Sun, Workflow } from '@lucide/vue'
import {
  DropdownMenuRoot,
  DropdownMenuTrigger,
  DropdownMenuPortal,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuItem,
} from 'reka-ui'
import { authService } from '@/api/auth'

const router = useRouter()
const route = useRoute()
const email = computed(() => authService.getEmail() ?? '')
const avatarLetter = computed(() => email.value.charAt(0).toUpperCase() || '?')
const isDark = ref(false)

function isSidebarLinkActive(name: string) {
  if (name === 'upload-statements' && route.name === 'upload-detail') return true

  const path = router.resolve({ name }).path
  return route.path === path || route.path.startsWith(`${path}/`)
}

onMounted(() => {
  if (!authService.getAccessToken()) {
    router.replace({ name: 'auth-login' })
    return
  }

  isDark.value = localStorage.getItem('theme') === 'dark'
  document.documentElement.classList.toggle('dark', isDark.value)
})

function toggleTheme() {
  isDark.value = !isDark.value
  document.documentElement.classList.toggle('dark', isDark.value)
  localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
}

function signOut() {
  authService.clearAccessToken()
  router.replace({ name: 'auth-login' })
}
</script>

<template>
  <div class="flex min-h-svh bg-muted text-foreground">
    <svg class="absolute size-0" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="sidebar-icon-gradient" x1="0%" y1="100%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#ec4899" />
          <stop offset="52%" stop-color="#c084fc" />
          <stop offset="100%" stop-color="#8b5cf6" />
        </linearGradient>
      </defs>
    </svg>
    <aside
      data-slot="sidebar"
      class="hidden w-64 shrink-0 border-r bg-muted text-sidebar-foreground md:block"
      aria-label="Sidebar"
    >
      <RouterLink
        :to="{ name: 'dashboard' }"
        class="m-2 flex  items-center gap-2 rounded-lg -white px-3 py-0.5"
      >
        <span class="flex size-9 shrink-0 items-center justify-center rounded-lg bg-black/90 text-white">
          <HandCoins :stroke-width="1.5" class="size-6" />
        </span>
        <span class="text-base  tracking-tight">Expense Processor</span>
      </RouterLink>
      <div class="h-px bg-border" aria-hidden="true" />
      <nav class="flex flex-col gap-1 p-2">
        <RouterLink
          :to="{ name: 'dashboard' }"
          :aria-current="isSidebarLinkActive('dashboard') ? 'page' : undefined"
          class="sidebar-link flex h-[34px] items-center gap-2 rounded-lg px-3 text-sm font-normal transition-colors hover:bg-white/60 hover:text-sidebar-accent-foreground"
        >
          <LayoutGridCircles class="size-4" />
          <span>Dashboard</span>
        </RouterLink>
        <RouterLink
          :to="{ name: 'upload-statements' }"
          :aria-current="isSidebarLinkActive('upload-statements') ? 'page' : undefined"
          class="sidebar-link flex h-[34px] items-center gap-2 rounded-lg px-3 text-sm font-normal transition-colors hover:bg-white/60 hover:text-sidebar-accent-foreground"
        >
          <FileIcon class="size-4" />
          <span>Upload Statements</span>
        </RouterLink>
        <RouterLink
          :to="{ name: 'processing' }"
          :aria-current="isSidebarLinkActive('processing') ? 'page' : undefined"
          class="sidebar-link flex h-[34px] items-center gap-2 rounded-lg px-3 text-sm font-normal transition-colors hover:bg-white/60 hover:text-sidebar-accent-foreground"
        >
          <Workflow class="size-4" />
          <span>Processing</span>
        </RouterLink>
        <RouterLink
          :to="{ name: 'transactions' }"
          :aria-current="isSidebarLinkActive('transactions') ? 'page' : undefined"
          class="sidebar-link flex h-[34px] items-center gap-2 rounded-lg px-3 text-sm font-normal transition-colors hover:bg-white/60 hover:text-sidebar-accent-foreground"
        >
          <ReceiptText class="size-4" />
          <span>Transactions</span>
        </RouterLink>
      </nav>
    </aside>
    <main class="flex min-w-0 flex-1 flex-col">
      <header class="flex h-12 shrink-0 items-center justify-end bg-background px-4 sm:px-6">
        <DropdownMenuRoot>
          <DropdownMenuTrigger
            aria-label="Open account menu"
            class="flex size-8 items-center justify-center rounded-full bg-fuchsia-200 text-sm font-medium text-fuchsia-950 transition-colors hover:bg-fuchsia-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            {{ avatarLetter }}
          </DropdownMenuTrigger>
          <DropdownMenuPortal>
            <DropdownMenuContent
              align="end"
              :side-offset="8"
              class="z-50 max-h-[calc(100vh-2rem)] w-72 overflow-y-auto rounded-lg border bg-popover p-1.5 text-popover-foreground shadow-md"
            >
              <DropdownMenuLabel class="flex items-center gap-3 px-2 py-1.5 font-normal">
                <span class="flex size-8 shrink-0 items-center justify-center rounded-full bg-fuchsia-200 text-sm font-medium text-fuchsia-950">
                  {{ avatarLetter }}
                </span>
                <span class="min-w-0 flex-1 truncate text-sm">{{ email }}</span>
              </DropdownMenuLabel>
              <DropdownMenuSeparator class="my-0.5 h-px bg-border" />
              <DropdownMenuItem
                class="flex cursor-pointer select-none items-center gap-2 rounded-md px-2 py-1.5 text-sm outline-none focus:bg-accent focus:text-accent-foreground"
                @select.prevent="toggleTheme"
              >
                <component :is="isDark ? Sun : Moon" class="size-4" />
                {{ isDark ? 'Light theme' : 'Dark theme' }}
              </DropdownMenuItem>
              <DropdownMenuSeparator class="my-0.5 h-px bg-border" />
              <DropdownMenuItem
                class="flex cursor-pointer select-none items-center gap-2 rounded-md px-2 py-1.5 text-sm text-destructive outline-none focus:bg-accent"
                @select="signOut"
              >
                <LogOut class="size-4" />
                Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenuPortal>
        </DropdownMenuRoot>
      </header>
      <RouterView />
    </main>
  </div>
</template>

<style>
.sidebar-link[aria-current='page'] {
  background: color-mix(in oklch, #a855f7 10%, transparent);
  color: #9333ea;
}

.dark .sidebar-link[aria-current='page'] {
  color: #d8b4fe;
}

.sidebar-link[aria-current='page'] svg {
  stroke: url('#sidebar-icon-gradient');
}
</style>

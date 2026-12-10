<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { AuthApiError, authService } from '@/api/auth'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import {
  Field,
  FieldError,
  FieldGroup,
  FieldLabel,
} from '@/components/ui/field'
import { Input } from '@/components/ui/input'

const emit = defineEmits<{
  forgotPassword: []
}>()

const email = ref('')
const password = ref('')
const errors = ref<Record<string, string>>({})
const router = useRouter()
const requestError = ref('')
const isSubmitting = ref(false)
const successMessage = ref('')

async function handleSubmit() {
  const nextErrors: Record<string, string> = {}
  requestError.value = ''
  successMessage.value = ''

  if (!email.value.trim()) {
    nextErrors.email = 'Enter your email address.'
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value)) {
    nextErrors.email = 'Enter a valid email address.'
  }

  if (password.value.length < 8) {
    nextErrors.password = 'Password must be at least 8 characters.'
  }

  errors.value = nextErrors

  if (Object.keys(nextErrors).length === 0) {
    isSubmitting.value = true
    try {
      await authService.login({ email: email.value.trim(), password: password.value })
      await router.push({ name: 'dashboard' })
    } catch (error) {
      requestError.value = error instanceof AuthApiError
        ? error.message
        : 'Could not connect to the authentication service. Try again.'
    } finally {
      isSubmitting.value = false
    }
  }
}
</script>

<template>
  <main class="flex min-h-svh items-center justify-center bg-background p-4 text-foreground sm:p-8">
  <Card class="w-full max-w-md gap-4 p-5 sm:gap-5 sm:p-6">
    <CardHeader class="gap-2 p-0">
      <CardTitle class="text-lg font-semibold tracking-tight sm:text-xl">
        Login to your account
      </CardTitle>
      <CardDescription class="max-w-md text-sm leading-relaxed">
        Enter your email below to login to your account
      </CardDescription>
      <CardAction class="row-span-2">
        <Button variant="link" class="text-sm text-primary" @click="router.push({ name: 'auth-signup' })">
          Sign Up
        </Button>
      </CardAction>
    </CardHeader>

    <CardContent class="p-0">
      <form novalidate class="grid gap-4 sm:gap-5" @submit.prevent="handleSubmit">
        <p v-if="requestError" role="alert" class="text-sm text-destructive">{{ requestError }}</p>
        <p v-if="successMessage" role="status" class="text-sm text-primary">{{ successMessage }}</p>
        <FieldGroup class="gap-4">
          <Field :data-invalid="Boolean(errors.email)">
            <FieldLabel for="email">Email</FieldLabel>
            <Input
              id="email"
              v-model="email"
              type="email"
              name="email"
              autocomplete="email"
              placeholder="m@example.com"
              :aria-invalid="Boolean(errors.email)"
              class="h-9 rounded-lg px-3 text-sm sm:h-10"
            />
            <FieldError v-if="errors.email">{{ errors.email }}</FieldError>
          </Field>

          <Field :data-invalid="Boolean(errors.password)">
            <div class="flex items-center justify-between gap-4">
              <FieldLabel for="password">Password</FieldLabel>
              <Button
                variant="link"
                type="button"
                class="h-auto p-0 text-xs underline sm:text-sm"
                @click="emit('forgotPassword')"
              >
                Forgot your password?
              </Button>
            </div>
            <Input
              id="password"
              v-model="password"
              type="password"
              name="password"
              autocomplete="current-password"
              :aria-invalid="Boolean(errors.password)"
              class="h-9 rounded-lg px-3 text-sm sm:h-10"
            />
            <FieldError v-if="errors.password">{{ errors.password }}</FieldError>
          </Field>
        </FieldGroup>

        <Button type="submit" :disabled="isSubmitting" class="mt-1 h-10 w-full text-sm font-medium sm:h-11">
          {{ isSubmitting ? 'Signing in…' : 'Login' }}
        </Button>
      </form>
    </CardContent>
  </Card>
  </main>
</template>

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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const currency = ref('KZT')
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

  if (confirmPassword.value !== password.value) {
    nextErrors.confirmPassword = 'Passwords do not match.'
  }

  errors.value = nextErrors

  if (Object.keys(nextErrors).length === 0) {
    isSubmitting.value = true
    try {
      await authService.register({
        email: email.value.trim(),
        password: password.value,
        base_currency: currency.value,
      })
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
        Create your account
      </CardTitle>
      <CardDescription class="text-sm leading-relaxed">
        Set up your account and preferred currency.
      </CardDescription>
      <CardAction class="row-span-2">
        <Button variant="link" class="text-sm text-primary" @click="router.push({ name: 'auth-login' })">
          Login
        </Button>
      </CardAction>
    </CardHeader>

    <CardContent class="p-0">
      <form novalidate class="grid gap-4" @submit.prevent="handleSubmit">
        <p v-if="requestError" role="alert" class="text-sm text-destructive">{{ requestError }}</p>
        <p v-if="successMessage" role="status" class="text-sm text-primary">{{ successMessage }}</p>
        <FieldGroup class="gap-3">
          <Field :data-invalid="Boolean(errors.email)">
            <FieldLabel for="signup-email">Email</FieldLabel>
            <Input
              id="signup-email"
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
            <FieldLabel for="signup-password">Password</FieldLabel>
            <Input
              id="signup-password"
              v-model="password"
              type="password"
              name="password"
              autocomplete="new-password"
              :aria-invalid="Boolean(errors.password)"
              class="h-9 rounded-lg px-3 text-sm sm:h-10"
            />
            <FieldError v-if="errors.password">{{ errors.password }}</FieldError>
          </Field>

          <Field :data-invalid="Boolean(errors.confirmPassword)">
            <FieldLabel for="signup-confirm-password">Confirm password</FieldLabel>
            <Input
              id="signup-confirm-password"
              v-model="confirmPassword"
              type="password"
              name="confirm-password"
              autocomplete="new-password"
              :aria-invalid="Boolean(errors.confirmPassword)"
              class="h-9 rounded-lg px-3 text-sm sm:h-10"
            />
            <FieldError v-if="errors.confirmPassword">{{ errors.confirmPassword }}</FieldError>
          </Field>

          <Field>
            <FieldLabel for="signup-currency">Default currency</FieldLabel>
            <Select v-model="currency">
              <SelectTrigger id="signup-currency" class="h-9 w-full rounded-lg sm:h-10">
                <SelectValue placeholder="Choose a currency" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="KZT">KZT — Kazakhstani tenge</SelectItem>
                <SelectItem value="USD">USD — US dollar</SelectItem>
                <SelectItem value="EUR">EUR — Euro</SelectItem>
                <SelectItem value="GBP">GBP — Pound sterling</SelectItem>
              </SelectContent>
            </Select>
          </Field>
        </FieldGroup>

        <Button type="submit" :disabled="isSubmitting" class="mt-1 h-10 w-full text-sm font-medium sm:h-11">
          {{ isSubmitting ? 'Creating account…' : 'Create account' }}
        </Button>
      </form>
    </CardContent>
  </Card>
  </main>
</template>

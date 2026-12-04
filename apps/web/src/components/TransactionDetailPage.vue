<script setup lang="ts">
import { computed } from 'vue'
import { useQuery } from '@tanstack/vue-query'
import { RouterLink, useRoute } from 'vue-router'
import { authService } from '@/api/auth'
import { transactionService } from '@/api/transactions'
import { formatDate } from '@/lib/transactionFormat'
import TransactionAmount from '@/components/TransactionAmount.vue'

const route = useRoute()
const owner = authService.getEmail()
const { data: transaction, error, isLoading } = useQuery({
  queryKey: computed(() => ['transaction', owner, String(route.params.transactionId)] as const),
  queryFn: ({ queryKey }) => transactionService.getTransaction(queryKey[2]),
})
</script>

<template>
  <section class="min-h-[calc(100svh-3.5rem)] bg-background">
    <div class="mx-auto w-full max-w-5xl px-4 py-4 sm:px-6 lg:px-8">
      <nav aria-label="Breadcrumb" class="mb-5 text-sm text-muted-foreground">
        <RouterLink :to="{ name: 'transactions' }" class="hover:text-foreground hover:underline">Transactions</RouterLink>
        <span class="mx-2">/</span>
        <span aria-current="page" class="break-words text-foreground">{{ transaction?.description || 'Transaction' }}</span>
      </nav>

      <div class="mb-6">
        <h1 class="break-words text-2xl font-semibold tracking-tight">
          Transaction<span v-if="transaction?.description">: {{ transaction.description }}</span>
        </h1>
      </div>

      <div v-if="isLoading" class="py-6 text-sm text-muted-foreground">Loading transaction…</div>
      <div v-else-if="error" class="py-6 text-sm text-destructive" role="alert">{{ error.message }}</div>
      <table v-else-if="transaction" class="w-full text-sm md:w-1/2">
        <thead>
          <tr class="border-b">
            <th class="h-10 px-4 text-left font-medium text-muted-foreground">Attribute</th>
            <th class="h-10 px-4 text-left font-medium text-muted-foreground">Value</th>
          </tr>
        </thead>
        <tbody>
          <tr class="border-b">
            <th scope="row" class="p-4 text-left font-medium">Description</th>
            <td class="p-4 [overflow-wrap:anywhere]">{{ transaction.description }}</td>
          </tr>
          <tr class="border-b">
            <th scope="row" class="p-4 text-left font-medium">ID</th>
            <td class="break-all p-4 font-mono text-xs">{{ transaction.transaction_id }}</td>
          </tr>
          <tr class="border-b">
            <th scope="row" class="p-4 text-left font-medium">Date</th>
            <td class="p-4">{{ formatDate(transaction.booked_at) }}</td>
          </tr>
          <tr class="border-b">
            <th scope="row" class="p-4 text-left font-medium">Amount</th>
            <td class="p-4">
              <TransactionAmount :amount="Number(transaction.amount)" :currency="transaction.currency" />
            </td>
          </tr>
          <tr>
            <th scope="row" class="p-4 text-left font-medium">Statement</th>
            <td class="p-4 [overflow-wrap:anywhere]">
              <RouterLink v-if="transaction.upload_id" :to="{ name: 'upload-detail', params: { uploadId: transaction.upload_id } }" class="underline underline-offset-4">
                {{ transaction.statement_name ?? 'Unnamed statement' }}
              </RouterLink>
              <span v-else>{{ transaction.statement_name ?? 'Unnamed statement' }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

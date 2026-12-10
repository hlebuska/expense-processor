<script setup lang="ts">
import { computed } from 'vue'
import { Link as LinkIcon } from '@lucide/vue'
import { formatDate } from '@/lib/transactionFormat'
import TransactionAmount from '@/components/TransactionAmount.vue'
import { RouterLink, useRouter } from 'vue-router'
import { useQuery } from '@tanstack/vue-query'
import { authService } from '@/api/auth'
import { transactionService } from '@/api/transactions'
import DataTable from '@/components/DataTable.vue'
import type { DataTableColumn, DataTableRow } from '@/components/dataTable'

const router = useRouter()
const owner = authService.getEmail()
const { data, error, isLoading } = useQuery({
  queryKey: ['transactions', owner],
  queryFn: () => transactionService.getTransactions(),
})

const columns: DataTableColumn[] = [
  { key: 'booked_at', label: 'Date', type: 'date' },
  { key: 'amount', label: 'Amount', type: 'number' },
  { key: 'description', label: 'Description', type: 'text', width: '35%' },
  { key: 'statement_name', label: 'Statement', type: 'text' },
]

const rows = computed<DataTableRow[]>(() => (data.value ?? []).map(transaction => ({
  transaction_id: transaction.transaction_id,
  booked_at: transaction.booked_at,
  description: transaction.description,
  statement_name: transaction.statement_name ?? 'Unnamed statement',
  upload_id: transaction.upload_id,
  amount: transaction.amount,
})))
</script>

<template>
  <section class="min-h-[calc(100svh-3.5rem)] bg-background">
    <div class="mx-auto w-full max-w-5xl px-4 py-4 sm:px-6 lg:px-8">
      <nav aria-label="Breadcrumb" class="mb-5 text-sm text-muted-foreground">
        <span aria-current="page" class="text-foreground">Transactions</span>
      </nav>
      <div class="mb-6">
        <h1 class="text-2xl font-semibold tracking-tight">Transactions</h1>
        <p class="mt-1 text-sm text-muted-foreground">Review transactions extracted from your statements.</p>
      </div>
      <DataTable
        :columns="columns"
        :rows="rows"
        row-key="transaction_id"
        :loading="isLoading"
        :error="error?.message ?? null"
        empty-text="No transactions yet. Processed statement transactions will appear here."
        searchable
        selectable
        @row-click="row => router.push({ name: 'transaction-detail', params: { transactionId: String(row.transaction_id) } })"
      >
        <template #cell-booked_at="{ row }">
          {{ formatDate(String(row.booked_at)) }}
        </template>
        <template #cell-description="{ row }">
          <span class="block w-0 min-w-full truncate">{{ row.description }}</span>
        </template>
        <template #cell-statement_name="{ row }">
          <RouterLink
            v-if="row.upload_id"
            :to="{ name: 'upload-detail', params: { uploadId: row.upload_id } }"
            class="inline-flex items-center gap-1.5 underline-offset-4 hover:underline focus-visible:underline"
            @click.stop
            @keydown.space.stop
            @keydown.enter.stop
          >
            {{ row.statement_name }}
            <LinkIcon class="size-3.5" aria-hidden="true" />
          </RouterLink>
          <span v-else>{{ row.statement_name }}</span>
        </template>
        <template #cell-amount="{ row }">
          <TransactionAmount :amount="Number(row.amount)" class="block text-right" />
        </template>
      </DataTable>
    </div>
  </section>
</template>

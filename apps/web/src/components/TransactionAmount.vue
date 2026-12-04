<script setup lang="ts">
import { amountFormat } from '@/lib/transactionFormat'

defineProps<{ amount: number; currency?: string }>()
</script>

<template>
  <span
    class="font-medium tabular-nums"
    :class="{ 'text-green-700': amount > 0, 'text-red-700': amount < 0 }"
  >
    {{ amountFormat.format(amount) }}<template v-if="currency"> {{ currency }}</template>
  </span>
</template>

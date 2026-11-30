<script setup lang="ts">
import type { HTMLAttributes } from 'vue'
import { cn } from 'cn'

const props = defineProps<{ class?: HTMLAttributes['class'] }>()
</script>

<template><div :class="cn('animate-pulse rounded-md bg-muted', props.class)" /></template>

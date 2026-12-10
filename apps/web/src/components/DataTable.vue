<script setup lang="ts">
import { DropdownMenu, DropdownMenuCheckboxItem, DropdownMenuContent, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { ChevronDown } from '@lucide/vue'
import { computed, ref } from 'vue'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Skeleton } from '@/components/ui/skeleton'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import type { DataTableColumn, DataTableRow } from '@/components/dataTable'

const props = withDefaults(defineProps<{
  columns: DataTableColumn[]
  rows: DataTableRow[]
  rowKey: string
  loading?: boolean
  error?: string | null
  emptyText?: string
  selectable?: boolean
  searchable?: boolean
}>(), {
  loading: false,
  error: null,
  emptyText: 'No rows to display.',
  selectable: false,
  searchable: false,
})

const hidden = ref(new Set<string>())
const filterColumn = ref('')
const filterValue = ref('')
const filterOperator = ref('==')
const selectedFilterColumn = computed({
  get: () => filterColumn.value || props.columns[0]?.key || '',
  set: (value: string) => {
    filterColumn.value = value
    filterValue.value = ''
  },
})
const filterType = computed(() => props.columns.find(column => column.key === selectedFilterColumn.value)?.type)
const visibleColumns = computed(() => props.columns.filter(column => !hidden.value.has(column.key)))
const filteredRows = computed(() => {
  if (!props.searchable || !filterValue.value) return props.rows

  return props.rows.filter(row => {
    const value = row[selectedFilterColumn.value]
    if (value == null || value === '') return false
    const left = String(value)
    const right = filterValue.value
    const comparison = filterType.value === 'number'
      ? Number(left) - Number(right)
      : left.localeCompare(right)

    if (filterOperator.value === '==') return filterType.value === 'number' ? comparison === 0 : left === right
    if (filterOperator.value === '>') return comparison > 0
    if (filterOperator.value === '<') return comparison < 0
    if (filterOperator.value === '>=') return comparison >= 0
    return comparison <= 0
  })
})

function setVisible(key: string, visible: boolean | 'indeterminate') {
  if (visible === true) hidden.value.delete(key)
  else hidden.value.add(key)
}

const emit = defineEmits<{
  rowClick: [row: DataTableRow]
}>()
</script>

<template>
  <div class="mb-3 flex flex-wrap items-center justify-end gap-2">
    <div v-if="searchable" class="mr-auto flex items-center gap-2">
      <Select v-model="selectedFilterColumn">
        <SelectTrigger class="w-40 bg-white" aria-label="Filter column">
          <SelectValue placeholder="Column" />
        </SelectTrigger>
        <SelectContent align="end">
          <SelectItem v-for="column in columns" :key="column.key" :value="column.key">
            {{ column.label }}
          </SelectItem>
        </SelectContent>
      </Select>
      <Select v-model="filterOperator">
        <SelectTrigger class="w-16 bg-white" aria-label="Filter operator">
          <SelectValue />
        </SelectTrigger>
        <SelectContent align="end">
          <SelectItem v-for="operator in ['==', '>', '<', '>=', '<=']" :key="operator" :value="operator">
            {{ operator }}
          </SelectItem>
        </SelectContent>
      </Select>
      <Input
        :key="selectedFilterColumn"
        :model-value="filterValue"
        @update:model-value="filterValue = String($event)"
        aria-label="Filter value"
        class="w-44 bg-white"
        :type="filterType"
        :step="filterType === 'number' ? 'any' : undefined"
        placeholder="Value"
      />
    </div>
    <DropdownMenu>
      <DropdownMenuTrigger class="inline-flex h-8 items-center gap-2 rounded-md border bg-white px-3 text-sm font-medium text-black focus-visible:ring-2 focus-visible:ring-ring">
        Columns <ChevronDown class="size-4" />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" :side-offset="4" class="min-w-44">
        <DropdownMenuCheckboxItem
          v-for="column in columns"
          :key="column.key"
          :model-value="!hidden.has(column.key)"
          :disabled="column.hideable === false || (visibleColumns.length === 1 && !hidden.has(column.key))"
          @update:model-value="setVisible(column.key, $event)"
        >
          {{ column.label }}
        </DropdownMenuCheckboxItem>
      </DropdownMenuContent>
    </DropdownMenu>
  </div>
  <div class="relative z-10 overflow-hidden rounded-md border bg-white">
    <Table>
      <TableHeader class="bg-white">
        <TableRow>
          <TableHead v-for="column in visibleColumns" :key="column.key" :style="{ width: column.width }">
            {{ column.label }}
          </TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        <template v-if="loading">
          <TableRow v-for="row in 4" :key="row">
            <TableCell v-for="column in visibleColumns" :key="column.key">
              <Skeleton class="h-4 w-40 max-w-full" />
            </TableCell>
          </TableRow>
        </template>
        <TableRow v-else-if="error">
          <TableCell :colspan="visibleColumns.length" class="h-24 text-center text-destructive" role="alert">
            {{ error }}
          </TableCell>
        </TableRow>
        <TableRow v-else-if="filteredRows.length === 0">
          <TableCell :colspan="visibleColumns.length" class="h-24 text-center text-muted-foreground">
            {{ emptyText }}
          </TableCell>
        </TableRow>
        <template v-else>
          <TableRow
            v-for="row in filteredRows"
            :key="String(row[rowKey])"
            :class="selectable ? 'cursor-pointer hover:bg-accent/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring' : undefined"
            :role="selectable ? 'link' : undefined"
            :tabindex="selectable ? 0 : undefined"
            @click="selectable && emit('rowClick', row)"
            @keydown.enter.prevent="selectable && emit('rowClick', row)"
            @keydown.space.prevent="selectable && emit('rowClick', row)"
          >
            <TableCell v-for="column in visibleColumns" :key="column.key">
              <slot :name="`cell-${column.key}`" :row="row" :value="row[column.key]">
                {{ row[column.key] }}
              </slot>
            </TableCell>
          </TableRow>
        </template>
      </TableBody>
    </Table>
  </div>
</template>

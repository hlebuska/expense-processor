<script setup lang="ts">
import { computed, ref } from 'vue'
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { authService } from '@/api/auth'
import { isActiveUpload } from '@/lib/uploadStatus'
import { Plus, UploadCloud } from '@lucide/vue'
import { useRouter } from 'vue-router'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { uploadService, type UploadResponse } from '@/api/upload'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import DataTable from '@/components/DataTable.vue'
import type { DataTableColumn, DataTableRow } from '@/components/dataTable'

const queryClient = useQueryClient()
const listKey = ['uploads', authService.getEmail()] as const
const { data, error: listError, isLoading } = useQuery({
  queryKey: listKey,
  queryFn: () => uploadService.getUploads(),
  refetchInterval: query => query.state.data?.some(isActiveUpload) ? 3000 : false,
})
const uploads = computed(() => data.value ?? [])
const router = useRouter()
const isDragging = ref(false)
const isUploadDialogOpen = ref(false)
const uploadError = ref('')
const pendingFiles = ref<{ id: string; file_name: string }[]>([])
const tableColumns: DataTableColumn[] = [
  { key: 'upload_id', label: 'Upload ID', type: 'text', hideable: false },
  { key: 'file_name', label: 'File name', type: 'text' },
  { key: 'status', label: 'Status', type: 'text' },
]
const tableRows = computed<DataTableRow[]>(() => [
  ...pendingFiles.value.map(pending => ({
    row_id: pending.id,
    upload_id: 'Uploading…',
    file_name: pending.file_name,
    status: 'uploading',
  })),
  ...uploads.value.map(upload => ({
    row_id: upload.upload_id,
    upload_id: upload.upload_id,
    file_name: upload.file_name,
    status: upload.status,
  })),
])

async function uploadFiles(files: FileList | File[]) {
  uploadError.value = ''
  let uploadedAny = false
  for (const file of Array.from(files)) {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      uploadError.value = `${file.name}: only PDF files are supported.`
      continue
    }

    const pending = { id: `${Date.now()}-${Math.random()}`, file_name: file.name }
    pendingFiles.value.unshift(pending)

    try {
      const upload = await uploadService.uploadStatement(file)
      queryClient.setQueryData<UploadResponse[]>(listKey, previous => [
        upload, ...(previous ?? []).filter(item => item.upload_id !== upload.upload_id),
      ])
      uploadedAny = true
    } catch (error) {
      uploadError.value = error instanceof Error ? error.message : 'Statement upload failed.'
    } finally {
      pendingFiles.value = pendingFiles.value.filter((item) => item.id !== pending.id)
    }
  }
  if (uploadedAny) {
    void queryClient.invalidateQueries({ queryKey: listKey, exact: true })
    isUploadDialogOpen.value = false
  }
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  if (input.files?.length) void uploadFiles(input.files)
  input.value = ''
}

function onDrop(event: DragEvent) {
  isDragging.value = false
  if (event.dataTransfer?.files.length) void uploadFiles(event.dataTransfer.files)
}

function statusLabel(status: string) {
  if (status === 'awaiting_queue') return 'Waiting to be queued'
  if (status === 'processing') return 'Processing'
  if (status === 'processed') return 'Processed'
  if (status === 'failed') return 'Failed'
  return status.charAt(0).toUpperCase() + status.slice(1)
}

function openUpload(row: DataTableRow) {
  if (row.status === 'uploading' || typeof row.upload_id !== 'string') return
  void router.push({ name: 'upload-detail', params: { uploadId: row.upload_id } })
}
</script>

<template>
  <section class="min-h-[calc(100svh-3.5rem)] bg-background">
    <div class="mx-auto w-full max-w-5xl px-4 py-4 sm:px-6 lg:px-8">
      <nav aria-label="Breadcrumb" class="mb-5 text-sm text-muted-foreground">
        <span aria-current="page" class="text-foreground">Uploads</span>
      </nav>
      <div class="mb-6 flex items-center justify-between gap-4">
        <div>
          <h1 class="text-2xl font-semibold tracking-tight">Upload Statements</h1>
          <p class="mt-1 text-sm text-muted-foreground">Manage your uploaded statements.</p>
        </div>
        <Button @click="isUploadDialogOpen = true"><Plus class="size-4" /> Upload</Button>
      </div>
      <DataTable
        :columns="tableColumns"
        :rows="tableRows"
        row-key="row_id"
        :loading="isLoading"
        :error="listError?.message ?? null"
        empty-text="No uploads yet."
        searchable
        selectable
        @row-click="openUpload"
      >
        <template #cell-upload_id="{ row }">
          <span class="block truncate font-mono text-xs text-muted-foreground">{{ row.upload_id }}</span>
        </template>
        <template #cell-file_name="{ row }">
          <span class="block truncate font-medium">{{ row.file_name }}</span>
        </template>
        <template #cell-status="{ row }">
          <Badge
            :variant="['processed', 'complete', 'completed'].includes(String(row.status).toLowerCase()) ? 'success' : ['awaiting_queue', 'queued', 'processing', 'uploading'].includes(String(row.status).toLowerCase()) ? 'secondary' : 'destructive'"
            class="gap-1.5 px-2.5 py-1 font-bold"
          >
            <span class="size-1.5 rounded-full bg-current" />
            {{ statusLabel(String(row.status)) }}
          </Badge>
        </template>
      </DataTable>
    </div>
    <Dialog v-model:open="isUploadDialogOpen">
        <DialogContent class="max-w-lg rounded-lg border bg-background p-6 shadow-lg">
          <DialogTitle class="text-lg font-semibold">Upload statements</DialogTitle>
          <DialogDescription class="mt-1 text-sm text-muted-foreground">Choose PDF files to add to your uploads.</DialogDescription>
          <label class="group mt-6 flex min-h-56 cursor-pointer flex-col items-center justify-center rounded-md border border-dashed border-muted-foreground/30 px-5 text-center transition-colors hover:border-foreground/40 hover:bg-muted/50" :class="{ 'border-foreground/60 bg-muted/70': isDragging }" @dragover.prevent="isDragging = true" @dragleave.prevent="isDragging = false" @drop.prevent="onDrop">
            <input class="sr-only" type="file" multiple accept=".pdf,application/pdf" @change="onFileChange" />
            <span class="flex size-11 items-center justify-center rounded-md border bg-background"><UploadCloud class="size-5" /></span>
            <span class="mt-4 text-sm font-medium">Drop files to upload</span>
            <span class="mt-1 text-sm text-muted-foreground">or <span class="font-medium text-foreground underline underline-offset-4">browse files</span></span>
            <span class="mt-4 text-xs text-muted-foreground">PDF files</span>
            <span v-if="uploadError" class="mt-3 text-xs text-destructive" role="alert">{{ uploadError }}</span>
          </label>
        </DialogContent>
    </Dialog>
  </section>
</template>

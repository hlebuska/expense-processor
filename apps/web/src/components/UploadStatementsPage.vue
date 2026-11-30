<script setup lang="ts">
import { ref } from 'vue'
import { FileArchive, FileSpreadsheet, FileText, UploadCloud } from '@lucide/vue'
import { Badge } from '@/components/ui/badge'
import { uploadService } from '@/api/upload'

const uploads = ref([
  { name: 'january-checking.pdf', type: 'PDF document', size: '2.4 MB', uploaded: 'Nov 28, 2026', status: 'Processed' },
  { name: 'business-card-nov.csv', type: 'CSV spreadsheet', size: '184 KB', uploaded: 'Nov 27, 2026', status: 'Processing' },
  { name: 'quarterly-statements.zip', type: 'ZIP archive', size: '8.1 MB', uploaded: 'Nov 26, 2026', status: 'Processed' },
  { name: 'october-savings.pdf', type: 'PDF document', size: '1.7 MB', uploaded: 'Nov 24, 2026', status: 'Failed' },
  { name: 'expense-report-q3.xlsx', type: 'Excel spreadsheet', size: '326 KB', uploaded: 'Nov 21, 2026', status: 'Processed' },
  { name: 'bank-export-0926.csv', type: 'CSV spreadsheet', size: '96 KB', uploaded: 'Nov 18, 2026', status: 'Processed' },
  { name: 'travel-receipts.zip', type: 'ZIP archive', size: '12.6 MB', uploaded: 'Nov 14, 2026', status: 'Processed' },
  { name: 'visa-statement.pdf', type: 'PDF document', size: '2.1 MB', uploaded: 'Nov 10, 2026', status: 'Processed' },
  { name: 'payroll-october.xlsx', type: 'Excel spreadsheet', size: '412 KB', uploaded: 'Nov 06, 2026', status: 'Processed' },
  { name: 'checking-august.pdf', type: 'PDF document', size: '1.9 MB', uploaded: 'Oct 30, 2026', status: 'Processed' },
])
const isDragging = ref(false)
const uploadError = ref('')
const pendingFiles = ref<string[]>([])

function formatFileSize(size: number) {
  return size < 1024 * 1024 ? `${Math.max(1, Math.round(size / 1024))} KB` : `${(size / (1024 * 1024)).toFixed(1)} MB`
}

async function uploadFiles(files: FileList | File[]) {
  uploadError.value = ''
  for (const file of Array.from(files)) {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      uploadError.value = `${file.name}: only PDF files are supported.`
      continue
    }

    const name = `${file.name}-${Date.now()}-${Math.random()}`
    pendingFiles.value.push(name)
    uploads.value.unshift({ name: file.name, type: 'PDF document', size: formatFileSize(file.size), uploaded: new Date().toLocaleDateString(), status: 'Uploading' })

    try {
      const result = await uploadService.uploadStatement(file)
      const upload = uploads.value.find((item) => item.name === file.name && item.status === 'Uploading')
      if (upload) upload.status = result.status === 'queued' ? 'Processing' : result.status
    } catch (error) {
      const upload = uploads.value.find((item) => item.name === file.name && item.status === 'Uploading')
      if (upload) upload.status = 'Failed'
      uploadError.value = error instanceof Error ? error.message : 'Statement upload failed.'
    } finally {
      pendingFiles.value = pendingFiles.value.filter((pending) => pending !== name)
    }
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

function fileIcon(type: string) {
  if (type.includes('spreadsheet')) return FileSpreadsheet
  if (type.includes('archive')) return FileArchive
  return FileText
}
</script>

<template>
  <section class="grid h-[calc(100svh-3.5rem)] min-h-0 grid-cols-1 overflow-hidden lg:grid-cols-[minmax(300px,360px)_minmax(0,1fr)]">
    <aside class="flex min-h-0 flex-col border-b bg-muted/80 lg:border-b-0 lg:border-r">
      <div class="flex min-h-0 flex-1 flex-col">
        <div class="min-h-64 flex-1 bg-background" />
        <div class="h-px shrink-0 bg-border" />
        <label class="group flex min-h-64 flex-1 cursor-pointer flex-col items-center justify-center border border-dashed border-muted-foreground/30 bg-background px-5 text-center transition-colors hover:border-foreground/40 hover:bg-muted/70" :class="{ 'border-foreground/60 bg-muted/70': isDragging }" @dragover.prevent="isDragging = true" @dragleave.prevent="isDragging = false" @drop.prevent="onDrop">
          <input class="sr-only" type="file" multiple accept=".pdf,application/pdf" @change="onFileChange" />
          <span class="flex size-12 items-center justify-center rounded-xl border bg-background shadow-sm transition-transform group-hover:-translate-y-0.5">
            <UploadCloud class="size-5 text-foreground" />
          </span>
          <span class="mt-4 text-sm font-medium">Drop files to upload</span>
          <span class="mt-1 text-sm text-muted-foreground">or <span class="font-medium text-foreground underline underline-offset-4">browse files</span></span>
          <span class="mt-5 text-xs text-muted-foreground">PDF files</span>
          <span v-if="uploadError" class="mt-3 text-xs text-destructive" role="alert">{{ uploadError }}</span>
        </label>
      </div>
    </aside>

    <div class="flex min-h-0 flex-col bg-background">
      <div class="min-h-0 flex-1 overflow-auto bg-muted/80">
        <table class="w-full min-w-[700px] table-fixed caption-bottom text-sm">
          <colgroup>
            <col class="w-[55%]" />
            <col class="w-[12%]" />
            <col class="w-[18%]" />
            <col class="w-[15%]" />
          </colgroup>
          <thead class="sticky top-0 z-10 bg-background text-left text-xs text-muted-foreground backdrop-blur">
            <tr class="border-b">
              <th class="h-1  1 border-r px-4 font-medium">File name</th>
              <th class="h-11 border-r px-4 font-medium">Size</th>
              <th class="h-11 border-r px-4 font-medium">Uploaded</th>
              <th class="h-11 px-4 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="upload in uploads" :key="upload.name" class="border-b bg-background last:border-0 hover:bg-muted/40">
              <td class="border-r px-2 py-2">
                <div class="flex items-center gap-1.5">
                  <component :is="fileIcon(upload.type)" class="size-4 shrink-0 text-muted-foreground" />
                  <span class="min-w-0">
                    <span class="block truncate font-medium text-muted-foreground">{{ upload.name }}</span>
                  </span>
                </div>
              </td>
              <td class="whitespace-nowrap border-r px-4 py-3.5 text-muted-foreground">{{ upload.size }}</td>
              <td class="whitespace-nowrap border-r px-4 py-3.5 text-muted-foreground">{{ upload.uploaded }}</td>
              <td class="px-4 py-3.5">
                <Badge
                  :variant="upload.status === 'Processed' ? 'success' : ['Processing', 'Uploading'].includes(upload.status) ? 'secondary' : 'destructive'"
                  class="gap-1.5 px-2.5 py-1"
                >
                  <span class="size-1.5 rounded-full bg-current" />
                  {{ upload.status }}
                </Badge>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>

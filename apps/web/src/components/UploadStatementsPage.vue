<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Plus, UploadCloud } from '@lucide/vue'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { uploadService, type UploadResponse } from '@/api/upload'
import { DialogRoot, DialogPortal, DialogOverlay, DialogContent, DialogTitle, DialogDescription } from 'reka-ui'

const uploads = ref<UploadResponse[]>([])
const isDragging = ref(false)
const isUploadDialogOpen = ref(false)
const uploadError = ref('')
const listError = ref('')
const isLoading = ref(true)
const pendingFiles = ref<{ id: string; file_name: string }[]>([])

onMounted(() => {
  void loadUploads()
})

async function loadUploads() {
  isLoading.value = true
  listError.value = ''
  try {
    uploads.value = await uploadService.getUploads()
  } catch (error) {
    listError.value = error instanceof Error ? error.message : 'Could not load uploads.'
  } finally {
    isLoading.value = false
  }
}

async function uploadFiles(files: FileList | File[]) {
  uploadError.value = ''
  let uploadedAny = false
  for (const file of Array.from(files)) {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      uploadError.value = `${file.name}: only PDF files are supported.`
      continue
    }

    const pending = { id: `${Date.now()}-${Math.random()}`, file_name: file.name }
    pendingFiles.value.push(pending)

    try {
      await uploadService.uploadStatement(file)
      uploadedAny = true
    } catch (error) {
      uploadError.value = error instanceof Error ? error.message : 'Statement upload failed.'
    } finally {
      pendingFiles.value = pendingFiles.value.filter((item) => item.id !== pending.id)
    }
  }
  if (uploadedAny) {
    await loadUploads()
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
  if (status === 'queued') return 'Processing'
  return status.charAt(0).toUpperCase() + status.slice(1)
}
</script>

<template>
  <section class="min-h-[calc(100svh-3.5rem)] bg-background">
    <div class="mx-auto w-full max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      <div class="mb-6 flex items-center justify-between gap-4">
        <div>
          <h1 class="text-2xl font-semibold tracking-tight">Uploads</h1>
          <p class="mt-1 text-sm text-muted-foreground">Manage your uploaded statements.</p>
        </div>
        <Button @click="isUploadDialogOpen = true"><Plus class="size-4" /> Upload</Button>
      </div>
      <div class="overflow-hidden rounded-md border">
        <div class="overflow-x-auto">
          <table class="w-full caption-bottom text-sm">
            <thead class="bg-muted [&_tr]:border-b">
              <tr class="border-b transition-colors">
                <th class="h-10 px-4 text-left align-middle font-medium text-muted-foreground">File name</th>
                <th class="h-10 px-4 text-left align-middle font-medium text-muted-foreground">Upload ID</th>
                <th class="h-10 px-4 text-left align-middle font-medium text-muted-foreground">Status</th>
              </tr>
            </thead>
            <tbody class="[&_tr:last-child]:border-0">
            <tr v-if="isLoading">
              <td colspan="3" class="h-24 px-4 text-center text-muted-foreground">Loading uploads…</td>
            </tr>
            <tr v-else-if="listError">
              <td colspan="3" class="h-24 px-4 text-center text-destructive" role="alert">{{ listError }}</td>
            </tr>
            <tr v-else-if="uploads.length === 0 && pendingFiles.length === 0">
              <td colspan="3" class="h-24 px-4 text-center text-muted-foreground">No uploads yet.</td>
            </tr>
            <tr v-for="upload in uploads" :key="upload.upload_id" class="border-b transition-colors hover:bg-muted/50">
              <td class="p-4 align-middle">
                <span class="block truncate font-medium text-muted-foreground">{{ upload.file_name }}</span>
              </td>
              <td class="p-4 align-middle">
                <span class="block truncate font-mono text-xs text-muted-foreground">{{ upload.upload_id }}</span>
              </td>
              <td class="p-4 align-middle">
                <Badge
                  :variant="['processed', 'complete', 'completed'].includes(upload.status.toLowerCase()) ? 'success' : ['queued', 'processing', 'uploading'].includes(upload.status.toLowerCase()) ? 'secondary' : 'destructive'"
                  class="gap-1.5 px-2.5 py-1"
                >
                  <span class="size-1.5 rounded-full bg-current" />
                  {{ statusLabel(upload.status) }}
                </Badge>
              </td>
            </tr>
            <tr v-for="pending in pendingFiles" :key="pending.id" class="border-b transition-colors">
              <td class="p-4 align-middle text-muted-foreground">{{ pending.file_name }}</td>
              <td class="p-4 align-middle text-muted-foreground">Uploading…</td>
              <td class="p-4 align-middle">
                <Badge variant="secondary" class="gap-1.5 px-2.5 py-1">
                  <span class="size-1.5 rounded-full bg-current" />
                  Uploading
                </Badge>
              </td>
            </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
    <DialogRoot v-model:open="isUploadDialogOpen">
      <DialogPortal>
        <DialogOverlay class="fixed inset-0 z-50 bg-black/50" />
        <DialogContent class="fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-lg border bg-background p-6 shadow-lg focus:outline-none">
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
      </DialogPortal>
    </DialogRoot>
  </section>
</template>

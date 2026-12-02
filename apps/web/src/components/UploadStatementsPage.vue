<script setup lang="ts">
import { computed, ref } from 'vue'
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { authService } from '@/api/auth'
import { isActiveUpload } from '@/lib/uploadStatus'
import { ChevronDown, Plus, UploadCloud } from '@lucide/vue'
import { useRouter } from 'vue-router'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { uploadService, type UploadResponse } from '@/api/upload'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { DropdownMenu, DropdownMenuCheckboxItem, DropdownMenuContent, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'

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
const showFileName = ref(true)
const showStatus = ref(true)
const visibleColumnCount = computed(() => 1 + Number(showFileName.value) + Number(showStatus.value))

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
  return status.charAt(0).toUpperCase() + status.slice(1)
}

function openUpload(uploadId: string) {
  void router.push({ name: 'upload-detail', params: { uploadId } })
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
      <div class="mb-3 flex justify-end">
        <DropdownMenu>
          <DropdownMenuTrigger class="inline-flex h-8 items-center gap-2 rounded-md border bg-white px-3 text-sm font-medium text-black shadow-none outline-none hover:bg-white focus-visible:ring-2 focus-visible:ring-ring">
            Columns <ChevronDown class="size-4" />
          </DropdownMenuTrigger>
            <DropdownMenuContent align="end" :side-offset="4" class="min-w-44">
              <DropdownMenuCheckboxItem v-model="showFileName">
                File name
              </DropdownMenuCheckboxItem>
              <DropdownMenuCheckboxItem :model-value="true" disabled>
                Upload ID
              </DropdownMenuCheckboxItem>
              <DropdownMenuCheckboxItem v-model="showStatus">
                Status
              </DropdownMenuCheckboxItem>
            </DropdownMenuContent>
        </DropdownMenu>
      </div>
      <div class="relative z-10 overflow-hidden rounded-md border bg-white">
        <Table>
          <TableHeader class="bg-white">
            <TableRow>
              <TableHead>Upload ID</TableHead>
              <TableHead v-if="showFileName">File name</TableHead>
              <TableHead v-if="showStatus">Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <template v-if="isLoading">
              <TableRow v-for="row in 4" :key="row">
                <TableCell><Skeleton class="h-4 w-56 max-w-full" /></TableCell>
                <TableCell v-if="showFileName"><Skeleton class="h-4 w-40" /></TableCell>
                <TableCell v-if="showStatus"><Skeleton class="h-6 w-24 rounded-full" /></TableCell>
              </TableRow>
            </template>
            <TableRow v-else-if="listError">
              <TableCell :colspan="visibleColumnCount" class="h-24 text-center text-destructive" role="alert">{{ listError.message }}</TableCell>
            </TableRow>
            <TableRow v-else-if="uploads.length === 0 && pendingFiles.length === 0">
              <TableCell :colspan="visibleColumnCount" class="h-24 text-center text-muted-foreground">No uploads yet.</TableCell>
            </TableRow>
            <TableRow v-for="upload in uploads" :key="upload.upload_id" class="cursor-pointer hover:bg-accent/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" role="link" tabindex="0" @click="openUpload(upload.upload_id)" @keydown.enter="openUpload(upload.upload_id)" @keydown.space.prevent="openUpload(upload.upload_id)">
              <TableCell>
                <span class="block truncate font-mono text-xs text-muted-foreground">{{ upload.upload_id }}</span>
              </TableCell>
              <TableCell v-if="showFileName">
                <span class="block truncate font-medium">{{ upload.file_name }}</span>
              </TableCell>
              <TableCell v-if="showStatus">
                <Badge
                  :variant="['processed', 'complete', 'completed'].includes(upload.status.toLowerCase()) ? 'success' : ['awaiting_queue', 'queued', 'processing', 'uploading'].includes(upload.status.toLowerCase()) ? 'secondary' : 'destructive'"
                  class="gap-1.5 px-2.5 py-1 font-bold"
                >
                  <span class="size-1.5 rounded-full bg-current" />
                  {{ statusLabel(upload.status) }}
                </Badge>
              </TableCell>
            </TableRow>
            <TableRow v-for="pending in pendingFiles" :key="pending.id">
              <TableCell class="text-muted-foreground">Uploading…</TableCell>
              <TableCell v-if="showFileName" class="text-muted-foreground">{{ pending.file_name }}</TableCell>
              <TableCell v-if="showStatus">
                <Badge variant="secondary" class="gap-1.5 px-2.5 py-1 font-bold">
                  <span class="size-1.5 rounded-full bg-current" />
                  Uploading
                </Badge>
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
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

<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { Badge } from '@/components/ui/badge'
import { uploadService, type UploadResponse } from '@/api/upload'

const route = useRoute()
const upload = ref<UploadResponse | null>(null)
const error = ref('')
const isLoading = ref(true)

onMounted(() => {
  void loadUpload()
})

watch(() => route.params.uploadId, () => void loadUpload())

async function loadUpload() {
  const uploadId = route.params.uploadId
  if (typeof uploadId !== 'string') return

  isLoading.value = true
  error.value = ''
  upload.value = null
  try {
    upload.value = await uploadService.getUpload(uploadId)
  } catch (loadError) {
    error.value = loadError instanceof Error ? loadError.message : 'Could not load upload.'
  } finally {
    isLoading.value = false
  }
}

function statusLabel(status: string) {
  if (status === 'queued') return 'Processing'
  return status.charAt(0).toUpperCase() + status.slice(1)
}
</script>

<template>
  <section class="min-h-[calc(100svh-3.5rem)] bg-background">
    <div class="mx-auto w-full max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      <nav aria-label="Breadcrumb" class="mb-5 text-sm text-muted-foreground">
        <RouterLink :to="{ name: 'upload-statements' }" class="hover:text-foreground hover:underline">Uploads</RouterLink>
        <span class="mx-2">/</span>
        <span v-if="upload" aria-current="page" class="text-foreground">{{ upload.file_name }}</span>
        <span v-else aria-current="page">Upload statement</span>
      </nav>

      <div class="mb-6">
        <h1 class="text-2xl font-semibold tracking-tight">
          Upload statement<span v-if="upload">: {{ upload.file_name }}</span>
        </h1>
        <p class="mt-1 text-sm text-muted-foreground">Details for this uploaded statement.</p>
      </div>

      <div v-if="isLoading" class="py-6 text-sm text-muted-foreground">Loading upload…</div>
      <div v-else-if="error" class="py-6 text-sm text-destructive" role="alert">{{ error }}</div>
      <div v-else-if="upload">
        <table class="w-full text-sm md:w-1/2">
          <thead>
            <tr class="border-b">
              <th class="h-10 px-4 text-left font-medium text-muted-foreground">Attribute</th>
              <th class="h-10 px-4 text-left font-medium text-muted-foreground">Value</th>
            </tr>
          </thead>
          <tbody>
            <tr class="border-b">
              <th scope="row" class="p-4 text-left font-medium">Name</th>
              <td class="p-4">{{ upload.file_name }}</td>
            </tr>
            <tr class="border-b">
              <th scope="row" class="p-4 text-left font-medium">ID</th>
              <td class="break-all p-4 font-mono text-xs">{{ upload.upload_id }}</td>
            </tr>
            <tr>
              <th scope="row" class="p-4 text-left font-medium">Status</th>
              <td class="p-4">
                <Badge :variant="['processed', 'complete', 'completed'].includes(upload.status.toLowerCase()) ? 'success' : ['queued', 'processing', 'uploading'].includes(upload.status.toLowerCase()) ? 'secondary' : 'destructive'">
                  {{ statusLabel(upload.status) }}
                </Badge>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>

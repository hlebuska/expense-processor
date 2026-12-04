<script setup lang="ts">
import { computed } from 'vue'
import { useQuery } from '@tanstack/vue-query'
import { authService } from '@/api/auth'
import { isActiveUpload } from '@/lib/uploadStatus'
import { RouterLink, useRoute } from 'vue-router'
import { Badge } from '@/components/ui/badge'
import { uploadService } from '@/api/upload'

const route = useRoute()
const owner = authService.getEmail()
const { data: upload, error, isLoading } = useQuery({
  queryKey: computed(() => ['upload', owner, String(route.params.uploadId)] as const),
  queryFn: ({ queryKey }) => uploadService.getUpload(queryKey[2]),
  refetchInterval: query => query.state.data && isActiveUpload(query.state.data) ? 3000 : false,
})

function statusLabel(status: string) {
  if (status === 'awaiting_queue') return 'Waiting to be queued'
  if (status === 'processing') return 'Processing'
  if (status === 'processed') return 'Processed'
  if (status === 'failed') return 'Failed'
  return status.charAt(0).toUpperCase() + status.slice(1)
}
</script>

<template>
  <section class="min-h-[calc(100svh-3.5rem)] bg-background">
    <div class="mx-auto w-full max-w-5xl px-4 py-4 sm:px-6 lg:px-8">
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
      <div v-else-if="error" class="py-6 text-sm text-destructive" role="alert">{{ error.message }}</div>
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
                <Badge class="font-bold" :variant="['processed', 'complete', 'completed'].includes(upload.status.toLowerCase()) ? 'success' : ['awaiting_queue', 'queued', 'processing', 'uploading'].includes(upload.status.toLowerCase()) ? 'secondary' : 'destructive'">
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

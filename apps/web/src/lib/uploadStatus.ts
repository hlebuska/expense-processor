export function isActiveUpload(upload: { status: string }) {
  return ['awaiting_queue', 'queued', 'processing', 'uploading'].includes(upload.status.toLowerCase())
}

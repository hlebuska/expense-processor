const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000').replace(/\/$/, '')

export interface UploadResponse {
  upload_id: string
  status: string
}

export class UploadApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'UploadApiError'
    this.status = status
  }
}

export class UploadService {
  async uploadStatement(file: File): Promise<UploadResponse> {
    const body = new FormData()
    body.append('file', file)

    const response = await fetch(`${API_BASE_URL}/uploads`, {
      method: 'POST',
      body,
    })

    if (!response.ok) {
      const errorBody: unknown = await response.json().catch(() => null)
      const detail =
        typeof errorBody === 'object' && errorBody !== null && 'detail' in errorBody
          ? errorBody.detail
          : null
      const message =
        typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : response.statusText

      throw new UploadApiError(message || 'Statement upload failed.', response.status)
    }

    return response.json() as Promise<UploadResponse>
  }
}

export const uploadService = new UploadService()

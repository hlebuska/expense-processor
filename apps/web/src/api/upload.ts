const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000').replace(/\/$/, '')

function getAccessToken() {
  return sessionStorage.getItem('access_token')
}

export interface UploadResponse {
  upload_id: string
  file_name: string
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
  async getUploads(): Promise<UploadResponse[]> {
    const token = getAccessToken()
    const response = await fetch(`${API_BASE_URL}/uploads`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })

    if (!response.ok) {
      const errorBody: unknown = await response.json().catch(() => null)
      const detail =
        typeof errorBody === 'object' && errorBody !== null && 'detail' in errorBody
          ? errorBody.detail
          : null
      const message =
        typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : response.statusText

      throw new UploadApiError(message || 'Could not load uploads.', response.status)
    }

    return response.json() as Promise<UploadResponse[]>
  }

  async uploadStatement(file: File): Promise<UploadResponse> {
    const body = new FormData()
    body.append('file', file)
    const token = getAccessToken()

    const response = await fetch(`${API_BASE_URL}/uploads`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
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

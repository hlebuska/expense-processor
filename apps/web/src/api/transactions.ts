import { authService } from './auth'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000').replace(/\/$/, '')

export interface TransactionResponse {
  transaction_id: string
  statement_id: string
  statement_name: string | null
  upload_id: string | null
  booked_at: string
  amount: string
  currency: string
  description: string
}

export class TransactionApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'TransactionApiError'
    this.status = status
  }
}

export class TransactionService {
  private async authenticatedRequest(url: string) {
    const request = (token: string | null) =>
      fetch(url, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })

    const response = await request(authService.getAccessToken())
    if (response.status !== 401) return response

    try {
      const tokens = await authService.refresh()
      if (tokens) return request(tokens.access_token)
    } catch {
      authService.clearAccessToken()
    }

    return response
  }

  getTransactions(limit = 100) {
    return this.get<TransactionResponse[]>(`?limit=${encodeURIComponent(limit)}`)
  }

  getTransaction(id: string) {
    return this.get<TransactionResponse>(`/${encodeURIComponent(id)}`)
  }

  private async get<T>(path: string): Promise<T> {
    const response = await this.authenticatedRequest(`${API_BASE_URL}/transactions${path}`)

    if (!response.ok) {
      const errorBody: unknown = await response.json().catch(() => null)
      const detail =
        typeof errorBody === 'object' && errorBody !== null && 'detail' in errorBody
          ? errorBody.detail
          : null
      const message =
        typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : response.statusText

      throw new TransactionApiError(message || 'Could not load transactions.', response.status)
    }

    return response.json() as Promise<T>
  }
}

export const transactionService = new TransactionService()

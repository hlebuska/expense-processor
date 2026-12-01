const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000').replace(/\/$/, '')

export interface AuthCredentials {
  email: string
  password: string
}

export interface RegisterDetails extends AuthCredentials {
  base_currency: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface RefreshRequest {
  refresh_token: string
}

export interface RegisterResponse extends TokenResponse {
  id: string
  email: string
  base_currency: string
}

export class AuthApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'AuthApiError'
    this.status = status
  }
}

async function post<TResponse, TBody>(path: string, body: TBody): Promise<TResponse> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })

  if (!response.ok) {
    const errorBody: unknown = await response.json().catch(() => null)
    const detail =
      typeof errorBody === 'object' && errorBody !== null && 'detail' in errorBody
        ? errorBody.detail
        : null
    const message =
      typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : response.statusText

    throw new AuthApiError(message || 'Authentication request failed.', response.status)
  }

  return response.json() as Promise<TResponse>
}

export class AuthService {
  private refreshPromise: Promise<TokenResponse | null> | null = null

  async login(credentials: AuthCredentials) {
    const response = await post<TokenResponse, AuthCredentials>('/auth/login', credentials)
    this.saveTokens(response)
    sessionStorage.setItem('user_email', credentials.email)
    return response
  }

  async register(details: RegisterDetails) {
    const response = await post<RegisterResponse, RegisterDetails>('/auth/register', {
      ...details,
      base_currency: details.base_currency.toUpperCase(),
    })
    this.saveTokens(response)
    sessionStorage.setItem('user_email', response.email)
    return response
  }

  getAccessToken() {
    return sessionStorage.getItem('access_token')
  }

  refresh() {
    if (this.refreshPromise) return this.refreshPromise

    this.refreshPromise = this.refreshTokens().finally(() => {
      this.refreshPromise = null
    })
    return this.refreshPromise
  }

  private async refreshTokens() {
    const refreshToken = sessionStorage.getItem('refresh_token')
    if (!refreshToken) return null
    const response = await post<TokenResponse, RefreshRequest>('/auth/refresh', {
      refresh_token: refreshToken,
    })
    this.saveTokens(response)
    return response
  }

  clearAccessToken() {
    sessionStorage.removeItem('access_token')
    sessionStorage.removeItem('refresh_token')
    sessionStorage.removeItem('user_email')
  }

  getEmail() {
    return sessionStorage.getItem('user_email')
  }

  private saveTokens(tokens: TokenResponse) {
    sessionStorage.setItem('access_token', tokens.access_token)
    sessionStorage.setItem('refresh_token', tokens.refresh_token)
  }
}

export const authService = new AuthService()

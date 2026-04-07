
export interface User {
  id: number
  email: string
  is_active: boolean
  is_superuser: boolean
  full_name?: string
}

export interface AuthState {
  user: User | null
  token: string | null
  loading: boolean
  error: string | null
}

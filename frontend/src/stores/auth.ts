
import { defineStore } from 'pinia'
import axios from 'axios'
import router from '../router'
import type { AuthState, User } from '../types/user'

export const useAuthStore = defineStore('auth', {
  state: (): AuthState => ({
    user: null,
    token: localStorage.getItem('token') || null,
    loading: false,
    error: null
  }),
  
  getters: {
    isAuthenticated: (state): boolean => !!state.token
  },
  
  actions: {
    async login(username: string, password: string): Promise<boolean> {
      this.loading = true
      this.error = null
      try {
        const formData = new FormData()
        formData.append('username', username)
        formData.append('password', password)
        
        const response = await axios.post('/api/v1/login/access-token', formData)
        
        this.token = response.data.access_token
        if (this.token) {
            localStorage.setItem('token', this.token)
            
            // Configure axios default header
            axios.defaults.headers.common['Authorization'] = `Bearer ${this.token}`
            
            await this.fetchUser()
            
            // Redirect to home or intended page
            router.push('/')
            return true
        }
        return false
      } catch (error: any) {
        this.error = error.response?.data?.detail || 'Ошибка входа'
        return false
      } finally {
        this.loading = false
      }
    },
    
    async register(email: string, password: string): Promise<boolean> {
        this.loading = true
        this.error = null
        try {
            await axios.post('/api/v1/users/', {
                email,
                password
            })
            // Auto login after registration
            return await this.login(email, password)
        } catch (error: any) {
            this.error = error.response?.data?.detail || 'Ошибка регистрации'
            return false
        } finally {
            this.loading = false
        }
    },

    async fetchUser() {
      if (!this.token) return
      
      try {
        // Ensure header is set (in case of page refresh)
        axios.defaults.headers.common['Authorization'] = `Bearer ${this.token}`
        
        const response = await axios.get<User>('/api/v1/users/me')
        this.user = response.data
      } catch (error) {
        this.logout()
      }
    },
    
    logout() {
      this.user = null
      this.token = null
      localStorage.removeItem('token')
      delete axios.defaults.headers.common['Authorization']
      router.push('/login')
    },
    
    initialize() {
        if (this.token) {
            axios.defaults.headers.common['Authorization'] = `Bearer ${this.token}`
            // Also fetch user on initialization to ensure state is consistent
            this.fetchUser()
        }
    }
  }
})

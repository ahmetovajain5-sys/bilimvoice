import { createApp } from 'vue'
import { createPinia } from 'pinia'
import axios from 'axios'
import './style.css'
import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(createPinia())
app.use(router)

// Setup axios interceptor
axios.interceptors.response.use(
  response => response,
  error => {
    if (error.response && error.response.status === 401) {
      // Clear token
      localStorage.removeItem('token')
      // Redirect to login
      router.push('/login')
    }
    return Promise.reject(error)
  }
)

app.mount('#app')

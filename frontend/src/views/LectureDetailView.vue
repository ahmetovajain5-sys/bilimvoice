<script setup lang="ts">
import { onMounted, onUnmounted, computed, watch, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useLectureStore } from '../stores/lectures.ts'
import type { Lecture } from '../types/lecture'
import MarkdownIt from 'markdown-it'

const md = new MarkdownIt({
  html: false,
  linkify: true,
  typographer: true
})

const renderMarkdown = (text: string | undefined) => {
  if (!text) return ''
  return md.render(text)
}

const route = useRoute()
const store = useLectureStore()

const lecture = computed<Lecture | null>(() => store.currentLecture)
let intervalId: ReturnType<typeof setInterval> | null = null

const startPolling = () => {
  if (intervalId) return
  intervalId = setInterval(() => {
    store.fetchLectureById(route.params.id as string, true)
  }, 5000)
}

const stopPolling = () => {
  if (intervalId) {
    clearInterval(intervalId)
    intervalId = null
  }
}

watch(() => lecture.value?.status, (newStatus) => {
  if (newStatus === 'completed' || newStatus === 'error') {
    stopPolling()
  } else if (newStatus === 'pending' || newStatus === 'processing') {
    startPolling()
  }
})

onMounted(async () => {
  await store.fetchLectureById(route.params.id as string)
  if (lecture.value?.status === 'pending' || lecture.value?.status === 'processing') {
    startPolling()
  }
})

onUnmounted(() => {
  stopPolling()
})

// Tabs logic
const activeTab = ref('summary')
const tabs = [
  { id: 'summary', name: 'Обзор' },
  { id: 'notes', name: 'Конспект' },
  { id: 'quiz', name: 'Тест' },
  { id: 'transcription', name: 'Транскрипция' },
  { id: 'translation', name: 'Перевод' }
]

const availableTabs = computed(() => {
  if (!lecture.value) return []
  return tabs.filter(tab => {
    if (tab.id === 'translation') return !!lecture.value?.target_language
    return true
  })
})

const getStatusColor = (status: string | undefined) => {
  switch (status) {
    case 'pending': return 'bg-yellow-100 text-yellow-800'
    case 'processing': return 'bg-blue-100 text-blue-800'
    case 'completed': return 'bg-green-100 text-green-800'
    case 'error': return 'bg-red-100 text-red-800'
    default: return 'bg-gray-100 text-gray-800'
  }
}

const getStatusText = (status: string | undefined) => {
  switch (status) {
    case 'pending': return 'В очереди'
    case 'processing': return 'Обработка'
    case 'completed': return 'Готово'
    case 'error': return 'Ошибка'
    default: return status
  }
}

const downloadFile = async (format: 'pdf' | 'docx') => {
  if (!lecture.value) return
  
  const token = localStorage.getItem('token')
  const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'
  
  try {
    const response = await fetch(`${baseUrl}/api/v1/lectures/${lecture.value.id}/export/${format}`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
    
    if (response.ok) {
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${lecture.value.title || 'lecture'}.${format}`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } else {
      console.error('Failed to download file')
    }
  } catch (e) {
    console.error('Error downloading file:', e)
  }
}
</script>

<template>
  <div>
    <!-- Loading State -->
    <div v-if="store.loading && !lecture" class="flex justify-center items-center h-64">
       <div class="animate-spin rounded-full h-12 w-12 border-4 border-primary-500 border-t-transparent"></div>
    </div>

    <!-- Error State -->
    <div v-else-if="!lecture" class="text-center py-16">
      <h3 class="text-lg font-medium text-slate-900">Лекция не найдена</h3>
      <router-link to="/" class="mt-4 text-primary-600 hover:text-primary-500">Вернуться к списку</router-link>
    </div>

    <!-- Content -->
    <div v-else>
      <!-- Header -->
      <div class="bg-white shadow-sm border border-slate-200 rounded-xl p-6 mb-6">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div class="flex items-center gap-3 mb-2">
              <router-link to="/" class="text-slate-400 hover:text-slate-600">
                <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                  <path fill-rule="evenodd" d="M9.707 16.707a1 1 0 01-1.414 0l-6-6a1 1 0 010-1.414l6-6a1 1 0 011.414 1.414L5.414 9H17a1 1 0 110 2H5.414l4.293 4.293a1 1 0 010 1.414z" clip-rule="evenodd" />
                </svg>
              </router-link>
              <h1 class="text-2xl font-bold text-slate-900">{{ lecture.title }}</h1>
            </div>
            <div class="flex items-center gap-4 text-sm text-slate-500">
              <span :class="['px-2.5 py-0.5 rounded-full font-medium', getStatusColor(lecture.status)]">
                {{ getStatusText(lecture.status) }}
              </span>
              <span v-if="lecture.created_at">{{ new Date(lecture.created_at).toLocaleString('ru-RU') }}</span>
              <span v-if="lecture.target_language">Перевод на: {{ lecture.target_language }}</span>
            </div>
          </div>
          
          <div class="flex gap-2">
            <button 
              @click="downloadFile('pdf')" 
              class="inline-flex items-center px-4 py-2 border border-slate-200 shadow-sm text-sm font-medium rounded-lg text-slate-700 bg-white hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 transition-colors"
              title="Скачать PDF"
            >
              <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 mr-2 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
              </svg>
              PDF
            </button>
            <button 
              @click="downloadFile('docx')" 
              class="inline-flex items-center px-4 py-2 border border-slate-200 shadow-sm text-sm font-medium rounded-lg text-slate-700 bg-white hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 transition-colors"
              title="Скачать Word"
            >
              <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 mr-2 text-blue-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              Word
            </button>
          </div>
        </div>
      </div>

      <!-- Tabs Navigation -->
      <div class="border-b border-slate-200 mb-6">
        <nav class="-mb-px flex space-x-8" aria-label="Tabs">
          <button
            v-for="tab in availableTabs"
            :key="tab.id"
            @click="activeTab = tab.id"
            :class="[
              activeTab === tab.id
                ? 'border-primary-500 text-primary-600'
                : 'border-transparent text-slate-500 hover:text-slate-700 hover:border-slate-300',
              'whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm transition-colors'
            ]"
          >
            {{ tab.name }}
          </button>
        </nav>
      </div>

      <!-- Tab Content -->
      <div class="bg-white shadow-sm border border-slate-200 rounded-xl min-h-[400px]">
        
        <!-- Summary Tab -->
        <div v-if="activeTab === 'summary'" class="p-6 md:p-8">
          <div v-if="lecture.summary">
            <h3 class="text-xl font-bold text-slate-900 mb-6">Краткое содержание</h3>
            <div class="prose prose-slate prose-lg max-w-none prose-headings:font-bold prose-a:text-primary-600 hover:prose-a:text-primary-500 prose-img:rounded-xl" v-html="renderMarkdown(lecture.summary)"></div>
          </div>
          <div v-else class="text-center py-12 text-slate-500 italic">
            <svg xmlns="http://www.w3.org/2000/svg" class="h-12 w-12 mx-auto text-slate-300 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Краткое содержание формируется...
          </div>
        </div>

        <!-- Notes Tab -->
        <div v-if="activeTab === 'notes'" class="p-6 md:p-8">
           <div v-if="lecture.notes">
            <h3 class="text-xl font-bold text-slate-900 mb-6">Конспект лекции</h3>
            <div class="prose prose-slate prose-lg max-w-none prose-headings:font-bold prose-a:text-primary-600 hover:prose-a:text-primary-500 prose-img:rounded-xl prose-li:marker:text-primary-500" v-html="renderMarkdown(lecture.notes)"></div>
          </div>
          <div v-else class="text-center py-12 text-slate-500 italic">
            <svg xmlns="http://www.w3.org/2000/svg" class="h-12 w-12 mx-auto text-slate-300 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
            </svg>
            Конспект формируется...
          </div>
        </div>

        <!-- Quiz Tab -->
        <div v-if="activeTab === 'quiz'" class="p-6 md:p-8">
           <div v-if="lecture.quiz">
            <h3 class="text-xl font-bold text-slate-900 mb-6">Проверочный тест</h3>
            <div class="prose prose-slate prose-lg max-w-none prose-headings:font-bold prose-a:text-primary-600 hover:prose-a:text-primary-500 prose-img:rounded-xl prose-li:marker:text-primary-500" v-html="renderMarkdown(lecture.quiz)"></div>
          </div>
          <div v-else class="text-center py-12 text-slate-500 italic">
            <svg xmlns="http://www.w3.org/2000/svg" class="h-12 w-12 mx-auto text-slate-300 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
            </svg>
            Тест формируется...
          </div>
        </div>

        <!-- Transcription Tab -->
        <div v-if="activeTab === 'transcription'" class="p-6 md:p-8">
          <div v-if="lecture.transcription" class="prose prose-slate max-w-none">
             <div class="whitespace-pre-wrap text-slate-700 leading-relaxed font-mono text-sm bg-slate-50 p-6 rounded-lg border border-slate-100">{{ lecture.transcription }}</div>
          </div>
           <div v-else class="text-center py-12 text-slate-500 italic">
            Транскрипция в процессе...
          </div>
        </div>

        <!-- Translation Tab -->
        <div v-if="activeTab === 'translation'" class="p-6 md:p-8">
          <div v-if="lecture.translation" class="prose prose-slate max-w-none">
            <div v-html="renderMarkdown(lecture.translation)"></div>
          </div>
          <div v-else class="text-center py-12 text-slate-500 italic">
            Перевод выполняется...
          </div>
        </div>

      </div>
    </div>
  </div>
</template>

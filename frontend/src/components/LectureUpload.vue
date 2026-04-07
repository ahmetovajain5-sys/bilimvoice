<script setup lang="ts">
import { ref } from 'vue'
import { useLectureStore } from '../stores/lectures.ts'

const store = useLectureStore()
const title = ref('')
const targetLanguage = ref('')
const file = ref<File | null>(null)
const isDragging = ref(false)
const uploadType = ref<'file' | 'url'>('file')
const videoUrl = ref('')

const languages = [
  { code: 'kk', name: 'Казахский' },
  { code: 'ru', name: 'Русский' },
  { code: 'en', name: 'Английский' }
]

const fileInput = ref<HTMLInputElement | null>(null)

const triggerFileInput = (event: MouseEvent) => {
  const target = event.target as HTMLElement
  if (target.tagName === 'INPUT' || target.tagName === 'BUTTON') return
  if (!file.value && fileInput.value) {
    fileInput.value.click()
  }
}

const handleFileChange = (event: Event) => {
  const target = event.target as HTMLInputElement
  const selectedFile = target.files?.[0]
  if (selectedFile) {
    file.value = selectedFile
  }
}

const handleDrop = (event: DragEvent) => {
  isDragging.value = false
  const droppedFile = event.dataTransfer?.files[0]
  if (droppedFile && (droppedFile.type.startsWith('audio/') || droppedFile.type.startsWith('video/'))) {
    file.value = droppedFile
  }
}

const removeFile = () => {
  file.value = null
  if (fileInput.value) {
    fileInput.value.value = ''
  }
}

const submitForm = async () => {
  if (!title.value) return
  if (uploadType.value === 'file' && !file.value) return
  if (uploadType.value === 'url' && !videoUrl.value) return

  const formData = new FormData()
  formData.append('title', title.value)
  if (targetLanguage.value) {
    formData.append('target_language', targetLanguage.value)
  }
  
  if (uploadType.value === 'file' && file.value) {
    formData.append('file', file.value)
  } else if (uploadType.value === 'url') {
    formData.append('video_url', videoUrl.value)
  }

  await store.uploadLecture(formData)
  
  // Reset form
  title.value = ''
  targetLanguage.value = ''
  file.value = null
  videoUrl.value = ''
  if (fileInput.value) {
    fileInput.value.value = ''
  }
}
</script>

<template>
  <div class="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden">
    <div class="p-6 sm:p-8">
      <h2 class="text-2xl font-bold text-slate-900 mb-6">Загрузить новую лекцию</h2>
      <form @submit.prevent="submitForm" class="space-y-6">
        <!-- Title Input -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-1">Название лекции</label>
          <input 
            v-model="title" 
            type="text" 
            class="block w-full rounded-lg border-slate-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm py-2.5 px-3 border"
            placeholder="Например: Введение в макроэкономику"
            required
          />
        </div>

        <!-- Language Select -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-1">Язык перевода (опционально)</label>
          <div class="relative">
            <select 
              v-model="targetLanguage"
              class="block w-full rounded-lg border-slate-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm py-2.5 px-3 border appearance-none"
            >
              <option value="">Не переводить (только транскрипция)</option>
              <option v-for="lang in languages" :key="lang.code" :value="lang.name">
                {{ lang.name }}
              </option>
            </select>
            <div class="pointer-events-none absolute inset-y-0 right-0 flex items-center px-2 text-slate-500">
              <svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
              </svg>
            </div>
          </div>
        </div>
        
        <!-- Upload Type Tabs -->
        <div class="border-b border-slate-200">
          <nav class="-mb-px flex space-x-8" aria-label="Tabs">
            <a 
              href="#" 
              @click.prevent="uploadType = 'file'"
              :class="[uploadType === 'file' ? 'border-primary-500 text-primary-600' : 'border-transparent text-slate-500 hover:text-slate-700 hover:border-slate-300', 'whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm transition-colors']"
            >
              Загрузить файл
            </a>
            <a 
              href="#" 
              @click.prevent="uploadType = 'url'"
              :class="[uploadType === 'url' ? 'border-primary-500 text-primary-600' : 'border-transparent text-slate-500 hover:text-slate-700 hover:border-slate-300', 'whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm transition-colors']"
            >
              Ссылка на видео
            </a>
          </nav>
        </div>

        <!-- Drag & Drop File Upload -->
        <div v-if="uploadType === 'file'">
          <label class="block text-sm font-medium text-slate-700 mb-1">Файл записи (Audio/Video)</label>
          <div 
            @dragover.prevent="isDragging = true"
            @dragleave.prevent="isDragging = false"
            @drop.prevent="handleDrop"
            @click="triggerFileInput"
            class="mt-1 flex justify-center px-6 pt-5 pb-6 border-2 border-dashed rounded-xl transition-colors duration-200 cursor-pointer"
            :class="[isDragging ? 'border-primary-500 bg-primary-50' : 'border-slate-300 hover:border-primary-400 hover:bg-slate-50']"
          >
            <div class="space-y-1 text-center">
              <div v-if="!file">
                <svg class="mx-auto h-12 w-12 text-slate-400" stroke="currentColor" fill="none" viewBox="0 0 48 48" aria-hidden="true">
                  <path d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
                <div class="flex text-sm text-slate-600 justify-center">
                  <label for="file-upload" class="relative cursor-pointer bg-transparent rounded-md font-medium text-primary-600 hover:text-primary-500 focus-within:outline-none focus-within:ring-2 focus-within:ring-offset-2 focus-within:ring-primary-500" @click.stop>
                    <span>Загрузить файл</span>
                    <input id="file-upload" ref="fileInput" name="file-upload" type="file" class="sr-only" @change="handleFileChange" accept="audio/*,video/*" required />
                  </label>
                  <p class="pl-1">или перетащите сюда</p>
                </div>
                <p class="text-xs text-slate-500">
                  MP3, MP4, WAV до 500MB
                </p>
              </div>
              
              <div v-else class="flex flex-col items-center">
                <div class="bg-primary-100 p-3 rounded-full mb-3">
                  <svg xmlns="http://www.w3.org/2000/svg" class="h-8 w-8 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3" />
                  </svg>
                </div>
                <p class="text-sm font-medium text-slate-900">{{ file.name }}</p>
                <p class="text-xs text-slate-500 mt-1">{{ (file.size / 1024 / 1024).toFixed(2) }} MB</p>
                <button @click.prevent.stop="removeFile" class="mt-3 text-xs font-medium text-red-600 hover:text-red-500">
                  Удалить
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- URL Input -->
        <div v-else>
          <label class="block text-sm font-medium text-slate-700 mb-1">Ссылка на видео (YouTube, Direct Link)</label>
          <input 
            v-model="videoUrl" 
            type="url" 
            class="block w-full rounded-lg border-slate-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm py-2.5 px-3 border"
            placeholder="https://www.youtube.com/watch?v=..."
            required
          />
          <p class="mt-2 text-xs text-slate-500">
            Поддерживаются ссылки на YouTube и прямые ссылки на видеофайлы.
          </p>
        </div>

        <div class="pt-2">
          <button 
            type="submit" 
            :disabled="store.uploading || (uploadType === 'file' && !file) || (uploadType === 'url' && !videoUrl)"
            class="w-full flex justify-center py-3 px-4 border border-transparent rounded-lg shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            <svg v-if="store.uploading" class="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            {{ store.uploading ? 'Обработка...' : 'Начать обработку' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

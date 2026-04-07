<script setup lang="ts">
import { computed } from 'vue'
import type { Lecture } from '../types/lecture'

const props = defineProps<{
  lecture: Lecture
}>()

const emit = defineEmits<{
  (e: 'delete', id: number): void
}>()

const statusConfig = {
  pending: { color: 'bg-yellow-100 text-yellow-800', label: 'В очереди' },
  processing: { color: 'bg-blue-100 text-blue-800', label: 'Обработка' },
  completed: { color: 'bg-green-100 text-green-800', label: 'Готово' },
  error: { color: 'bg-red-100 text-red-800', label: 'Ошибка' }
}

const currentStatus = computed(() => {
  return statusConfig[props.lecture.status] || { color: 'bg-gray-100 text-gray-800', label: props.lecture.status }
})

const formattedDate = computed(() => {
  if (!props.lecture.created_at) return ''
  return new Date(props.lecture.created_at).toLocaleDateString('ru-RU', {
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit'
  })
})
</script>

<template>
  <article 
    class="group flex flex-col bg-white rounded-xl shadow-sm border border-slate-200 hover:shadow-md transition-all duration-300 overflow-hidden focus-within:ring-2 focus-within:ring-primary-500 focus-within:ring-offset-2"
    aria-labelledby="lecture-title"
  >
    <div class="p-6 flex-grow">
      <div class="flex justify-between items-start mb-4">
        <span 
          class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium"
          :class="currentStatus.color"
          role="status"
        >
          {{ currentStatus.label }}
        </span>
        <time :datetime="lecture.created_at" class="text-xs text-slate-400">
          {{ formattedDate }}
        </time>
      </div>
      
      <h3 id="lecture-title" class="text-lg font-semibold text-slate-900 mb-2 line-clamp-2 group-hover:text-primary-600 transition-colors">
        {{ lecture.title }}
      </h3>
      
      <p v-if="lecture.summary" class="text-sm text-slate-500 line-clamp-3 mb-4">
        {{ lecture.summary }}
      </p>
      <p v-else class="text-sm text-slate-400 italic mb-4">
        Краткое содержание пока недоступно...
      </p>
    </div>
    
    <div class="px-6 py-4 bg-slate-50 border-t border-slate-100 flex justify-between items-center gap-2">
      <router-link 
        :to="{ name: 'lecture-detail', params: { id: lecture.id } }"
        class="flex-1 flex items-center justify-center text-sm font-medium text-primary-600 hover:text-primary-700 transition-colors py-2 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-1"
        aria-label="Открыть лекцию"
      >
        Открыть
        <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4 ml-1 transform group-hover:translate-x-1 transition-transform" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
        </svg>
      </router-link>
      
      <button 
        @click="emit('delete', lecture.id)"
        class="p-2 text-slate-400 hover:text-red-600 transition-colors rounded-lg hover:bg-red-50 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-1"
        title="Удалить лекцию"
        aria-label="Удалить лекцию"
      >
        <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
        </svg>
      </button>
    </div>
  </article>
</template>

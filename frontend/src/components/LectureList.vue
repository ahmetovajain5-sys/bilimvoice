<script setup lang="ts">
import { onMounted, onUnmounted, computed, watch } from 'vue'
import { useLectureStore } from '../stores/lectures.ts'
import LectureCard from './LectureCard.vue'

const store = useLectureStore()
let intervalId: ReturnType<typeof setInterval> | null = null

const startPolling = () => {
  if (intervalId) return
  intervalId = setInterval(() => {
    store.fetchLectures(true)
  }, 5000)
}

const stopPolling = () => {
  if (intervalId) {
    clearInterval(intervalId)
    intervalId = null
  }
}

const hasInProgress = computed(() => {
  return store.lectures.some(l => l.status === 'pending' || l.status === 'processing')
})

watch(hasInProgress, (newValue) => {
  if (newValue) {
    startPolling()
  } else {
    stopPolling()
  }
})

onMounted(async () => {
  await store.fetchLectures()
  if (hasInProgress.value) {
    startPolling()
  }
})

onUnmounted(() => {
  stopPolling()
})

const deleteLecture = async (id: number) => {
  if (confirm('Вы уверены, что хотите удалить эту лекцию?')) {
    await store.deleteLecture(id)
  }
}
</script>

<template>
  <div class="mt-8">
    <h2 class="text-xl font-bold text-slate-900 mb-6 flex items-center gap-2">
      <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
      </svg>
      Ваши лекции
    </h2>
    
    <div v-if="store.loading && !store.lectures.length" class="text-center py-12">
        <div class="inline-block animate-spin rounded-full h-8 w-8 border-4 border-primary-500 border-t-transparent"></div>
        <p class="mt-2 text-slate-500">Загрузка списка...</p>
    </div>
    
    <div v-else-if="store.lectures.length === 0" class="text-center py-16 bg-white rounded-2xl border border-slate-200 border-dashed">
      <svg xmlns="http://www.w3.org/2000/svg" class="mx-auto h-12 w-12 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
      </svg>
      <h3 class="mt-2 text-sm font-medium text-slate-900">Нет лекций</h3>
      <p class="mt-1 text-sm text-slate-500">Загрузите свою первую лекцию, чтобы начать.</p>
    </div>

    <div v-else class="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
      <LectureCard 
        v-for="lecture in store.lectures" 
        :key="lecture.id" 
        :lecture="lecture"
        @delete="deleteLecture"
      />
    </div>
  </div>
</template>

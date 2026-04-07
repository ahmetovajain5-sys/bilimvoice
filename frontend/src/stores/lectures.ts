import { defineStore } from 'pinia'
import axios from 'axios'
import type { Lecture } from '../types/lecture'

export const useLectureStore = defineStore('lectures', {
  state: () => ({
    lectures: [] as Lecture[],
    currentLecture: null as Lecture | null,
    loading: false,
    error: null as string | null,
    uploading: false
  }),
  actions: {
    async fetchLectures(background = false) {
      if (!background) this.loading = true
      try {
        const response = await axios.get<Lecture[]>('/api/v1/lectures/')
        this.lectures = response.data
      } catch (error: any) {
        this.error = error.message || 'Failed to fetch lectures'
      } finally {
        if (!background) this.loading = false
      }
    },
    async uploadLecture(formData: FormData) {
      this.uploading = true
      try {
        const response = await axios.post<Lecture>('/api/v1/lectures/', formData, {
          headers: {
            'Content-Type': 'multipart/form-data'
          }
        })
        this.lectures.push(response.data)
        return response.data
      } catch (error: any) {
        this.error = error.message || 'Failed to upload lecture'
        throw error
      } finally {
        this.uploading = false
      }
    },
    async fetchLectureById(id: number | string, background = false) {
        if (!background) this.loading = true
        try {
            const response = await axios.get<Lecture>(`/api/v1/lectures/${id}`)
            this.currentLecture = response.data
        } catch (error: any) {
            this.error = error.message || 'Failed to fetch lecture'
        } finally {
            if (!background) this.loading = false
        }
    },
    async deleteLecture(id: number) {
      try {
        await axios.delete(`/api/v1/lectures/${id}`)
        this.lectures = this.lectures.filter(l => l.id !== id)
        if (this.currentLecture && this.currentLecture.id === id) {
          this.currentLecture = null
        }
      } catch (error: any) {
        this.error = error.message || 'Failed to delete lecture'
        throw error
      }
    }
  }
})

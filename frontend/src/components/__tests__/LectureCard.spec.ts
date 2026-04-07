import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import LectureCard from '../LectureCard.vue'

describe('LectureCard', () => {
  const baseLecture = {
    id: 1,
    title: 'Test Lecture',
    status: 'completed' as const,
    created_at: '2023-01-01T12:00:00Z',
    summary: 'Test summary'
  }

  it('renders properly', () => {
    const wrapper = mount(LectureCard, {
      props: { lecture: baseLecture },
      global: {
        stubs: {
          RouterLink: {
            template: '<a><slot /></a>',
            props: ['to']
          }
        }
      }
    })
    
    expect(wrapper.text()).toContain('Test Lecture')
    expect(wrapper.text()).toContain('Test summary')
    expect(wrapper.text()).toContain('Готово') // Status label for completed
  })

  it('renders correct status color', () => {
    const wrapper = mount(LectureCard, {
      props: { lecture: { ...baseLecture, status: 'processing' } },
      global: { stubs: ['RouterLink'] }
    })
    
    const statusBadge = wrapper.find('[role="status"]')
    expect(statusBadge.classes()).toContain('bg-blue-100')
    expect(statusBadge.text()).toContain('Обработка')
  })

  it('emits delete event', async () => {
    const wrapper = mount(LectureCard, {
      props: { lecture: baseLecture },
      global: { stubs: ['RouterLink'] }
    })
    
    await wrapper.find('button[title="Удалить лекцию"]').trigger('click')
    
    expect(wrapper.emitted('delete')).toBeTruthy()
    expect(wrapper.emitted('delete')![0]).toEqual([1])
  })

  it('formats date correctly', () => {
    const wrapper = mount(LectureCard, {
      props: { lecture: baseLecture },
      global: { stubs: ['RouterLink'] }
    })
    
    // Check for formatted date presence (locale dependent, but we can check parts)
    expect(wrapper.text()).toMatch(/1 января|01 января/) 
  })
})

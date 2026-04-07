import type { Meta, StoryObj } from '@storybook/vue3'
import LectureCard from './LectureCard.vue'

const meta: Meta<typeof LectureCard> = {
  title: 'Components/LectureCard',
  component: LectureCard,
  tags: ['autodocs'],
  argTypes: {
    onDelete: { action: 'delete' },
  },
  parameters: {
    backgrounds: {
      default: 'light',
    },
  },
}

export default meta

type Story = StoryObj<typeof LectureCard>

const baseLecture = {
  id: 1,
  title: 'Введение в квантовую механику',
  created_at: new Date().toISOString(),
  status: 'completed' as const,
  summary: 'Эта лекция охватывает основные принципы квантовой механики, включая дуализм волна-частица, принцип неопределенности и уравнение Шредингера.'
}

export const Completed: Story = {
  args: {
    lecture: baseLecture
  }
}

export const Processing: Story = {
  args: {
    lecture: {
      ...baseLecture,
      status: 'processing',
      title: 'Обработка данных с БАК',
      summary: 'Анализ последних данных столкновений...'
    }
  }
}

export const Pending: Story = {
  args: {
    lecture: {
      ...baseLecture,
      status: 'pending',
      title: 'Ожидание очереди',
      summary: undefined
    }
  }
}

export const Error: Story = {
  args: {
    lecture: {
      ...baseLecture,
      status: 'error',
      title: 'Ошибка загрузки',
      summary: 'Не удалось обработать файл.'
    }
  }
}

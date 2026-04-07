import type { Preview } from '@storybook/vue3'
import { setup } from '@storybook/vue3'
import '../src/style.css' // Import Tailwind styles

setup((app) => {
  // Mock router-link to avoid errors in stories
  app.component('router-link', {
    props: ['to'],
    template: '<a href="#" @click.prevent><slot /></a>',
  })
})

const preview: Preview = {
  parameters: {
    controls: {
      matchers: {
        color: /(background|color)$/i,
        date: /Date$/i,
      },
    },
  },
}

export default preview

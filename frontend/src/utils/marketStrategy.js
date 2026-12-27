import DOMPurify from 'dompurify'
import { marked } from 'marked'

marked.setOptions({
  gfm: true,
  breaks: false,
})

export function renderStrategyMarkdown(markdown) {
  return DOMPurify.sanitize(marked.parse(markdown))
}

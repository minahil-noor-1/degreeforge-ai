import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

/**
 * Renders *untrusted* assistant/source Markdown as text + safe markup.
 * Raw HTML is NOT enabled, and react-markdown's default URL filtering remains.
 */
export default function MarkdownText({ text, compact = false }: { text: string; compact?: boolean }) {
  return <div className={`markdown-view ${compact ? 'markdown-compact' : ''}`}>
    <Markdown remarkPlugins={[remarkGfm]} skipHtml disallowedElements={['img']} unwrapDisallowed>{text}</Markdown>
  </div>
}

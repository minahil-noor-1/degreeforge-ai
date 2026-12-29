import type { ReactNode } from 'react'
import { ArrowUpRight, Sparkles } from 'lucide-react'

export function Eyebrow({ children }: { children: ReactNode }) {
  return <div className="eyebrow"><span className="eyebrow-line"/>{children}</div>
}
export function PageHeading({ kicker, title, subtitle, action }: { kicker: string; title: ReactNode; subtitle: string; action?: ReactNode }) {
  return <div className="page-heading"><div><Eyebrow>{kicker}</Eyebrow><h1>{title}</h1><p>{subtitle}</p></div>{action}</div>
}
export function SectionHeading({ title, eyebrow, action }: { title: string; eyebrow?: string; action?: ReactNode }) {
  return <div className="section-heading"><div>{eyebrow && <small>{eyebrow}</small>}<h2>{title}</h2></div>{action}</div>
}
export function PreviewTag({ children = 'Illustrative demo' }: { children?: ReactNode }) {
  return <span className="preview-tag"><Sparkles size={12}/>{children}</span>
}
export function TextArrow({ children, onClick }: { children: ReactNode; onClick: () => void }) {
  return <button className="text-arrow" onClick={onClick}>{children}<ArrowUpRight size={15}/></button>
}

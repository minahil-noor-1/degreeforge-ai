import { BrainCircuit, ChartNoAxesCombined, ChevronRight, Compass, LayoutDashboard, X } from 'lucide-react'
import type { PageId } from '../types'

type MainPage = 'overview' | 'studio' | 'insights'
const items: { id: MainPage; label: string; icon: typeof LayoutDashboard }[] = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'studio', label: 'Planning Studio', icon: Compass },
  { id: 'insights', label: 'Insights & Reports', icon: ChartNoAxesCombined },
]
interface Props {
  active: PageId
  onNavigate: (page: PageId) => void
  open: boolean
  onClose: () => void
}
export default function Sidebar({ active, onNavigate, open, onClose }: Props) {
  const go = (page: PageId) => { onNavigate(page); onClose() }
  const mainActive: MainPage = active === 'overview' || active === 'studio' || active === 'insights' ? active : 'overview'
  return <>
    {open && <button className="mobile-overlay" aria-label="Close navigation" onClick={onClose} />}
    <aside className={`sidebar sidebar-v8 ${open ? 'sidebar-open' : ''}`}>
      <div className="brand-line">
        <div className="brand-mark"><BrainCircuit size={24} strokeWidth={1.8}/></div>
        <div className="brand-copy"><span className="brand-title">DegreeForge<span className="brand-ai">AI</span></span><small>Academic Intelligence</small></div>
        <button className="sidebar-x" onClick={onClose} aria-label="Close navigation"><X size={19}/></button>
      </div>
      <div className="nav-label">YOUR WORKSPACE</div>
      <nav className="navigation" aria-label="Primary navigation">
        {items.map(({id,label,icon:Icon}) => <button key={id} type="button" onClick={()=>go(id)} className={`nav-item v8-nav-item ${mainActive===id && (active === id || active === 'planner' || active === 'dependencies') ? 'nav-active' : ''}`} aria-current={active===id?'page':undefined}>
          <Icon size={19} strokeWidth={1.8}/><span className="v8-nav-copy"><strong>{label}</strong></span><ChevronRight className="v8-nav-arrow" size={15}/>
        </button>)}
      </nav>
      <div className="sidebar-spacer" />
      <div className="v8-sidebar-foot">Local data · No sign-in required</div>
    </aside>
  </>
}

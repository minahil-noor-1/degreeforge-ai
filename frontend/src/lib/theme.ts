/** Local-only appearance preference. No server, account, or tracking required. */
export type ThemePreference = 'light' | 'dark' | 'system'
export type ResolvedTheme = 'light' | 'dark'
export const THEME_STORAGE_KEY = 'degreeforge_theme'
export const THEME_OPTIONS: {value:ThemePreference;label:string;description:string}[] = [
  {value:'light',label:'Light',description:'Bright surfaces and dark text'},
  {value:'dark',label:'Dark',description:'Low-glare dark workspace'},
  {value:'system',label:'System',description:'Follow the device setting'},
]
export function readThemePreference(): ThemePreference {
  try {
    const stored=window.localStorage.getItem(THEME_STORAGE_KEY)
    return stored==='light'||stored==='dark'||stored==='system'?stored:'dark'
  } catch { return 'dark' }
}
export function systemTheme(): ResolvedTheme {
  return window.matchMedia?.('(prefers-color-scheme: light)').matches?'light':'dark'
}
export function resolveTheme(preference:ThemePreference):ResolvedTheme {
  return preference==='system'?systemTheme():preference
}
export function applyTheme(theme:ResolvedTheme){
  document.documentElement.dataset.theme=theme
  document.documentElement.style.colorScheme=theme
  const meta=document.querySelector<HTMLMetaElement>('meta[name="theme-color"]')
  if(meta)meta.content=theme==='dark'?'#080d19':'#f4f7fc'
}

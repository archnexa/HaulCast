import { useEffect, useRef, useState } from 'react'
import { ACCENTS, type useAppearance } from '../lib/appearance'
import Icon from './Icon'

export default function Appearance({ theme, accent, selectTheme, selectAccent }: ReturnType<typeof useAppearance>) {
  const [isOpen, setOpen] = useState(false)
  const menu = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!isOpen) return
    function onPointerDown(event: PointerEvent) {
      if (event.target instanceof Node && !menu.current?.contains(event.target)) setOpen(false)
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== 'Escape') return
      setOpen(false)
      trigger.current?.focus()
    }
    document.addEventListener('pointerdown', onPointerDown)
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('pointerdown', onPointerDown)
      document.removeEventListener('keydown', onKeyDown)
    }
  }, [isOpen])

  return (
    <div className="appearance">
      <div className="theme-group" role="group" aria-label="Color theme">
        <button type="button" className="theme-button" aria-label="Light theme" title="Light theme"
          aria-pressed={theme === 'light'} onClick={() => selectTheme('light')}>
          <Icon name="sun" size={17} />
        </button>
        <button type="button" className="theme-button" aria-label="Dark theme" title="Dark theme"
          aria-pressed={theme === 'dark'} onClick={() => selectTheme('dark')}>
          <Icon name="moon" size={17} />
        </button>
      </div>
      <div className="accent-menu" ref={menu}>
        <button type="button" className="secondary-button accent-trigger" ref={trigger}
          aria-expanded={isOpen} aria-controls="accent-options" aria-label="Accent color" title="Accent color"
          onClick={() => setOpen(!isOpen)}>
          <Icon name="palette" size={17} />
          <span>Accent</span>
          <Icon name="chevron" size={14} className="accent-chevron" />
        </button>
        <div className="accent-popover" id="accent-options" role="group" aria-label="Accent palette" hidden={!isOpen}>
          <p>Accent color</p>
          {ACCENTS.map(({ value, label }) => (
            <button key={value} className="accent-option" type="button" aria-pressed={accent === value}
              onClick={() => selectAccent(value)}>
              <span className="accent-swatch" data-swatch={value} />
              {label}
              {accent === value && <Icon className="accent-check" name="check" size={16} />}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

// Adaptado de "AI Input with Suggestions" (kokonutd, 21st.dev #849): las sugerencias envían la
// pregunta directamente, se respeta el máximo de 500 caracteres de la API y hay estado deshabilitado.
import { CornerRightDown, type LucideIcon } from 'lucide-react'
import { useState } from 'react'
import { useAutoResizeTextarea } from '@/components/hooks/use-auto-resize-textarea'
import { Textarea } from '@/components/ui/textarea'

interface Props {
  placeholder: string
  actions: { text: string; icon: LucideIcon }[]
  onSubmit: (text: string) => void
  disabled?: boolean
}

export function AIInputWithSuggestions({ placeholder, actions, onSubmit, disabled }: Props) {
  const [value, setValue] = useState('')
  const { textareaRef, adjustHeight } = useAutoResizeTextarea({ minHeight: 64, maxHeight: 200 })

  const submit = () => {
    if (disabled || !value.trim()) return
    onSubmit(value)
    setValue('')
    adjustHeight(true)
  }

  return (
    <div className="w-full py-4">
      <div className="relative rounded-2xl border border-white/10 bg-white/[0.03] focus-within:border-white/30">
        <Textarea
          ref={textareaRef}
          aria-label="Pregunta"
          placeholder={placeholder}
          maxLength={500}
          className="min-h-16 w-full resize-none border-none bg-transparent pr-12 focus-visible:ring-0 focus-visible:ring-offset-0"
          value={value}
          onChange={(e) => {
            setValue(e.target.value)
            adjustHeight()
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              submit()
            }
          }}
        />
        <button
          type="button"
          aria-label="Preguntar"
          onClick={submit}
          disabled={disabled || !value.trim()}
          className="absolute top-3 right-3 disabled:opacity-30"
        >
          <CornerRightDown className="size-4" />
        </button>
      </div>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {actions.map(({ text, icon: Icon }) => (
          <button
            type="button"
            key={text}
            disabled={disabled}
            onClick={() => onSubmit(text)}
            className="flex items-center gap-1.5 rounded-full border border-white/10 px-3 py-1.5 text-left text-xs text-slate-300 hover:bg-white/5 disabled:opacity-50"
          >
            <Icon className="size-4 shrink-0 text-sky-300" />
            {text}
          </button>
        ))}
      </div>
    </div>
  )
}

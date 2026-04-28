import { useEffect, useState } from 'react'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { NumberInputProps } from '../types'

export function NumberInput({ id, props, formState }: WidgetProps<NumberInputProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)

  // Local string draft so intermediate edits like "1." don't get snapped to "1".
  // We sync from FormState when the canonical value changes externally
  // (e.g. dataModelUpdate from the LLM); local edits flow draft → FormState.
  const [draft, setDraft] = useState<string>(
    value === null || value === undefined ? '' : String(value),
  )

  useEffect(() => {
    const canonical = value === null || value === undefined ? '' : String(value)
    // Only overwrite the draft if it doesn't already represent the same number.
    // This avoids clobbering "1." while the user is typing.
    if (draft === '' && canonical === '') return
    if (Number(draft) === Number(canonical) && draft !== '') return
    if (draft === canonical) return
    setDraft(canonical)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value])

  return (
    <div className="space-y-1">
      <Label htmlFor={id}>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <Input
        id={id}
        type="number"
        value={draft}
        min={props.min}
        max={props.max}
        required={props.required}
        onChange={(e) => {
          const raw = e.target.value
          setDraft(raw)
          if (raw === '') {
            setValue(null)
            return
          }
          const num = Number(raw)
          if (Number.isFinite(num)) setValue(num)
          // If not finite (e.g. "1." or "-"), keep draft but don't push to FormState
        }}
        onBlur={() => {
          // Final commit: normalize the draft.
          if (draft === '') {
            setValue(null)
            return
          }
          const num = Number(draft)
          if (Number.isFinite(num)) {
            setValue(num)
            setDraft(String(num))  // canonicalize "1.0" → "1"
          } else {
            // Invalid input — reset draft to last canonical value.
            const canonical = value === null || value === undefined ? '' : String(value)
            setDraft(canonical)
          }
        }}
      />
    </div>
  )
}

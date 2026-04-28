import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { NumberInputProps } from '../types'

export function NumberInput({ id, props, formState }: WidgetProps<NumberInputProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)
  return (
    <div className="space-y-1">
      <Label htmlFor={id}>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <Input
        id={id}
        type="number"
        value={value === null || value === undefined ? '' : String(value)}
        min={props.min}
        max={props.max}
        required={props.required}
        onChange={(e) => {
          const raw = e.target.value
          if (raw === '') return setValue(null)
          const num = Number(raw)
          setValue(Number.isFinite(num) ? num : null)
        }}
      />
    </div>
  )
}

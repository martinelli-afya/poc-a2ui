import { Label } from '@/components/ui/label'
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { RadioGroupProps } from '../types'

export function RadioGroupField({ id, props, formState }: WidgetProps<RadioGroupProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)
  return (
    <div className="space-y-1">
      <Label>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <RadioGroup
        value={(value as string | null | undefined) ?? ''}
        onValueChange={(v: string) => setValue(v)}
      >
        {props.options.map(opt => (
          <div key={opt.value} className="flex items-center space-x-2">
            <RadioGroupItem id={`${id}-${opt.value}`} value={opt.value} />
            <Label htmlFor={`${id}-${opt.value}`} className="font-normal">{opt.label}</Label>
          </div>
        ))}
      </RadioGroup>
    </div>
  )
}

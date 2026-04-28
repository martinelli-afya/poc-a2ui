import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { SelectProps } from '../types'

export function SelectField({ id, props, formState }: WidgetProps<SelectProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)
  return (
    <div className="space-y-1">
      <Label htmlFor={id}>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <Select
        value={(value as string) ?? null}
        onValueChange={(v: string | null) => setValue(v)}
      >
        <SelectTrigger id={id}>
          <SelectValue placeholder="Selecione..." />
        </SelectTrigger>
        <SelectContent>
          {props.options.map(opt => (
            <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  )
}

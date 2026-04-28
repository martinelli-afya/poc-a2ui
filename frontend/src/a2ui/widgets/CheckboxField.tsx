import { Checkbox } from '@/components/ui/checkbox'
import { Label } from '@/components/ui/label'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { CheckboxProps } from '../types'

export function CheckboxField({ id, props, formState }: WidgetProps<CheckboxProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)

  if (!props.options) {
    // single boolean checkbox
    return (
      <div className="flex items-center space-x-2">
        <Checkbox
          id={id}
          checked={value === true}
          onCheckedChange={(c) => setValue(c === true)}
        />
        <Label htmlFor={id}>
          {props.label}
          {props.required && <span className="text-red-600"> *</span>}
        </Label>
      </div>
    )
  }

  // multi-select
  const selected: string[] = Array.isArray(value) ? (value as string[]) : []
  const toggle = (v: string) => {
    if (selected.includes(v)) setValue(selected.filter(x => x !== v))
    else setValue([...selected, v])
  }

  return (
    <div className="space-y-1">
      <Label>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <div className="space-y-2">
        {props.options.map(opt => (
          <div key={opt.value} className="flex items-center space-x-2">
            <Checkbox
              id={`${id}-${opt.value}`}
              checked={selected.includes(opt.value)}
              onCheckedChange={() => toggle(opt.value)}
            />
            <Label htmlFor={`${id}-${opt.value}`} className="font-normal">{opt.label}</Label>
          </div>
        ))}
      </div>
    </div>
  )
}

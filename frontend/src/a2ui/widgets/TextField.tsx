import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { TextFieldProps } from '../types'

export function TextField({ id, props, formState }: WidgetProps<TextFieldProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)
  const Comp = props.multiline ? Textarea : Input
  return (
    <div className="space-y-1">
      <Label htmlFor={id}>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <Comp
        id={id}
        value={(value as string) ?? ''}
        placeholder={props.placeholder}
        required={props.required}
        onChange={(e) => setValue(e.target.value)}
      />
    </div>
  )
}

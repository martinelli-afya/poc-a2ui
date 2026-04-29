/**
 * TypeScript types espelhando o schema Pydantic em
 * `backend/app/a2ui/schema.py`. Manter sincronizado.
 */

export const ALLOWED_COMPONENT_TYPES = [
  'Column',
  'Text',
  'TextField',
  'NumberInput',
  'Select',
  'RadioGroup',
  'Checkbox',
  'DateTimeInput',
  'Button',
  'Prescription',
] as const

export type ComponentType = (typeof ALLOWED_COMPONENT_TYPES)[number]

export type ValuePath = { path: string }
export type Option = { value: string; label: string }

export type ColumnProps = { children: string[] }
export type TextProps = { text: string; variant?: 'body' | 'heading' }
export type TextFieldProps = {
  label: string
  value: ValuePath
  multiline?: boolean
  required?: boolean
  placeholder?: string
}
export type NumberInputProps = {
  label: string
  value: ValuePath
  min?: number
  max?: number
  required?: boolean
}
export type SelectProps = {
  label: string
  value: ValuePath
  options: Option[]
  required?: boolean
}
export type RadioGroupProps = SelectProps
export type CheckboxProps = {
  label: string
  value: ValuePath
  options?: Option[]
  required?: boolean
}
export type DateTimeInputProps = {
  label: string
  value: ValuePath
  enable_date?: boolean
  enable_time?: boolean
}
export type ButtonProps = { child: string; action: { name: string } }

export type PrescriptionProps = {
  label?: string
  value: ValuePath
}

export type ComponentProps =
  | { Column: ColumnProps }
  | { Text: TextProps }
  | { TextField: TextFieldProps }
  | { NumberInput: NumberInputProps }
  | { Select: SelectProps }
  | { RadioGroup: RadioGroupProps }
  | { Checkbox: CheckboxProps }
  | { DateTimeInput: DateTimeInputProps }
  | { Button: ButtonProps }
  | { Prescription: PrescriptionProps }

export type Component = {
  id: string
  component: ComponentProps
}

export type SurfaceUpdate = { components: Component[] }
export type BeginRendering = { surfaceId: string; root: string }
export type DataModel = Record<string, unknown>

export type A2UIPayload = {
  a2ui_version: '0.8'
  surfaceId: string
  surfaceUpdate: SurfaceUpdate
  dataModelUpdate: DataModel
  beginRendering: BeginRendering
}

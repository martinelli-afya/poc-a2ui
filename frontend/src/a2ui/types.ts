/**
 * Types do envelope A2UI (estrutura do payload).
 *
 * A partir de Sprint 2 a constante `ALLOWED_COMPONENT_TYPES` foi
 * removida — a fonte de verdade é `catalog/v0_8/catalog.json`, lida
 * em runtime por `catalog_loader.ts`. A união `ComponentProps` também
 * sumiu; `Component.component` passa a ser `Record<string, unknown>`
 * genérico, e cada widget faz cast/parse do shape que espera (validação
 * real é no backend, antes do payload chegar ao renderer).
 */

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

// Componentes de domínio: types continuam declarados aqui pra autocomplete
// nos widgets que os consomem. Mas a *validação* deles vive no JSON Schema.
export type PrescriptionProps = {
  label?: string
  value: ValuePath
}

export type Component = {
  id: string
  component: Record<string, unknown>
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

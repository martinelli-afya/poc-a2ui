import type { Component } from './types'
import type { FormState } from './FormState'
import { ColumnLayout } from './widgets/ColumnLayout'
import { TextDisplay } from './widgets/TextDisplay'
import { TextField } from './widgets/TextField'
import { NumberInput } from './widgets/NumberInput'
import { SelectField } from './widgets/SelectField'
import { RadioGroupField } from './widgets/RadioGroupField'
import { CheckboxField } from './widgets/CheckboxField'
import { DateTimeField } from './widgets/DateTimeField'
import { ButtonAction } from './widgets/ButtonAction'
import { Prescription } from './widgets/Prescription'

export type WidgetProps<P = unknown> = {
  id: string
  props: P
  formState: FormState
  resolveChild: (id: string) => React.ReactNode
  onAction: (actionName: string) => void
}

export type WidgetComponent = React.ComponentType<WidgetProps<unknown>>

/**
 * Catálogo único: mapeia tipo de componente A2UI → componente React.
 *
 * Boundary de segurança: o renderer SÓ renderiza tipos presentes aqui.
 * Tipos desconhecidos viram placeholder vermelho (não quebram a UI).
 *
 * Manter em sincronia com `backend/app/a2ui/catalog.py` — ver ADR 0003.
 */
export const CATALOG: Record<string, WidgetComponent> = {
  Column: ColumnLayout as WidgetComponent,
  Text: TextDisplay as WidgetComponent,
  TextField: TextField as WidgetComponent,
  NumberInput: NumberInput as WidgetComponent,
  Select: SelectField as WidgetComponent,
  RadioGroup: RadioGroupField as WidgetComponent,
  Checkbox: CheckboxField as WidgetComponent,
  DateTimeInput: DateTimeField as WidgetComponent,
  Button: ButtonAction as WidgetComponent,
  Prescription: Prescription as WidgetComponent,
}

export function getWidget(component: Component): WidgetComponent | null {
  const type = Object.keys(component.component)[0]
  return (type !== undefined ? CATALOG[type] : undefined) ?? null
}

export function getComponentTypeName(component: Component): string {
  return Object.keys(component.component)[0] ?? 'unknown'
}

export function getComponentProps(component: Component): unknown {
  const type = Object.keys(component.component)[0]
  if (type === undefined) return undefined
  return (component.component as Record<string, unknown>)[type]
}

import type { WidgetProps } from '../catalog'
import type { TextProps } from '../types'

export function TextDisplay({ props }: WidgetProps<TextProps>) {
  if (props.variant === 'heading') {
    return <h2 className="text-lg font-semibold">{props.text}</h2>
  }
  return <p className="text-sm text-slate-700">{props.text}</p>
}

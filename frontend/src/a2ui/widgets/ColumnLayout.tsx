import type { WidgetProps } from '../catalog'
import type { ColumnProps } from '../types'

export function ColumnLayout({ props, resolveChild }: WidgetProps<ColumnProps>) {
  return (
    <div className="flex flex-col gap-3">
      {props.children.map(childId => (
        <div key={childId}>{resolveChild(childId)}</div>
      ))}
    </div>
  )
}

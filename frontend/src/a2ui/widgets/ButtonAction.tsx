import { Button } from '@/components/ui/button'
import type { WidgetProps } from '../catalog'
import type { ButtonProps as A2UIButtonProps } from '../types'

export function ButtonAction({ props, resolveChild, onAction }: WidgetProps<A2UIButtonProps>) {
  return (
    <Button onClick={() => onAction(props.action.name)}>
      {resolveChild(props.child)}
    </Button>
  )
}

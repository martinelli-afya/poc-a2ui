import { useMemo } from 'react'
import type { A2UIPayload, Component } from './types'
import { createFormState, type FormState } from './FormState'
import { CATALOG, getComponentTypeName, getComponentProps } from './catalog'

const MAX_DEPTH = 16

type Props = {
  payload: A2UIPayload
  onSubmit: (actionName: string, dataModel: Record<string, unknown>) => void
}

export function Renderer({ payload, onSubmit }: Props) {
  // Re-cria FormState apenas quando muda o surface (não a cada nova mensagem
  // do servidor com dataModelUpdate parcial). Garante que edições do médico
  // não sejam sobrescritas por updates incrementais do mesmo form.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const formState = useMemo(
    () => createFormState(payload.dataModelUpdate),
    [payload.surfaceId],
  )

  const componentsById = useMemo(() => {
    const map = new Map<string, Component>()
    for (const c of payload.surfaceUpdate.components) map.set(c.id, c)
    return map
  }, [payload.surfaceUpdate.components])

  const root = componentsById.get(payload.beginRendering.root)
  if (!root) {
    return <PlaceholderError text={`root '${payload.beginRendering.root}' not found`} />
  }

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <RenderNode
        id={payload.beginRendering.root}
        componentsById={componentsById}
        formState={formState}
        onAction={(name) => onSubmit(name, formState.snapshot())}
        depth={0}
      />
    </div>
  )
}

type NodeProps = {
  id: string
  componentsById: Map<string, Component>
  formState: FormState
  onAction: (name: string) => void
  depth: number
}

function RenderNode({ id, componentsById, formState, onAction, depth }: NodeProps) {
  if (depth > MAX_DEPTH) {
    return <PlaceholderError text={`max depth exceeded at ${id}`} />
  }
  const component = componentsById.get(id)
  if (!component) return <PlaceholderError text={`component '${id}' not found`} />

  const typeName = getComponentTypeName(component)
  const Widget = CATALOG[typeName]
  const props = getComponentProps(component)

  if (!Widget) {
    return (
      <div className="rounded border border-red-300 bg-red-50 px-2 py-1 text-xs text-red-800">
        [componente "{typeName}" não suportado nesta versão (id: {id})]
      </div>
    )
  }

  return (
    <Widget
      id={id}
      props={props}
      formState={formState}
      resolveChild={(childId) => (
        <RenderNode
          id={childId}
          componentsById={componentsById}
          formState={formState}
          onAction={onAction}
          depth={depth + 1}
        />
      )}
      onAction={onAction}
    />
  )
}

function PlaceholderError({ text }: { text: string }) {
  return (
    <div className="rounded border border-red-300 bg-red-50 px-2 py-1 text-xs text-red-800">
      [Renderer error: {text}]
    </div>
  )
}

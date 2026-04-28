import { useEffect, useState } from 'react'
import type { DataModel } from './types'

/**
 * State holder para os valores dos inputs de um surface A2UI.
 *
 * Por que não react-hook-form: a lógica é pequena (~50 linhas) e isolada
 * desse módulo. Adicionar uma lib externa para um form que vive segundos
 * é overkill no POC. Quando o catálogo crescer, reavaliar.
 */
export type FormState = {
  get: (path: string) => unknown
  set: (path: string, value: unknown) => void
  snapshot: () => DataModel
  subscribe: (listener: () => void) => () => void
  validateRequired: (paths: string[]) => string[] // returns missing paths
}

function pathToKey(path: string): string {
  // path is "/foo" → key is "foo". JSON pointer flat (POC restriction).
  if (!path.startsWith('/')) throw new Error(`invalid path: ${path}`)
  return path.slice(1)
}

function isMissing(value: unknown): boolean {
  if (value === null || value === undefined) return true
  if (typeof value === 'string' && value.trim() === '') return true
  if (Array.isArray(value) && value.length === 0) return true
  return false
}

export function createFormState(initial: DataModel): FormState {
  let data: DataModel = { ...initial }
  const listeners = new Set<() => void>()

  return {
    get: (path) => data[pathToKey(path)],
    set: (path, value) => {
      data = { ...data, [pathToKey(path)]: value }
      listeners.forEach(l => l())
    },
    snapshot: () => ({ ...data }),
    subscribe: (listener) => {
      listeners.add(listener)
      return () => { listeners.delete(listener) }
    },
    validateRequired: (paths) => paths.filter(p => isMissing(data[pathToKey(p)])),
  }
}

/**
 * Hook que re-renderiza quando o FormState muda.
 *
 * Por simplicidade, qualquer mudança no FormState dispara re-render em
 * todos os subscribers (não há filtro por path). Para um form com ~9
 * campos isso é negligível. Se o catálogo crescer e isso virar problema,
 * substituir por `useSyncExternalStore` com selector por path.
 */
export function useFormStateValue(formState: FormState, path: string): [unknown, (v: unknown) => void] {
  const [, force] = useState(0)
  useEffect(() => formState.subscribe(() => force(x => x + 1)), [formState])
  return [formState.get(path), (v) => formState.set(path, v)]
}

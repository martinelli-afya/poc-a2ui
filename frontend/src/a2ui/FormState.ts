import { useEffect, useState } from 'react'
import type { DataModel } from './types'

/**
 * State holder para os valores dos inputs de um surface A2UI.
 *
 * Por que não react-hook-form: a lógica é pequena e isolada desse módulo.
 * Adicionar uma lib externa para um form que vive segundos é overkill no
 * POC. Quando o catálogo crescer, reavaliar.
 *
 * Suporta paths JSON pointer multinível (ex.: "/prescription/medication")
 * para componentes de domínio que armazenam sub-objetos canônicos no
 * dataModel. Backward compatible com paths de 1 nível.
 */
export type FormState = {
  get: (path: string) => unknown
  set: (path: string, value: unknown) => void
  snapshot: () => DataModel
  subscribe: (listener: () => void) => () => void
  validateRequired: (paths: string[]) => string[]
}

function pathParts(path: string): string[] {
  if (!path.startsWith('/')) throw new Error(`invalid path: ${path}`)
  const trimmed = path.slice(1)
  if (trimmed === '') throw new Error(`invalid path: ${path}`)
  return trimmed.split('/')
}

function getByPath(data: DataModel, path: string): unknown {
  const parts = pathParts(path)
  let current: unknown = data
  for (const key of parts) {
    if (current === null || current === undefined) return undefined
    if (typeof current !== 'object') return undefined
    current = (current as Record<string, unknown>)[key]
  }
  return current
}

function setByPath(data: DataModel, path: string, value: unknown): DataModel {
  const parts = pathParts(path)
  if (parts.length === 1) {
    return { ...data, [parts[0]!]: value }
  }
  // Walk imutável criando objetos intermediários conforme necessário.
  // Se um nível intermediário não for um plain object (ex.: string, número,
  // array), ele é silenciosamente substituído por {}. A invariante de que
  // intermediários são objetos é mantida pelo backend (`_resolve_path` em
  // `schema.py` rejeita estruturas quebradas antes do payload chegar aqui).
  const root: DataModel = { ...data }
  let parent: Record<string, unknown> = root
  for (let i = 0; i < parts.length - 1; i++) {
    const key = parts[i]!
    const existing = parent[key]
    const next: Record<string, unknown> =
      existing && typeof existing === 'object' && !Array.isArray(existing)
        ? { ...(existing as Record<string, unknown>) }
        : {}
    parent[key] = next
    parent = next
  }
  parent[parts[parts.length - 1]!] = value
  return root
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
    get: (path) => getByPath(data, path),
    set: (path, value) => {
      data = setByPath(data, path, value)
      listeners.forEach((l) => l())
    },
    snapshot: () => ({ ...data }),
    subscribe: (listener) => {
      listeners.add(listener)
      return () => {
        listeners.delete(listener)
      }
    },
    validateRequired: (paths) => paths.filter((p) => isMissing(getByPath(data, p))),
  }
}

/**
 * Hook que re-renderiza quando o FormState muda.
 *
 * Qualquer mudança no FormState dispara re-render em todos os subscribers
 * (não há filtro por path). Para forms pequenos isso é negligível. Se
 * crescer, substituir por `useSyncExternalStore` com selector por path.
 */
export function useFormStateValue(
  formState: FormState,
  path: string,
): [unknown, (v: unknown) => void] {
  const [, force] = useState(0)
  useEffect(() => formState.subscribe(() => force((x) => x + 1)), [formState])
  return [formState.get(path), (v) => formState.set(path, v)]
}

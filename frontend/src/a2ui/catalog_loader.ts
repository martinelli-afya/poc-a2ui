/**
 * Loader do catálogo A2UI a partir de catalog/v0_8/catalog.json.
 *
 * Source of truth única — o backend (catalog_loader.py) lê o MESMO
 * arquivo. Drift entre back e front é impossível por construção.
 *
 * Vite resolve `@catalog/catalog.json` via alias configurado em
 * vite.config.ts e tsconfig.app.json.
 */
import catalog from '@catalog/catalog.json'

export { catalog }

export const A2UI_VERSION: string = catalog.version

export const ALLOWED_COMPONENT_TYPES: string[] = Object.keys(catalog.components)

export function getDomainComponents(): string[] {
  const components = catalog.components as Record<string, { data?: unknown }>
  return Object.keys(components).filter((name) => 'data' in components[name]!)
}

export function getEnum(componentName: string, field: string): string[] {
  const components = catalog.components as Record<string, any>
  const component = components[componentName]
  return component?.data?.properties?.[field]?.enum ?? []
}

export function getRequiredOnSubmit(componentName: string): string[] {
  const components = catalog.components as Record<string, any>
  return components[componentName]?.requiredOnSubmit ?? []
}

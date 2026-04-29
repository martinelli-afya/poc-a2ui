import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { PrescriptionProps } from '../types'

/**
 * Listas controladas espelhando backend/app/a2ui/components/prescription.py.
 * ADR 0003 documenta que catálogo backend↔frontend é sincronizado
 * manualmente; o mesmo se aplica a estas listas.
 */
export const PRESCRIPTION_FREQUENCIES = [
  '1x ao dia',
  '2x ao dia (12/12h)',
  '3x ao dia (8/8h)',
  '4x ao dia (6/6h)',
  'de 4 em 4 horas',
  'SOS (se necessário)',
  'dose única',
] as const

export const PRESCRIPTION_ROUTES = [
  'Oral',
  'Sublingual',
  'Endovenosa (IV)',
  'Intramuscular (IM)',
  'Subcutânea (SC)',
  'Tópica',
  'Inalatória',
  'Retal',
] as const

export const PRESCRIPTION_DOSE_UNITS = [
  'mg', 'g', 'mcg', 'ml', 'UI', 'gotas', 'comprimido(s)',
] as const

export const PRESCRIPTION_DURATION_UNITS = [
  'dias', 'semanas', 'meses', 'uso contínuo',
] as const

type Sub = {
  medication?: string
  dose?: number | null
  doseUnit?: string | null
  frequency?: string | null
  route?: string | null
  duration?: number | null
  durationUnit?: string | null
}

function isObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v)
}

export function Prescription({ id, props, formState }: WidgetProps<PrescriptionProps>) {
  const [raw, setRaw] = useFormStateValue(formState, props.value.path)
  const sub: Sub = isObject(raw) ? (raw as Sub) : {}
  const label = props.label ?? 'Prescrição médica'

  const updateKey = <K extends keyof Sub>(key: K, value: Sub[K]) => {
    setRaw({ ...sub, [key]: value })
  }

  return (
    <div className="rounded-md border border-slate-200 p-3 space-y-3">
      <h3 className="text-base font-medium">{label}</h3>

      <div className="space-y-1">
        <Label htmlFor={`${id}-medication`}>
          Medicamento<span className="text-red-600"> *</span>
        </Label>
        <Input
          id={`${id}-medication`}
          required
          value={sub.medication ?? ''}
          onChange={(e) => updateKey('medication', e.target.value)}
        />
      </div>

      <div className="flex gap-2">
        <div className="flex-1 space-y-1">
          <Label htmlFor={`${id}-dose`}>
            Dose<span className="text-red-600"> *</span>
          </Label>
          <Input
            id={`${id}-dose`}
            type="number"
            required
            value={sub.dose ?? ''}
            onChange={(e) => {
              const raw = e.target.value
              if (raw === '') {
                updateKey('dose', null)
                return
              }
              const n = Number(raw)
              if (Number.isFinite(n)) updateKey('dose', n)
            }}
          />
        </div>
        <div className="w-32 space-y-1">
          <Label htmlFor={`${id}-doseUnit`}>
            Unidade<span className="text-red-600"> *</span>
          </Label>
          <Select
            value={sub.doseUnit ?? undefined}
            onValueChange={(v) => updateKey('doseUnit', v)}
          >
            <SelectTrigger id={`${id}-doseUnit`}>
              <SelectValue placeholder="—" />
            </SelectTrigger>
            <SelectContent>
              {PRESCRIPTION_DOSE_UNITS.map((u) => (
                <SelectItem key={u} value={u}>{u}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="space-y-1">
        <Label htmlFor={`${id}-frequency`}>
          Frequência<span className="text-red-600"> *</span>
        </Label>
        <Select
          value={sub.frequency ?? undefined}
          onValueChange={(v) => updateKey('frequency', v)}
        >
          <SelectTrigger id={`${id}-frequency`}>
            <SelectValue placeholder="Selecione..." />
          </SelectTrigger>
          <SelectContent>
            {PRESCRIPTION_FREQUENCIES.map((f) => (
              <SelectItem key={f} value={f}>{f}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="space-y-1">
        <Label htmlFor={`${id}-route`}>
          Via<span className="text-red-600"> *</span>
        </Label>
        <Select
          value={sub.route ?? undefined}
          onValueChange={(v) => updateKey('route', v)}
        >
          <SelectTrigger id={`${id}-route`}>
            <SelectValue placeholder="Selecione..." />
          </SelectTrigger>
          <SelectContent>
            {PRESCRIPTION_ROUTES.map((r) => (
              <SelectItem key={r} value={r}>{r}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="flex gap-2">
        <div className="flex-1 space-y-1">
          <Label htmlFor={`${id}-duration`}>Duração (opcional)</Label>
          <Input
            id={`${id}-duration`}
            type="number"
            value={sub.duration ?? ''}
            onChange={(e) => {
              const raw = e.target.value
              if (raw === '') {
                updateKey('duration', null)
                return
              }
              const n = Number(raw)
              if (Number.isFinite(n)) updateKey('duration', n)
            }}
          />
        </div>
        <div className="w-32 space-y-1">
          <Label htmlFor={`${id}-durationUnit`}>Unidade</Label>
          <Select
            value={sub.durationUnit ?? undefined}
            onValueChange={(v) => updateKey('durationUnit', v)}
          >
            <SelectTrigger id={`${id}-durationUnit`}>
              <SelectValue placeholder="—" />
            </SelectTrigger>
            <SelectContent>
              {PRESCRIPTION_DURATION_UNITS.map((u) => (
                <SelectItem key={u} value={u}>{u}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>
    </div>
  )
}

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
import { getEnum, getRequiredOnSubmit } from '../catalog_loader'
import type { WidgetProps } from '../catalog'
import type { PrescriptionProps } from '../types'

/**
 * Listas controladas vêm do catálogo JSON em runtime — single source
 * of truth com o backend (que valida payloads contra os mesmos enums).
 */
const FREQUENCIES = getEnum('Prescription', 'frequency')
const ROUTES = getEnum('Prescription', 'route')
const DOSE_UNITS = getEnum('Prescription', 'doseUnit')
const DURATION_UNITS = getEnum('Prescription', 'durationUnit')
const REQUIRED_KEYS = new Set(getRequiredOnSubmit('Prescription'))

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

function RequiredMark({ field }: { field: string }) {
  return REQUIRED_KEYS.has(field) ? <span className="text-red-600"> *</span> : null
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
          Medicamento<RequiredMark field="medication" />
        </Label>
        <Input
          id={`${id}-medication`}
          required={REQUIRED_KEYS.has('medication')}
          value={sub.medication ?? ''}
          onChange={(e) => updateKey('medication', e.target.value)}
        />
      </div>

      <div className="flex gap-2">
        <div className="flex-1 space-y-1">
          <Label htmlFor={`${id}-dose`}>
            Dose<RequiredMark field="dose" />
          </Label>
          <Input
            id={`${id}-dose`}
            type="number"
            required={REQUIRED_KEYS.has('dose')}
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
            Unidade<RequiredMark field="doseUnit" />
          </Label>
          <Select
            value={sub.doseUnit ?? undefined}
            onValueChange={(v) => updateKey('doseUnit', v)}
          >
            <SelectTrigger id={`${id}-doseUnit`}>
              <SelectValue placeholder="—" />
            </SelectTrigger>
            <SelectContent>
              {DOSE_UNITS.map((u) => (
                <SelectItem key={u} value={u}>{u}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="space-y-1">
        <Label htmlFor={`${id}-frequency`}>
          Frequência<RequiredMark field="frequency" />
        </Label>
        <Select
          value={sub.frequency ?? undefined}
          onValueChange={(v) => updateKey('frequency', v)}
        >
          <SelectTrigger id={`${id}-frequency`}>
            <SelectValue placeholder="Selecione..." />
          </SelectTrigger>
          <SelectContent>
            {FREQUENCIES.map((f) => (
              <SelectItem key={f} value={f}>{f}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="space-y-1">
        <Label htmlFor={`${id}-route`}>
          Via<RequiredMark field="route" />
        </Label>
        <Select
          value={sub.route ?? undefined}
          onValueChange={(v) => updateKey('route', v)}
        >
          <SelectTrigger id={`${id}-route`}>
            <SelectValue placeholder="Selecione..." />
          </SelectTrigger>
          <SelectContent>
            {ROUTES.map((r) => (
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
              {DURATION_UNITS.map((u) => (
                <SelectItem key={u} value={u}>{u}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>
    </div>
  )
}

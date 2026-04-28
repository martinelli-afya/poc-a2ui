import { format, parseISO } from 'date-fns'
import { Calendar as CalendarIcon } from 'lucide-react'
import { Calendar } from '@/components/ui/calendar'
import { Label } from '@/components/ui/label'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { cn } from '@/lib/utils'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { DateTimeInputProps } from '../types'

export function DateTimeField({ id, props, formState }: WidgetProps<DateTimeInputProps>) {
  // POC v1: only the date picker is wired. `enable_date` and `enable_time`
  // are accepted for protocol parity but ignored at render time. Time-of-day
  // selection is a v2 follow-up if a form actually needs it.
  const [value, setValue] = useFormStateValue(formState, props.value.path)
  const date = value ? parseISO(value as string) : undefined

  return (
    <div className="space-y-1">
      <Label htmlFor={id}>{props.label}</Label>
      <Popover>
        <PopoverTrigger
          id={id}
          className={cn(
            'flex h-9 w-full items-center justify-start gap-2 rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm outline-none',
            !date && 'text-muted-foreground',
          )}
        >
          <CalendarIcon className="h-4 w-4 shrink-0" />
          {date ? format(date, 'yyyy-MM-dd') : 'Selecione uma data'}
        </PopoverTrigger>
        <PopoverContent className="w-auto p-0">
          <Calendar
            mode="single"
            selected={date}
            onSelect={(d) => setValue(d ? format(d, 'yyyy-MM-dd') : null)}
          />
        </PopoverContent>
      </Popover>
    </div>
  )
}

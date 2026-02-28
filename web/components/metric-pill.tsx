import { Badge } from "@/components/ui/badge"
import { cn } from "@/lib/utils"

interface MetricPillProps {
  label: string
  value: string | number
  variant?: "default" | "success" | "warning" | "destructive" | "secondary"
  className?: string
}

export function MetricPill({ label, value, variant = "secondary", className }: MetricPillProps) {
  return (
    <div className={cn("flex items-center gap-2", className)}>
      <span className="text-xs text-slate-600">{label}:</span>
      <Badge variant={variant}>{value}</Badge>
    </div>
  )
}





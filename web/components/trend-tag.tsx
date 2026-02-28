import { TrendingUp, TrendingDown, Minus } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { cn } from "@/lib/utils"

interface TrendTagProps {
  direction: "up" | "down" | "neutral"
  label?: string
  value?: string
  className?: string
}

export function TrendTag({ direction, label, value, className }: TrendTagProps) {
  const Icon = direction === "up" ? TrendingUp : direction === "down" ? TrendingDown : Minus
  const variant = direction === "up" ? "success" : direction === "down" ? "destructive" : "secondary"

  return (
    <Badge variant={variant} className={cn("gap-1", className)}>
      <Icon className="h-3 w-3" />
      {label && <span>{label}</span>}
      {value && <span className="font-bold">{value}</span>}
    </Badge>
  )
}





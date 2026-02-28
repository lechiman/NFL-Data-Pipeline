"use client"

import { LineChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { cn } from "@/lib/utils"

interface MiniChartProps {
  data: Array<{ name: string; value: number }>
  color?: string
  height?: number
  showAxes?: boolean
  className?: string
}

export function MiniChart({ 
  data, 
  color = "#3b82f6", 
  height = 60,
  showAxes = false,
  className 
}: MiniChartProps) {
  return (
    <div className={cn("w-full", className)}>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={data}>
          {showAxes && <XAxis dataKey="name" hide />}
          {showAxes && <YAxis hide />}
          <Tooltip
            contentStyle={{
              backgroundColor: "rgba(0, 0, 0, 0.8)",
              border: "none",
              borderRadius: "4px",
              color: "white",
              fontSize: "12px",
            }}
          />
          <Line
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={2}
            dot={false}
            animationDuration={300}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}





"use client"

import * as React from "react"
import { Info, HelpCircle } from "lucide-react"
import { cn } from "@/lib/utils"

interface TooltipProps {
  content: string
  children?: React.ReactNode
  position?: "top" | "bottom" | "left" | "right"
  icon?: "info" | "help"
  className?: string
}

export function Tooltip({ 
  content, 
  children, 
  position = "top",
  icon = "info",
  className 
}: TooltipProps) {
  const [isVisible, setIsVisible] = React.useState(false)

  const positionClasses = {
    top: "bottom-full left-1/2 -translate-x-1/2 mb-2",
    bottom: "top-full left-1/2 -translate-x-1/2 mt-2",
    left: "right-full top-1/2 -translate-y-1/2 mr-2",
    right: "left-full top-1/2 -translate-y-1/2 ml-2",
  }

  const arrowClasses = {
    top: "top-full left-1/2 -translate-x-1/2 border-t-slate-900 border-x-transparent border-b-transparent",
    bottom: "bottom-full left-1/2 -translate-x-1/2 border-b-slate-900 border-x-transparent border-t-transparent",
    left: "left-full top-1/2 -translate-y-1/2 border-l-slate-900 border-y-transparent border-r-transparent",
    right: "right-full top-1/2 -translate-y-1/2 border-r-slate-900 border-y-transparent border-l-transparent",
  }

  const IconComponent = icon === "help" ? HelpCircle : Info

  return (
    <div className={cn("relative inline-block", className)}>
      <div
        onMouseEnter={() => setIsVisible(true)}
        onMouseLeave={() => setIsVisible(false)}
        onFocus={() => setIsVisible(true)}
        onBlur={() => setIsVisible(false)}
        className="cursor-help"
        role="button"
        tabIndex={0}
        aria-label="More information"
      >
        {children || (
          <IconComponent className="h-4 w-4 text-slate-400 hover:text-slate-600" />
        )}
      </div>

      {isVisible && (
        <div
          className={cn(
            "absolute z-50 px-3 py-2 text-sm text-white bg-slate-900 rounded-md shadow-lg",
            "max-w-xs whitespace-normal",
            positionClasses[position]
          )}
          role="tooltip"
        >
          {content}
          <div
            className={cn(
              "absolute w-0 h-0 border-4",
              arrowClasses[position]
            )}
          />
        </div>
      )}
    </div>
  )
}

interface InfoTooltipProps {
  label: string
  info: string
  position?: "top" | "bottom" | "left" | "right"
}

export function InfoTooltip({ label, info, position = "top" }: InfoTooltipProps) {
  return (
    <div className="inline-flex items-center gap-1">
      <span className="text-sm font-medium text-slate-700">{label}</span>
      <Tooltip content={info} position={position} icon="info" />
    </div>
  )
}


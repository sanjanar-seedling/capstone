"use client"

import React from "react"

export default function Skeleton({ className = "", rows = 3 }: { className?: string; rows?: number }) {
  return (
    <div className={`space-y-2 ${className}`}>
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="skeleton h-4 rounded-md w-full" />
      ))}
    </div>
  )
}

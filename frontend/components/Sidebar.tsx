"use client"

import React, { useEffect, useState } from "react"
import {
  Mail,
  AlertTriangle,
  Briefcase,
  ShieldAlert,
  FileText,
  Settings,
  User,
  CheckCircle,
  Gmail,
} from "lucide-react"

type NavItem = {
  label: string
  key: string
  Icon: React.ComponentType<any>
}

const modes = [
  { key: "investor", label: "Investor Mode", description: "Fundraising, updates, deadlines" },
  { key: "customer", label: "Customer Mode", description: "Issues, outages, support" },
  { key: "sales", label: "Sales Mode", description: "Leads, demos, conversions" },
]

const nav: NavItem[] = [
  { label: "Inbox", key: "inbox", Icon: Mail },
  { label: "Urgent", key: "urgent", Icon: AlertTriangle },
  { label: "Opportunities", key: "opportunities", Icon: Briefcase },
  { label: "Risks", key: "risks", Icon: ShieldAlert },
  { label: "Founder Brief", key: "brief", Icon: FileText },
  { label: "Generate Outputs", key: "outputs", Icon: FileText },
]

export default function Sidebar({
  selected,
  onSelect,
  mode,
  onModeChange,
}: {
  selected: string
  onSelect: (s: string) => void
  mode: string
  onModeChange: (m: string) => void
}) {
  // Demo mode: default Gmail to connected so OAuth isn't required
  const [gmailConnected, setGmailConnected] = useState(true)
  const [isConnecting, setIsConnecting] = useState(false)

  useEffect(() => {
    // Check if Gmail is connected from localStorage
    const connected = localStorage.getItem("gmail_connected") === "true"
    setGmailConnected(connected || true) // demo mode: default to true

    // Check if returning from OAuth callback
    if (typeof window !== "undefined") {
      const params = new URLSearchParams(window.location.search)
      if (params.get("gmail_connected") === "true") {
        localStorage.setItem("gmail_connected", "true")
        setGmailConnected(true)
        setIsConnecting(false)
        // Clear the URL param
        window.history.replaceState({}, document.title, window.location.pathname)
      } else if (params.get("gmail_error")) {
        setIsConnecting(false)
        console.error("Gmail connection error:", params.get("gmail_error"))
      }
    }
  }, [])

  const handleConnectGmail = () => {
    setIsConnecting(true)
    // Redirect to OAuth login endpoint
    window.location.href = `${process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000/api"}/auth/google/login`
  }

  return (
    <div className="h-full flex flex-col justify-between">
      <div>
        <div className="mb-6">
          <h1 className="text-2xl font-semibold tracking-tight">Founder AI</h1>
        </div>

        <div className="mb-5 rounded-2xl border border-white/10 bg-white/5 p-3">
          <div className="text-xs font-semibold uppercase tracking-wide text-white/60">Workflow Mode</div>
          <div className="mt-3 space-y-2">
            {modes.map((item) => {
              const active = mode === item.key
              return (
                <button
                  key={item.key}
                  onClick={() => onModeChange(item.key)}
                  className={`w-full rounded-xl px-3 py-2 text-left transition ${active ? "bg-white text-slate-900" : "bg-transparent text-white hover:bg-white/10"}`}
                >
                  <div className="text-sm font-medium">{item.label}</div>
                  <div className={`text-xs ${active ? "text-slate-600" : "text-white/55"}`}>{item.description}</div>
                </button>
              )
            })}
          </div>
        </div>

        <nav className="space-y-2">
          {nav.map((item) => {
            const active = selected === item.key
            return (
              <button
                key={item.key}
                onClick={() => onSelect(item.key)}
                className={`w-full text-left flex items-center gap-3 px-3 py-2 rounded-lg transition-all duration-150 ease-in-out text-sm transform ${
                  active ? "bg-white/10 scale-[1.01] shadow-[0_1px_0_rgba(255,255,255,0.04)]" : "hover:bg-white/6 hover:translate-x-0.5"
                }`}
              >
                <item.Icon className="w-5 h-5 opacity-95" />
                <span className="truncate">{item.label}</span>
              </button>
            )
          })}
        </nav>
      </div>

      <div className="mt-6 pt-4 border-t border-white/6">
        <div className="space-y-3">
          {gmailConnected ? (
            <div className="flex items-center gap-2 px-3 py-2 rounded-md bg-green-500/10 border border-green-500/20">
              <CheckCircle className="w-5 h-5 text-green-400" />
              <span className="text-sm text-green-300">Gmail Connected</span>
            </div>
          ) : (
            <button
              onClick={handleConnectGmail}
              disabled={isConnecting}
              className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-md bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-sm text-white transition-colors"
            >
              <Mail className="w-4 h-4" />
              <span>{isConnecting ? "Connecting..." : "Connect Gmail"}</span>
            </button>
          )}

          <button
            onClick={() => onSelect("settings")}
            className="w-full text-left flex items-center gap-3 px-3 py-2 rounded-md hover:bg-white/6 text-sm"
          >
            <Settings className="w-5 h-5" />
            <span>Settings</span>
          </button>

          <div className="flex items-center gap-3 px-3 py-2 rounded-md hover:bg-white/6 cursor-default">
            <User className="w-7 h-7 rounded-full bg-white/6 p-1" />
            <div className="text-sm">
              <div className="font-medium">You</div>
              <div className="text-xs text-white/70">Founder</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

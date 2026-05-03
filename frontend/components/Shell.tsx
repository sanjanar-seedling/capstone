"use client"

import React, { useState } from "react"
import Sidebar from "./Sidebar"
import InboxView from "./InboxView"
import GenerateOutputsView from "./GenerateOutputsView"

export default function Shell({ children }: { children: React.ReactNode }) {
  const [selected, setSelected] = useState<string>("inbox")
  const [mode, setMode] = useState<string>("investor")

  const renderMain = () => {
    switch (selected) {
      case "inbox":
        return <InboxView mode={mode} />
      case "opportunities":
        return (
          <div>
            <h2 className="text-lg font-semibold mb-3">Opportunities</h2>
            <ul className="space-y-2">
              <li className="p-3 bg-white rounded shadow-sm">Deal: TechFund lead — next steps</li>
            </ul>
          </div>
        )
      case "risks":
        return (
          <div>
            <h2 className="text-lg font-semibold mb-3">Risks</h2>
            <ul className="space-y-2">
              <li className="p-3 bg-white rounded shadow-sm">Risk: Production outage impact</li>
            </ul>
          </div>
        )
      case "urgent":
        return (
          <div>
            <h2 className="text-lg font-semibold mb-3">Urgent</h2>
            <p className="p-3 bg-white rounded shadow-sm">Time-sensitive items needing immediate action</p>
          </div>
        )
      case "brief":
        return (
          <div>
            <h2 className="text-lg font-semibold mb-3">Founder Brief</h2>
            <p className="p-3 bg-white rounded shadow-sm">Top highlights for the founder.</p>
          </div>
        )
      case "outputs":
        return <GenerateOutputsView />
      case "settings":
        return (
          <div>
            <h2 className="text-lg font-semibold mb-3">Settings</h2>
            <p className="p-3 bg-white rounded shadow-sm">User & app settings</p>
          </div>
        )
      default:
        return <div>{children}</div>
    }
  }

  return (
    <div className="h-screen flex flex-col md:flex-row">
      <aside className="w-full md:w-[260px] flex-shrink-0 bg-[#0f172a] text-white p-4">
        <div className="max-w-[240px] mx-auto md:mx-0 h-full">
          <Sidebar selected={selected} onSelect={setSelected} mode={mode} onModeChange={setMode} />
        </div>
      </aside>

      <main className="flex-1 bg-[#f8fafc] p-6 overflow-auto">
        <div className="max-w-[1100px] mx-auto">
          <div key={selected} className="fade opacity-100">
            {renderMain()}
          </div>
        </div>
      </main>

      <aside className="w-full md:w-[320px] flex-shrink-0 bg-[#f1f5f9] p-4 border-l border-gray-200">
        <div className="max-w-[300px] mx-auto md:mx-0">
          <h2 className="text-sm font-medium text-slate-700">Context</h2>
          <div className="mt-4 text-sm text-slate-600">
            <p>Quick actions, recent activity, and links live here.</p>
          </div>
        </div>
      </aside>
    </div>
  )
}

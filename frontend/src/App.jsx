import React from 'react'
import InteractionForm from './components/InteractionForm'
import ChatPanel from './components/ChatPanel'

export default function App() {
  return (
    <div className="split-screen">
      <InteractionForm />
      <ChatPanel />
    </div>
  )
}

import React, { useState, useRef, useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { addUserMessage, sendMessage } from '../store/chatSlice'

export default function ChatPanel() {
  const dispatch = useDispatch()
  const { messages, status } = useSelector((s) => s.chat)
  const [input, setInput] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const submit = () => {
    const text = input.trim()
    if (!text || status === 'loading') return
    dispatch(addUserMessage(text))
    dispatch(sendMessage(text))
    setInput('')
  }

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  return (
    <div className="panel chat-panel">
      <h1 className="panel-title">🤖 AI Assistant</h1>
      <p className="panel-subtitle">Log Interaction details here via chat</p>
      <hr />

      <div className="chat-messages">
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role === 'user' ? 'user' : 'assistant'}`}>
            {m.content}
          </div>
        ))}
        {status === 'loading' && <div className="bubble assistant loading">Thinking…</div>}
        <div ref={bottomRef} />
      </div>

      <div className="chat-input-row">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Describe Interaction..."
        />
        <button onClick={submit} disabled={status === 'loading'}>
          🤖 Log
        </button>
      </div>
    </div>
  )
}

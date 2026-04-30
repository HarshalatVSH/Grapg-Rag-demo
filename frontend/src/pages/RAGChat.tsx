import { useState, useRef, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Send, Bot, User, Sparkles, ShieldAlert } from 'lucide-react'
import { ragQuery } from '../api/client'
import clsx from 'clsx'

type Message = { role: 'user' | 'assistant'; content: string; loading?: boolean; blocked?: boolean }

const SUGGESTED = [
  'Why was claim C001 denied and how do I fix it?',
  'Show all Aetna claims with denial patterns',
  'Which submitted claims are at risk of denial?',
  'What is the success rate for PR-96 resubmissions?',
  'Show denial patterns for procedure code D4341',
  'What are the top denial codes this quarter?',
  'How long does MetLife take to pay on average?',
  'Show me all resubmission outcomes',
]

export default function RAGChat() {
  const [searchParams] = useSearchParams()
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState(searchParams.get('q') ?? '')
  const [isLoading, setIsLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // Auto-submit if pre-filled from ClaimDetail
  useEffect(() => {
    const q = searchParams.get('q')
    if (q) {
      setInput(q)
      setTimeout(() => {
        handleSend(q)
      }, 300)
    }
  }, [])

  const handleSend = async (text?: string) => {
    const question = (text ?? input).trim()
    if (!question || isLoading) return

    setInput('')
    setIsLoading(true)
    setMessages(prev => [
      ...prev,
      { role: 'user', content: question },
      { role: 'assistant', content: '', loading: true },
    ])

    try {
      const { answer, blocked } = await ragQuery(question)
      setMessages(prev => {
        const updated = [...prev]
        const last = updated[updated.length - 1]
        if (last.loading) updated[updated.length - 1] = { role: 'assistant', content: answer, blocked: !!blocked }
        return updated
      })
    } catch {
      setMessages(prev => {
        const updated = [...prev]
        const last = updated[updated.length - 1]
        if (last.loading) {
          updated[updated.length - 1] = {
            role: 'assistant',
            content: 'Could not reach the API. Make sure the backend is running.',
          }
        }
        return updated
      })
    } finally {
      setIsLoading(false)
      inputRef.current?.focus()
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="flex flex-col h-[calc(100vh-3rem)] w-full">
      <div className="mb-4">
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Sparkles size={22} className="text-blue-500" /> AI Billing Assistant
        </h1>
        <p className="text-gray-500 text-sm mt-1">
          Ask anything about claims, denials, payers, and resubmission strategies
        </p>
      </div>

      {/* Chat Area */}
      <div className="flex-1 bg-white rounded-xl border border-gray-100 shadow-sm flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center p-6">
              <Bot size={40} className="text-blue-300 mb-4" />
              <p className="text-gray-500 text-sm font-medium mb-6">
                Ask me anything about your billing data
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2 w-full">
                {SUGGESTED.map(q => (
                  <button
                    key={q}
                    onClick={() => { setInput(q); handleSend(q) }}
                    className="text-left text-xs text-blue-700 bg-blue-50 hover:bg-blue-100 border border-blue-100 rounded-lg px-3 py-2 transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg, i) => (
              <div
                key={i}
                className={clsx('flex gap-3', msg.role === 'user' ? 'justify-end' : 'justify-start')}
              >
                {msg.role === 'assistant' && (
                  <div className={clsx(
                    'w-7 h-7 rounded-full flex items-center justify-center shrink-0 mt-0.5',
                    msg.blocked ? 'bg-amber-100' : 'bg-blue-100'
                  )}>
                    {msg.blocked
                      ? <ShieldAlert size={15} className="text-amber-600" />
                      : <Bot size={15} className="text-blue-600" />
                    }
                  </div>
                )}
                <div
                  className={clsx(
                    'max-w-[80%] px-4 py-2.5 rounded-2xl text-sm leading-relaxed',
                    msg.role === 'user'
                      ? 'bg-blue-600 text-white rounded-br-sm'
                      : msg.blocked
                        ? 'bg-amber-50 border border-amber-200 text-amber-800 rounded-bl-sm'
                        : 'bg-gray-50 border border-gray-100 text-gray-800 rounded-bl-sm',
                  )}
                >
                  {msg.loading ? (
                    <span className="flex gap-1 items-center h-5">
                      <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce [animation-delay:0ms]" />
                      <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce [animation-delay:150ms]" />
                      <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce [animation-delay:300ms]" />
                    </span>
                  ) : (
                    <p className="whitespace-pre-wrap">{msg.content}</p>
                  )}
                </div>
                {msg.role === 'user' && (
                  <div className="w-7 h-7 rounded-full bg-blue-600 flex items-center justify-center shrink-0 mt-0.5">
                    <User size={15} className="text-white" />
                  </div>
                )}
              </div>
            ))
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input Bar */}
        <div className="border-t border-gray-100 p-3 flex gap-2">
          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about claims, denials, payers..."
            disabled={isLoading}
            className="flex-1 border border-gray-200 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-50"
          />
          <button
            onClick={() => handleSend()}
            disabled={!input.trim() || isLoading}
            className="bg-blue-600 text-white p-2.5 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            <Send size={16} />
          </button>
        </div>
      </div>
    </div>
  )
}

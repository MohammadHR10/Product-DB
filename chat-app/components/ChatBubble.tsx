'use client'

import React, { useState, useRef, useEffect } from 'react'
import { MessageCircle, X, Send, Search, Loader2 } from 'lucide-react'
import axios from 'axios'

interface Product {
  sku: string
  name: string
  brand: string
  category: string
  material: string
  measure_mm: number
  measure_inch_str: string
  unit_price: number
  search_score: number
  hybrid_score: number
}

interface SearchResult {
  results: Product[]
  count: number
  page: number
  page_size: number
}

interface Message {
  id: string
  type: 'user' | 'assistant'
  content: string
  products?: Product[]
  timestamp: Date
}

const ChatBubble: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false)
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      type: 'assistant',
      content: '¡Hola! Soy tu asistente de CASA ROM. ¿Qué productos de plomería estás buscando hoy?',
      timestamp: new Date()
    }
  ])
  const [inputValue, setInputValue] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5001'

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  useEffect(() => {
    if (isOpen && inputRef.current) {
      inputRef.current.focus()
    }
  }, [isOpen])

  const searchProducts = async (query: string): Promise<Product[]> => {
    try {
      const response = await axios.post<SearchResult>(`${API_URL}/api/catalog/search`, {
        query_text: query,
        k: 10
      })
      return response.data.results
    } catch (error) {
      console.error('Error searching products:', error)
      return []
    }
  }

  const parseOrder = async (orderText: string) => {
    try {
      const response = await axios.post(`${API_URL}/api/orders/parse`, {
        order_text: orderText
      })
      return response.data.lines
    } catch (error) {
      console.error('Error parsing order:', error)
      return []
    }
  }

  const handleSendMessage = async () => {
    if (!inputValue.trim() || isLoading) return

    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: inputValue,
      timestamp: new Date()
    }

    setMessages(prev => [...prev, userMessage])
    setInputValue('')
    setIsLoading(true)

    try {
      // Search for products
      const products = await searchProducts(inputValue)
      
      let assistantContent = ''
      if (products.length > 0) {
        assistantContent = `Encontré ${products.length} productos que coinciden con tu búsqueda. Aquí están los más relevantes:`
      } else {
        assistantContent = 'No encontré productos que coincidan exactamente con tu búsqueda. ¿Podrías intentar con otros términos?'
      }

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: assistantContent,
        products: products.slice(0, 5), // Show top 5 results
        timestamp: new Date()
      }

      setMessages(prev => [...prev, assistantMessage])
    } catch (error) {
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: 'Lo siento, hubo un problema al buscar productos. Por favor, intenta nuevamente.',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, errorMessage])
    }

    setIsLoading(false)
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const formatPrice = (price: number) => {
    return new Intl.NumberFormat('es-AR', {
      style: 'currency',
      currency: 'ARS'
    }).format(price)
  }

  return (
    <div className="fixed bottom-6 right-6 z-50">
      {/* Chat Bubble */}
      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          className="bg-blue-600 hover:bg-blue-700 text-white rounded-full p-4 shadow-lg hover:shadow-xl transition-all duration-300 animate-pulse-slow"
        >
          <MessageCircle size={24} />
        </button>
      )}

      {/* Chat Window */}
      {isOpen && (
        <div className="bg-white rounded-lg shadow-2xl w-96 h-[500px] flex flex-col border border-gray-200">
          {/* Header */}
          <div className="bg-blue-600 text-white p-4 rounded-t-lg flex justify-between items-center">
            <div className="flex items-center space-x-2">
              <Search size={20} />
              <span className="font-semibold">CASA ROM Assistant</span>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="hover:bg-blue-700 rounded-full p-1 transition-colors"
            >
              <X size={18} />
            </button>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${
                    message.type === 'user'
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-100 text-gray-800'
                  }`}
                >
                  <p className="text-sm">{message.content}</p>
                  
                  {/* Product Results */}
                  {message.products && message.products.length > 0 && (
                    <div className="mt-3 space-y-2">
                      {message.products.map((product) => (
                        <div
                          key={product.sku}
                          className="bg-white rounded-lg p-3 border border-gray-200 text-gray-800"
                        >
                          <div className="font-semibold text-sm text-blue-800 mb-1">
                            {product.name}
                          </div>
                          <div className="text-xs text-gray-600 space-y-1">
                            <div><strong>SKU:</strong> {product.sku}</div>
                            <div><strong>Marca:</strong> {product.brand}</div>
                            <div><strong>Categoría:</strong> {product.category}</div>
                            {product.material && (
                              <div><strong>Material:</strong> {product.material}</div>
                            )}
                            {product.measure_inch_str && (
                              <div><strong>Medida:</strong> {product.measure_inch_str}</div>
                            )}
                            <div className="font-semibold text-green-600">
                              {formatPrice(product.unit_price)}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-gray-100 text-gray-800 px-4 py-2 rounded-lg flex items-center space-x-2">
                  <Loader2 size={16} className="animate-spin" />
                  <span className="text-sm">Buscando productos...</span>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <div className="p-4 border-t border-gray-200">
            <div className="flex space-x-2">
              <input
                ref={inputRef}
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Buscar productos... ej: 'tubo pvc 1/2 pulgada'"
                className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                disabled={isLoading}
              />
              <button
                onClick={handleSendMessage}
                disabled={!inputValue.trim() || isLoading}
                className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-lg p-2 transition-colors"
              >
                <Send size={16} />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default ChatBubble
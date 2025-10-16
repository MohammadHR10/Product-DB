'use client'

import ChatBubble from '../components/ChatBubble'

export default function Home() {
  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-blue-50">
      <div className="container mx-auto px-4 py-8">
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-gray-800 mb-4">
            CASA ROM
          </h1>
          <p className="text-xl text-gray-600 mb-8">
            Búsqueda Inteligente de Materiales de Plomería
          </p>
          <div className="max-w-4xl mx-auto">
            <div className="bg-white rounded-lg shadow-lg p-8">
              <h2 className="text-2xl font-semibold text-gray-800 mb-4">
                ¿Buscas materiales de plomería?
              </h2>
              <p className="text-gray-600 mb-6">
                Usa nuestro asistente inteligente para encontrar exactamente lo que necesitas. 
                Puedes buscar por nombre, categoría, material o describir lo que necesitas en lenguaje natural.
              </p>
              <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-4 text-left">
                <div className="bg-blue-50 p-4 rounded-lg">
                  <h3 className="font-semibold text-blue-800 mb-2">Tubos y Caños</h3>
                  <p className="text-sm text-blue-600">PVC, Cobre, Acero</p>
                </div>
                <div className="bg-green-50 p-4 rounded-lg">
                  <h3 className="font-semibold text-green-800 mb-2">Conexiones</h3>
                  <p className="text-sm text-green-600">Codos, Tees, Reducciones</p>
                </div>
                <div className="bg-purple-50 p-4 rounded-lg">
                  <h3 className="font-semibold text-purple-800 mb-2">Válvulas</h3>
                  <p className="text-sm text-purple-600">Esféricas, Compuerta, Check</p>
                </div>
                <div className="bg-orange-50 p-4 rounded-lg">
                  <h3 className="font-semibold text-orange-800 mb-2">Accesorios</h3>
                  <p className="text-sm text-orange-600">Grifería, Sanitarios</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
      
      {/* Chat Bubble Component */}
      <ChatBubble />
    </main>
  )
}
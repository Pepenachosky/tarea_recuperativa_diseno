import { useCallback, useEffect, useState } from 'react'
import './App.css'

function formatDetail(detail, status) {
  if (!detail) return status ? `Error ${status}` : 'Error desconocido'
  if (typeof detail === 'string') return detail
  if (detail.mp_response) {
    return `Mercado Pago respondió ${detail.mp_status}: ${JSON.stringify(detail.mp_response)}`
  }
  if (detail.error) return detail.error
  return JSON.stringify(detail)
}

function ProductPage() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function comprar() {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch('/api/orders', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product_id: 'zapato-001' }),
      })
      const data = await res.json().catch(() => ({}))
      if (!res.ok) {
        setError(formatDetail(data.detail, res.status))
        setLoading(false)
        return
      }
      window.location.href = data.checkout_url
    } catch (e) {
      setError(e.message)
      setLoading(false)
    }
  }

  return (
    <main>
      <h1>Zapatilla Runner</h1>
      <p>$49.990</p>
      <button type="button" onClick={comprar} disabled={loading}>
        {loading ? 'Procesando...' : 'Comprar'}
      </button>
      {error && <p className="error">{error}</p>}
    </main>
  )
}

const TITULOS = {
  aprobado: '¡Pago aprobado!',
  rechazado: 'Pago rechazado',
  pendiente: 'Pago pendiente',
  sin_pagar: 'La orden no fue pagada',
}

function ResultPage() {
  const ref = new URLSearchParams(window.location.search).get('ref')
  const [state, setState] = useState(
    ref ? { loading: true } : { error: 'Falta la referencia de la orden' },
  )

  const cargar = useCallback(async () => {
    try {
      const res = await fetch(`/api/orders/${encodeURIComponent(ref)}`)
      const data = await res.json().catch(() => ({}))
      if (res.status === 404) return { error: 'Orden no encontrada' }
      if (!res.ok) return { error: formatDetail(data.detail, res.status) }
      return { order: data }
    } catch (e) {
      return { error: e.message }
    }
  }, [ref])

  useEffect(() => {
    if (!ref) return
    let cancelled = false
    cargar().then((next) => {
      if (!cancelled) setState(next)
    })
    return () => {
      cancelled = true
    }
  }, [ref, cargar])

  async function actualizar() {
    setState({ loading: true })
    setState(await cargar())
  }

  const { loading, error, order } = state

  return (
    <main>
      {loading && <p>Cargando...</p>}
      {error && <p className="error">{error}</p>}
      {order && (
        <>
          <h1>{TITULOS[order.resultado] ?? `Estado: ${order.status}`}</h1>
          <p>Estado: {order.status}</p>
          <p>Detalle: {order.status_detail}</p>
          <p>Orden: {order.order_id}</p>
        </>
      )}
      {ref && (order || error) && (
        <p>
          <button type="button" onClick={actualizar}>
            Actualizar estado
          </button>
        </p>
      )}
      <p>
        <a href="/">Volver a la tienda</a>
      </p>
    </main>
  )
}

function App() {
  return window.location.pathname === '/resultado' ? (
    <ResultPage />
  ) : (
    <ProductPage />
  )
}

export default App

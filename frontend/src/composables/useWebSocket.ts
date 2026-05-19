import { ref, onUnmounted } from 'vue'

interface WebSocketOptions {
  onOpen?: () => void
  onClose?: () => void
  onMessage?: (data: Record<string, unknown>) => void
  onError?: (event: Event) => void
}

export function useWebSocket(options: WebSocketOptions = {}) {
  const ws = ref<WebSocket | null>(null)
  const reconnectAttempts = ref(0)
  const maxReconnectAttempts = 5

  function connect(url?: string) {
    const wsUrl = url || `ws://${window.location.host}/ws/dialog`
    ws.value = new WebSocket(wsUrl)

    ws.value.onopen = () => {
      reconnectAttempts.value = 0
      options.onOpen?.()
    }

    ws.value.onclose = () => {
      options.onClose?.()
      if (reconnectAttempts.value < maxReconnectAttempts) {
        reconnectAttempts.value++
        setTimeout(() => connect(url), 1000 * reconnectAttempts.value)
      }
    }

    ws.value.onmessage = (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data)
        options.onMessage?.(data)
      } catch {
        options.onMessage?.({ content: event.data, type: 'text' })
      }
    }

    ws.value.onerror = (event: Event) => {
      options.onError?.(event)
    }
  }

  function send(data: Record<string, unknown>) {
    if (ws.value?.readyState === WebSocket.OPEN) {
      ws.value.send(JSON.stringify(data))
    }
  }

  function disconnect() {
    reconnectAttempts.value = maxReconnectAttempts
    ws.value?.close()
    ws.value = null
  }

  onUnmounted(() => {
    disconnect()
  })

  return { connect, send, disconnect, ws, reconnectAttempts }
}

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { DialogMessage, DialogState } from '@/types/dialog'
import { useWebSocket } from '@/composables/useWebSocket'

export const useDialogStore = defineStore('dialog', () => {
  const sessionId = ref(crypto.randomUUID())
  const messages = ref<DialogMessage[]>([])
  const isConnected = ref(false)
  const isThinking = ref(false)

  const { connect, send, disconnect } = useWebSocket({
    onOpen: () => {
      isConnected.value = true
      messages.value.push({
        id: crypto.randomUUID(),
        role: 'system',
        content: '已连接到Aeternova系统',
        type: 'text',
        timestamp: Date.now(),
      })
    },
    onClose: () => {
      isConnected.value = false
      messages.value.push({
        id: crypto.randomUUID(),
        role: 'system',
        content: '已断开连接',
        type: 'text',
        timestamp: Date.now(),
      })
    },
    onMessage: (data: Record<string, unknown>) => {
      isThinking.value = false
      const payload = (data.data as Record<string, unknown>) || {}
      const content = String(data.content || payload.message || payload.content || '')
      if (!content && data.type === 'connected') return
      const msg: DialogMessage = {
        id: String(data.message_id || payload.message_id || crypto.randomUUID()),
        role: data.type === 'connected' ? 'system' : 'agent',
        content,
        type: String(data.type || 'text') as DialogMessage['type'],
        timestamp: Date.now(),
        data: payload,
        actions: data.actions as DialogMessage['actions'],
      }
      messages.value.push(msg)
    },
    onError: () => {
      isThinking.value = false
    },
  })

  function sendMessage(content: string) {
    if (!content.trim()) return

    messages.value.push({
      id: crypto.randomUUID(),
      role: 'user',
      content: content.trim(),
      type: 'text',
      timestamp: Date.now(),
    })

    isThinking.value = true
    send({
      type: 'command',
      content: content.trim(),
      session_id: sessionId.value,
    })
  }

  function clearMessages() {
    messages.value = []
  }

  function newSession() {
    sessionId.value = crypto.randomUUID()
    messages.value = []
  }

  return {
    sessionId,
    messages,
    isConnected,
    isThinking,
    connect,
    disconnect,
    sendMessage,
    clearMessages,
    newSession,
  }
})

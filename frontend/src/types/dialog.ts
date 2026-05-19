export interface DialogMessage {
  id: string
  role: 'user' | 'agent' | 'system'
  content: string
  type: 'text' | 'chart' | 'file' | 'action' | 'mixed'
  timestamp: number
  data?: Record<string, unknown>
  actions?: DialogAction[]
}

export interface DialogAction {
  label: string
  command: string
  type: 'primary' | 'success' | 'warning' | 'danger'
}

export interface DialogState {
  sessionId: string
  messages: DialogMessage[]
  isConnected: boolean
  isThinking: boolean
}

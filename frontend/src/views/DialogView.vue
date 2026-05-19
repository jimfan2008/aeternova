<template>
  <div class="dialog-container">
    <div class="dialog-header">
      <h1 class="app-title">{{ t('app.title') }}</h1>
      <span class="app-subtitle">{{ t('app.subtitle') }}</span>
      <div class="header-actions">
        <el-tag :type="dialogStore.isConnected ? 'success' : 'danger'" size="small">
          {{ dialogStore.isConnected ? '已连接' : '未连接' }}
        </el-tag>
        <el-button size="small" @click="dialogStore.newSession">新会话</el-button>
      </div>
      <div class="quick-actions">
        <el-button size="small" type="primary" @click="sendQuickAction('初始化')">初始化</el-button>
        <el-button size="small" type="info" @click="sendQuickAction('agent')">Agent</el-button>
        <el-button size="small" type="warning" @click="sendQuickAction('扫描')">扫描</el-button>
        <el-button size="small" type="success" @click="sendQuickAction('状态')">状态</el-button>
      </div>
    </div>

    <div class="dialog-messages" ref="messagesContainer" @click="focusInput">
      <div v-if="dialogStore.messages.length === 0" class="welcome-message">
        <p>{{ t('dialog.welcome') }}</p>
      </div>
      <div
        v-for="msg in dialogStore.messages"
        :key="msg.id"
        :class="['message-row', `message-${msg.role}`]"
      >
        <div class="message-avatar">
          <el-avatar :size="32" :icon="msg.role === 'user' ? User : Monitor" />
        </div>
        <div class="message-body">
          <div class="message-meta">
            <span class="message-name">
              {{ msg.role === 'user' ? t('message.you') : msg.role === 'system' ? t('message.system') : t('message.agent') }}
            </span>
            <span class="message-time">{{ formatTime(msg.timestamp) }}</span>
          </div>
          <div class="message-content">
            <div v-if="msg.type === 'text'" class="content-text" v-html="renderMarkdown(msg.content)"></div>
            <div v-else-if="msg.type === 'chart'" class="content-chart">
              <v-chart :option="msg.data" autoresize style="height: 300px" />
            </div>
            <div v-else-if="msg.type === 'file'" class="content-file">
              <el-link :href="String(msg.data?.url)" target="_blank" type="primary">
                <el-icon><Document /></el-icon> {{ msg.content }}
              </el-link>
            </div>
            <div v-else-if="msg.type === 'action'" class="content-actions">
              <p>{{ msg.content }}</p>
              <el-button
                v-for="action in msg.actions"
                :key="action.label"
                :type="action.type"
                size="small"
                @click="dialogStore.sendMessage(action.command)"
              >
                {{ action.label }}
              </el-button>
            </div>
            <div v-else class="content-text">{{ msg.content }}</div>
          </div>
        </div>
      </div>
      <div v-if="dialogStore.isThinking" class="thinking-indicator">
        <el-icon class="is-loading"><Loading /></el-icon>
        <span>{{ t('dialog.thinking') }}</span>
      </div>
    </div>

    <div class="dialog-input">
      <el-input
        ref="inputRef"
        v-model="inputText"
        :placeholder="t('dialog.placeholder') + '（例如：初始化、agent、扫描、创建、状态）'"
        @keydown.enter="handleSend"
        :disabled="dialogStore.isThinking || !dialogStore.isConnected"
        size="large"
        clearable
      >
        <template #append>
          <el-button
            @click="handleSend"
            :disabled="dialogStore.isThinking || !dialogStore.isConnected || !inputText.trim()"
            type="primary"
          >
            {{ t('dialog.send') }}
          </el-button>
        </template>
      </el-input>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { User, Monitor, Document, Loading } from '@element-plus/icons-vue'
import { useDialogStore } from '@/stores/dialog'
import MarkdownIt from 'markdown-it'

const { t } = useI18n()
const dialogStore = useDialogStore()
const inputText = ref('')
const messagesContainer = ref<HTMLElement>()
const inputRef = ref<{ $el: HTMLElement }>()

const md = new MarkdownIt({ html: false, linkify: true, breaks: true })

function renderMarkdown(text: string): string {
  return md.render(text)
}

function formatTime(timestamp: number): string {
  return new Date(timestamp).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

function focusInput() {
  nextTick(() => {
    if (inputRef.value?.$el) {
      const input = inputRef.value.$el.querySelector('input')
      if (input) {
        input.focus()
      }
    }
  })
}

function handleSend() {
  if (!inputText.value.trim() || dialogStore.isThinking) return
  dialogStore.sendMessage(inputText.value)
  inputText.value = ''
  focusInput()
}

function sendQuickAction(command: string) {
  dialogStore.sendMessage(command)
}

function scrollToBottom() {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

watch(() => dialogStore.messages.length, () => {
  scrollToBottom()
  focusInput()
})
watch(() => dialogStore.isThinking, () => {
  scrollToBottom()
  focusInput()
})

onMounted(() => {
  dialogStore.connect()
  focusInput()
})
</script>

<style scoped>
.dialog-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: #f5f7fa;
}

.dialog-header {
  display: flex;
  align-items: center;
  padding: 12px 20px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  gap: 12px;
}

.app-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.app-subtitle {
  font-size: 13px;
  color: #909399;
}

.header-actions {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 8px;
}

.quick-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 8px;
}

.dialog-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.welcome-message {
  text-align: center;
  color: #909399;
  padding: 60px 0;
  font-size: 14px;
  line-height: 1.8;
}

.message-row {
  display: flex;
  gap: 10px;
  max-width: 80%;
}

.message-user {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.message-agent, .message-system {
  align-self: flex-start;
}

.message-avatar {
  flex-shrink: 0;
}

.message-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.message-meta {
  display: flex;
  gap: 8px;
  align-items: center;
}

.message-name {
  font-size: 12px;
  font-weight: 500;
  color: #606266;
}

.message-time {
  font-size: 11px;
  color: #c0c4cc;
}

.message-content {
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 14px;
  line-height: 1.6;
}

.message-user .message-content {
  background: #409eff;
  color: #fff;
}

.message-agent .message-content {
  background: #fff;
  color: #303133;
  border: 1px solid #e4e7ed;
}

.message-system .message-content {
  background: #f0f9eb;
  color: #67c23a;
  font-size: 12px;
}

.content-text :deep(p) {
  margin: 0 0 8px 0;
}

.content-text :deep(p:last-child) {
  margin: 0;
}

.content-file {
  display: flex;
  align-items: center;
  gap: 4px;
}

.content-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.content-chart {
  width: 100%;
}

.thinking-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #909399;
  font-size: 13px;
  padding: 8px 14px;
}

.dialog-input {
  padding: 12px 20px;
  background: #fff;
  border-top: 1px solid #e4e7ed;
}
</style>

<template>
  <div class="progenitor-startup-container">
    <!-- 头部 -->
    <header class="startup-header">
      <div class="header-content">
        <h1 class="title">
          <span class="logo-icon">🚀</span>
          始祖数字员工 - 系统冷启动
        </h1>
        <p class="subtitle">Aeternova AI 原生企业管理系统初始化</p>
      </div>
    </header>

    <!-- 主容器 -->
    <main class="startup-main">
      <!-- 左侧：流程进度 -->
      <section class="startup-progress-section">
        <h2>启动进度</h2>
        <div class="phase-container">
          <div
            v-for="(phase, index) in phases"
            :key="phase.id"
            class="phase-item"
            :class="getPhaseClass(phase)"
          >
            <div class="phase-header">
              <span class="phase-number">{{ index + 1 }}</span>
              <span class="phase-icon">{{ getPhaseIcon(phase) }}</span>
              <span class="phase-name">{{ phase.name }}</span>
              <span v-if="phase.status !== 'pending'" class="phase-status">
                {{ phase.status === 'completed' ? '✓' : '✗' }}
              </span>
            </div>
            <div v-if="phase.status === 'running'" class="phase-loading">
              <el-progress :percentage="phase.progress" :color="phase.progressColor" />
              <p class="phase-message">{{ phase.message }}</p>
            </div>
            <div v-if="phase.status === 'completed' && phase.details" class="phase-details">
              <p v-for="(detail, i) in phase.details" :key="i" class="detail-item">
                ✓ {{ detail }}
              </p>
            </div>
            <div v-if="phase.status === 'failed' && phase.error" class="phase-error">
              <p class="error-message">✗ {{ phase.error }}</p>
            </div>
          </div>
        </div>
      </section>

      <!-- 右侧：日志与监控 -->
      <section class="startup-monitoring-section">
        <!-- 标签页 -->
        <el-tabs v-model="activeTab">
          <!-- 实时日志 -->
          <el-tab-pane label="实时日志" name="logs">
            <div class="logs-container">
              <div class="logs-header">
                <span>日志输出</span>
                <el-button-group>
                  <el-button size="small" @click="clearLogs">清空</el-button>
                  <el-button size="small" @click="toggleAutoScroll">
                    {{ autoScroll ? '暂停' : '继续' }}
                  </el-button>
                </el-button-group>
              </div>
              <div ref="logsContent" class="logs-content">
                <div v-for="(log, index) in logs" :key="index" class="log-line" :class="getLogClass(log)">
                  <span class="log-time">{{ log.time }}</span>
                  <span class="log-level" :class="`level-${log.level.toLowerCase()}`">{{ log.level }}</span>
                  <span class="log-message">{{ log.message }}</span>
                </div>
                <div v-if="logs.length === 0" class="logs-empty">
                  等待启动日志...
                </div>
              </div>
            </div>
          </el-tab-pane>

          <!-- 环境检测 -->
          <el-tab-pane label="环境检测" name="environment">
            <div class="environment-check">
              <div v-if="environmentInfo" class="info-grid">
                <div class="info-item">
                  <span class="label">操作系统</span>
                  <span class="value">{{ environmentInfo.os_type }}</span>
                </div>
                <div class="info-item">
                  <span class="label">Python 版本</span>
                  <span class="value">{{ environmentInfo.python_version }}</span>
                </div>
                <div class="info-item">
                  <span class="label">CPU 核数</span>
                  <span class="value">{{ environmentInfo.cpu_count }}</span>
                </div>
                <div class="info-item">
                  <span class="label">内存大小</span>
                  <span class="value">{{ environmentInfo.memory_gb }} GB</span>
                </div>
                <div class="info-item">
                  <span class="label">可用磁盘</span>
                  <span class="value">{{ environmentInfo.disk_space_gb }} GB</span>
                </div>
                <div class="info-item">
                  <span class="label">Docker</span>
                  <el-tag :type="environmentInfo.docker_available ? 'success' : 'danger'">
                    {{ environmentInfo.docker_available ? '可用' : '不可用' }}
                  </el-tag>
                </div>
                <div class="info-item">
                  <span class="label">GPU</span>
                  <el-tag :type="environmentInfo.gpu_available ? 'success' : 'info'">
                    {{ environmentInfo.gpu_available ? '可用' : '未检测' }}
                  </el-tag>
                </div>
                <div class="info-item">
                  <span class="label">网络连接</span>
                  <el-tag :type="environmentInfo.network_accessible ? 'success' : 'danger'">
                    {{ environmentInfo.network_accessible ? '正常' : '异常' }}
                  </el-tag>
                </div>
              </div>
              <div v-else class="info-empty">
                环境检测中...
              </div>
            </div>
          </el-tab-pane>

          <!-- 依赖检查 -->
          <el-tab-pane label="依赖检查" name="dependencies">
            <div class="dependencies-check">
              <div v-if="dependencyInfo" class="deps-content">
                <div class="deps-section">
                  <h3>缺失依赖</h3>
                  <div v-if="dependencyInfo.missing_packages.length > 0" class="deps-list">
                    <span v-for="pkg in dependencyInfo.missing_packages" :key="pkg" class="dep-item error">
                      {{ pkg }}
                    </span>
                  </div>
                  <div v-else class="deps-empty">所有依赖均已安装</div>
                </div>

                <div class="deps-section">
                  <h3>外部服务</h3>
                  <div class="services-grid">
                    <div
                      v-for="(status, service) in dependencyInfo.external_services"
                      :key="service"
                      class="service-item"
                    >
                      <span class="service-name">{{ service }}</span>
                      <el-tag :type="status ? 'success' : 'danger'">
                        {{ status ? '正常' : '异常' }}
                      </el-tag>
                    </div>
                  </div>
                </div>
              </div>
              <div v-else class="deps-empty">
                依赖检查中...
              </div>
            </div>
          </el-tab-pane>

          <!-- 系统状态 -->
          <el-tab-pane label="系统状态" name="status">
            <div class="system-status">
              <div class="status-grid">
                <div class="status-item">
                  <span class="label">总体状态</span>
                  <el-tag :type="overallStatus.type">{{ overallStatus.text }}</el-tag>
                </div>
                <div class="status-item">
                  <span class="label">当前阶段</span>
                  <span class="value">{{ currentPhase }}</span>
                </div>
                <div class="status-item">
                  <span class="label">总进度</span>
                  <el-progress :percentage="overallProgress" />
                </div>
                <div class="status-item">
                  <span class="label">错误数量</span>
                  <span class="value error">{{ errorCount }}</span>
                </div>
                <div class="status-item">
                  <span class="label">警告数量</span>
                  <span class="value warning">{{ warningCount }}</span>
                </div>
              </div>

              <div v-if="errors.length > 0" class="errors-section">
                <h3>错误详情</h3>
                <div v-for="(error, index) in errors" :key="index" class="error-item">
                  <strong>{{ error.phase }}</strong>: {{ error.message }}
                </div>
              </div>
            </div>
          </el-tab-pane>
        </el-tabs>
      </section>
    </main>

    <!-- 底部操作栏 -->
    <footer class="startup-footer">
      <div class="footer-content">
        <div class="status-indicator" :class="`status-${startupStatus}`">
          <span class="dot"></span>
          {{ startupStatusText }}
        </div>
        <div class="action-buttons">
          <el-button
            v-if="!isStarting"
            type="primary"
            size="large"
            @click="startupSystem"
          >
            开始冷启动
          </el-button>
          <el-button
            v-if="isStarting"
            type="danger"
            size="large"
            @click="cancelStartup"
          >
            取消
          </el-button>
          <el-button
            v-if="startupSuccess"
            type="success"
            size="large"
            @click="proceedToNextStep"
          >
            继续
          </el-button>
        </div>
      </div>
    </footer>

    <!-- 加载动画 -->
    <div v-if="isStarting" class="loading-overlay">
      <div class="loading-spinner">
        <div class="spinner"></div>
        <p>{{ loadingText }}</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { ComponentPublicInstance } from 'vue'

// ==================== 类型定义 ====================

interface Phase {
  id: string
  name: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  progress: number
  progressColor?: string
  message: string
  details: string[]
  error?: string
}

interface Log {
  time: string
  level: 'INFO' | 'WARNING' | 'ERROR' | 'SUCCESS'
  message: string
}

interface EnvironmentInfo {
  os_type: string
  python_version: string
  cpu_count: number
  memory_gb: number
  disk_space_gb: number
  docker_available: boolean
  gpu_available: boolean
  network_accessible: boolean
}

interface DependencyInfo {
  missing_packages: string[]
  external_services: Record<string, boolean>
}

// ==================== 状态 ====================

const isStarting = ref(false)
const startupSuccess = ref(false)
const startupStatus = ref<'idle' | 'running' | 'success' | 'error'>('idle')
const activeTab = ref('logs')
const autoScroll = ref(true)
const logsContent = ref<ComponentPublicInstance>()

// 阶段配置
const phases = ref<Phase[]>([
  {
    id: 'environment',
    name: '环境检测',
    status: 'pending',
    progress: 0,
    message: '检测系统环境...',
    details: []
  },
  {
    id: 'dependencies',
    name: '依赖安装',
    status: 'pending',
    progress: 0,
    message: '检查并安装依赖...',
    details: []
  },
  {
    id: 'database',
    name: '数据库初始化',
    status: 'pending',
    progress: 0,
    message: '初始化数据库...',
    details: []
  },
  {
    id: 'config',
    name: '配置初始化',
    status: 'pending',
    progress: 0,
    message: '加载系统配置...',
    details: []
  },
  {
    id: 'knowledge',
    name: '知识库初始化',
    status: 'pending',
    progress: 0,
    message: '初始化知识库...',
    details: []
  },
  {
    id: 'agent',
    name: 'AI 员工引导',
    status: 'pending',
    progress: 0,
    message: '引导创建 AI 数字员工...',
    details: []
  }
])

const logs = ref<Log[]>([])
const errors = ref<Array<{ phase: string; message: string }>>([])
const environmentInfo = ref<EnvironmentInfo | null>(null)
const dependencyInfo = ref<DependencyInfo | null>(null)

// ==================== 计算属性 ====================

const startupStatusText = computed(() => {
  const statusMap = {
    'idle': '待机中',
    'running': '初始化中...',
    'success': '初始化成功',
    'error': '初始化失败'
  }
  return statusMap[startupStatus.value]
})

const currentPhase = computed(() => {
  const current = phases.value.find(p => p.status === 'running')
  return current ? current.name : '就绪'
})

const overallProgress = computed(() => {
  const completedCount = phases.value.filter(p => p.status === 'completed').length
  return Math.round((completedCount / phases.value.length) * 100)
})

const errorCount = computed(() => errors.value.length)

const warningCount = computed(() =>
  phases.value.filter(p => p.status === 'failed').length
)

const overallStatus = computed(() => {
  if (startupStatus.value === 'success') {
    return { type: 'success', text: '初始化成功' }
  } else if (startupStatus.value === 'error') {
    return { type: 'danger', text: '初始化失败' }
  } else if (isStarting.value) {
    return { type: 'info', text: '初始化中' }
  }
  return { type: 'info', text: '待机中' }
})

const loadingText = computed(() => {
  const current = phases.value.find(p => p.status === 'running')
  return current ? current.message : '处理中...'
})

// ==================== 方法 ====================

function getPhaseClass(phase: Phase) {
  return {
    'phase-pending': phase.status === 'pending',
    'phase-running': phase.status === 'running',
    'phase-completed': phase.status === 'completed',
    'phase-failed': phase.status === 'failed'
  }
}

function getPhaseIcon(phase: Phase) {
  const iconMap = {
    'environment': '🔍',
    'dependencies': '📦',
    'database': '🗄️',
    'config': '⚙️',
    'knowledge': '📚',
    'agent': '🤖'
  }
  return iconMap[phase.id as keyof typeof iconMap] || '•'
}

function getLogClass(log: Log) {
  const levelMap = {
    'ERROR': 'log-error',
    'WARNING': 'log-warning',
    'SUCCESS': 'log-success',
    'INFO': 'log-info'
  }
  return levelMap[log.level] || ''
}

function addLog(level: 'INFO' | 'WARNING' | 'ERROR' | 'SUCCESS', message: string) {
  const time = new Date().toLocaleTimeString()
  logs.value.push({ time, level, message })

  if (autoScroll.value) {
    nextTick(() => {
      if (logsContent.value) {
        const el = logsContent.value.$el || logsContent.value
        if (el) {
          el.scrollTop = el.scrollHeight
        }
      }
    })
  }
}

function clearLogs() {
  logs.value = []
}

function toggleAutoScroll() {
  autoScroll.value = !autoScroll.value
}

async function startupSystem() {
  isStarting.value = true
  startupStatus.value = 'running'
  logs.value = []
  errors.value = []
  addLog('INFO', '系统冷启动已启动...')

  try {
    // WebSocket 连接
    const clientId = `client-${Date.now()}`
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/ws/${clientId}`
    
    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      addLog('SUCCESS', '已连接到启动服务')

      // 发送启动请求
      const message = {
        message_id: `startup-${Date.now()}`,
        message_type: 'startup_request',
        timestamp: new Date().toISOString(),
        payload: {
          config: {
            project_root: '.',
            environment: 'production'
          }
        }
      }
      ws.send(JSON.stringify(message))
    }

    ws.onmessage = (event) => {
      const message = JSON.parse(event.data)

      if (message.message_type === 'task_result') {
        const payload = message.payload

        // 更新环境信息
        if (payload.environment) {
          environmentInfo.value = payload.environment
        }

        // 更新阶段进度
        if (payload.phase) {
          updatePhaseProgress(payload.phase)
        }

        // 添加日志
        if (payload.logs) {
          payload.logs.forEach((log: string) => {
            addLog('INFO', log)
          })
        }

        // 处理错误
        if (payload.errors) {
          payload.errors.forEach((error: { phase: string; message: string }) => {
            errors.value.push(error)
            addLog('ERROR', `[${error.phase}] ${error.message}`)
          })
        }

        // 检查是否完成
        if (payload.success) {
          addLog('SUCCESS', payload.message)
          startupSuccess.value = true
          startupStatus.value = 'success'
          isStarting.value = false
          ws.close()
        }
      } else if (message.message_type === 'error_report') {
        addLog('ERROR', `错误: ${message.payload.error}`)
        startupStatus.value = 'error'
        isStarting.value = false
        ws.close()
      }
    }

    ws.onerror = (error) => {
      addLog('ERROR', `连接错误: ${error}`)
      startupStatus.value = 'error'
      isStarting.value = false
    }

    ws.onclose = () => {
      if (isStarting.value) {
        addLog('WARNING', '连接已关闭')
      }
    }
  } catch (error) {
    addLog('ERROR', `启动失败: ${error}`)
    startupStatus.value = 'error'
    isStarting.value = false
  }
}

function updatePhaseProgress(phaseName: string) {
  const phase = phases.value.find(p => p.id === phaseName)
  if (phase) {
    if (phase.status === 'pending') {
      phase.status = 'running'
      phase.progress = 0
    }
  }
}

function cancelStartup() {
  ElMessageBox.confirm('确定取消冷启动吗？', '确认', {
    confirmButtonText: '确认',
    cancelButtonText: '取消'
  }).then(() => {
    isStarting.value = false
    startupStatus.value = 'idle'
    addLog('WARNING', '冷启动已取消')
  })
}

function proceedToNextStep() {
  ElMessage.success('系统已就绪，正在重定向...')
  // 重定向到主页面
  window.location.href = '/dashboard'
}

// ==================== 生命周期 ====================

onMounted(() => {
  addLog('INFO', '启动管理界面已加载，等待用户触发冷启动...')
})

onUnmounted(() => {
  // 清理资源
})
</script>

<style scoped lang="scss">
$primary-color: #409eff;
$success-color: #67c23a;
$warning-color: #e6a23c;
$error-color: #f56c6c;
$info-color: #909399;
$bg-color: #f5f7fa;
$border-color: #ebeef5;

.progenitor-startup-container {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #333;
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}

.startup-header {
  padding: 40px 20px;
  text-align: center;
  color: white;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);

  .header-content {
    max-width: 1200px;
    margin: 0 auto;
  }

  .title {
    font-size: 32px;
    font-weight: bold;
    margin: 0 0 10px 0;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;

    .logo-icon {
      font-size: 40px;
      animation: bounce 1s infinite;
    }
  }

  .subtitle {
    font-size: 14px;
    opacity: 0.9;
    margin: 0;
  }
}

@keyframes bounce {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-5px);
  }
}

.startup-main {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr 1.5fr;
  gap: 20px;
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
  width: 100%;
  background: $bg-color;

  @media (max-width: 1024px) {
    grid-template-columns: 1fr;
  }
}

.startup-progress-section {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);

  h2 {
    margin: 0 0 20px 0;
    font-size: 18px;
    color: #333;
  }

  .phase-container {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .phase-item {
    border: 2px solid $border-color;
    border-radius: 6px;
    padding: 12px;
    transition: all 0.3s ease;

    &.phase-pending {
      opacity: 0.6;
    }

    &.phase-running {
      border-color: $primary-color;
      background: rgba($primary-color, 0.05);
    }

    &.phase-completed {
      border-color: $success-color;
      background: rgba($success-color, 0.05);
    }

    &.phase-failed {
      border-color: $error-color;
      background: rgba($error-color, 0.05);
    }

    .phase-header {
      display: flex;
      align-items: center;
      gap: 8px;
      font-weight: 500;
      margin-bottom: 8px;

      .phase-number {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        background: $primary-color;
        color: white;
        border-radius: 50%;
        font-size: 12px;
      }

      .phase-icon {
        font-size: 16px;
      }

      .phase-name {
        flex: 1;
      }

      .phase-status {
        font-size: 14px;
      }
    }

    .phase-loading {
      padding: 8px 0;

      .phase-message {
        margin: 8px 0 0 0;
        font-size: 12px;
        color: $info-color;
      }
    }

    .phase-details {
      padding: 8px 0;
      margin-top: 8px;
      border-top: 1px solid $border-color;
      padding-top: 12px;

      .detail-item {
        margin: 4px 0;
        font-size: 12px;
        color: $success-color;
      }
    }

    .phase-error {
      padding: 8px;
      background: rgba($error-color, 0.1);
      border-radius: 4px;
      margin-top: 8px;

      .error-message {
        margin: 0;
        font-size: 12px;
        color: $error-color;
      }
    }
  }
}

.startup-monitoring-section {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);

  :deep(.el-tabs) {
    .el-tabs__header {
      margin-bottom: 20px;
    }

    .el-tabs__nav {
      display: flex;
      gap: 20px;
    }
  }

  .logs-container {
    display: flex;
    flex-direction: column;
    gap: 12px;

    .logs-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-weight: 500;
    }

    .logs-content {
      background: #fafafa;
      border: 1px solid $border-color;
      border-radius: 4px;
      padding: 12px;
      height: 300px;
      overflow-y: auto;
      font-family: 'Courier New', monospace;
      font-size: 12px;

      .log-line {
        margin-bottom: 4px;
        display: flex;
        gap: 12px;
        align-items: flex-start;

        &.log-error {
          color: $error-color;
        }

        &.log-warning {
          color: $warning-color;
        }

        &.log-success {
          color: $success-color;
        }

        &.log-info {
          color: $info-color;
        }

        .log-time {
          color: #999;
          min-width: 80px;
        }

        .log-level {
          min-width: 60px;
          font-weight: bold;

          &.level-error {
            color: $error-color;
          }

          &.level-warning {
            color: $warning-color;
          }

          &.level-success {
            color: $success-color;
          }

          &.level-info {
            color: $primary-color;
          }
        }

        .log-message {
          flex: 1;
          word-break: break-word;
        }
      }

      .logs-empty {
        color: $info-color;
        text-align: center;
        padding: 20px;
      }
    }
  }

  .environment-check,
  .dependencies-check {
    .info-grid,
    .services-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 12px;

      .info-item,
      .service-item {
        padding: 12px;
        background: #fafafa;
        border-radius: 4px;
        display: flex;
        justify-content: space-between;
        align-items: center;

        .label,
        .service-name {
          font-weight: 500;
          color: #666;
        }

        .value {
          color: $primary-color;
          font-weight: 500;

          &.error {
            color: $error-color;
          }

          &.warning {
            color: $warning-color;
          }
        }
      }
    }

    .info-empty,
    .deps-empty {
      text-align: center;
      padding: 20px;
      color: $info-color;
    }
  }

  .deps-section {
    margin-bottom: 20px;

    h3 {
      margin: 0 0 10px 0;
      font-size: 14px;
      color: #333;
    }

    .deps-list {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;

      .dep-item {
        display: inline-block;
        padding: 4px 8px;
        background: rgba($error-color, 0.1);
        color: $error-color;
        border-radius: 4px;
        font-size: 12px;

        &.error {
          color: $error-color;
          background: rgba($error-color, 0.1);
        }
      }
    }
  }

  .system-status {
    .status-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 12px;
      margin-bottom: 20px;

      .status-item {
        padding: 12px;
        background: #fafafa;
        border-radius: 4px;
        display: flex;
        justify-content: space-between;
        align-items: center;

        .label {
          font-weight: 500;
          color: #666;
        }

        .value {
          color: $primary-color;
          font-weight: 500;

          &.error {
            color: $error-color;
          }

          &.warning {
            color: $warning-color;
          }
        }
      }
    }

    .errors-section {
      h3 {
        margin: 0 0 10px 0;
        font-size: 14px;
        color: #333;
      }

      .error-item {
        padding: 8px;
        background: rgba($error-color, 0.1);
        border-left: 3px solid $error-color;
        border-radius: 4px;
        margin-bottom: 8px;
        font-size: 12px;
        color: $error-color;

        strong {
          color: $error-color;
        }
      }
    }
  }
}

.startup-footer {
  background: white;
  border-top: 1px solid $border-color;
  padding: 20px;
  box-shadow: 0 -2px 12px rgba(0, 0, 0, 0.05);

  .footer-content {
    max-width: 1400px;
    margin: 0 auto;
    display: flex;
    justify-content: space-between;
    align-items: center;

    .status-indicator {
      display: flex;
      align-items: center;
      gap: 8px;
      font-weight: 500;

      .dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        animation: pulse 1s infinite;
      }

      &.status-idle .dot {
        background: $info-color;
      }

      &.status-running .dot {
        background: $warning-color;
      }

      &.status-success .dot {
        background: $success-color;
      }

      &.status-error .dot {
        background: $error-color;
      }
    }

    .action-buttons {
      display: flex;
      gap: 12px;
    }
  }
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.loading-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;

  .loading-spinner {
    text-align: center;
    color: white;

    .spinner {
      width: 50px;
      height: 50px;
      border: 4px solid rgba(255, 255, 255, 0.3);
      border-top: 4px solid white;
      border-radius: 50%;
      animation: spin 1s linear infinite;
      margin: 0 auto 20px;
    }

    p {
      font-size: 14px;
      margin: 0;
    }
  }
}

@keyframes spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

:deep(.el-button) {
  border-radius: 4px;
  font-weight: 500;
  transition: all 0.3s ease;

  &:hover {
    transform: translateY(-2px);
  }
}

:deep(.el-progress__bar) {
  animation: progress-animation 0.3s ease;
}

@keyframes progress-animation {
  0% {
    width: 0;
  }
}
</style>

/**
 * Aeternova API 客户端
 * 提供前端与后端 Hermes Agent 服务的通信
 */

import axios, { AxiosInstance, AxiosRequestConfig } from 'axios'

interface StartupConfig {
  config?: Record<string, any>
  async_mode?: boolean
}

interface StartupResponse {
  request_id: string
  status: 'started' | 'completed' | 'failed'
  message: string
  progress?: Record<string, any>
  result?: Record<string, any>
}

interface TaskStatus {
  request_id: string
  status: 'running' | 'completed' | 'failed'
  start_time: string
  agent_status?: Record<string, any>
  result?: Record<string, any>
}

interface HealthCheckResponse {
  status: 'healthy'
  service: string
  timestamp: string
}

interface MetricsResponse {
  active_connections: number
  active_tasks: number
  completed_tasks: number
  failed_tasks: number
}

class AeternoveAPI {
  private api: AxiosInstance
  private baseURL: string

  constructor(baseURL: string = '/api/v1') {
    this.baseURL = baseURL
    this.api = axios.create({
      baseURL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json'
      }
    })

    // 请求拦截器
    this.api.interceptors.request.use(
      (config) => {
        const token = localStorage.getItem('auth_token')
        if (token) {
          config.headers.Authorization = `Bearer ${token}`
        }
        return config
      },
      (error) => Promise.reject(error)
    )

    // 响应拦截器
    this.api.interceptors.response.use(
      (response) => response.data,
      (error) => {
        if (error.response?.status === 401) {
          // 清除认证令牌并重定向到登录
          localStorage.removeItem('auth_token')
          window.location.href = '/startup'
        }
        return Promise.reject(error)
      }
    )
  }

  // ==================== 冷启动 API ====================

  /**
   * 触发系统冷启动
   */
  async startup(config?: StartupConfig): Promise<StartupResponse> {
    return this.api.post('/startup', config)
  }

  /**
   * 获取冷启动任务状态
   */
  async getStartupStatus(requestId: string): Promise<TaskStatus> {
    return this.api.get(`/startup/${requestId}/status`)
  }

  /**
   * 获取冷启动进度流
   */
  async getStartupProgressStream(requestId: string): Promise<ReadableStream<any>> {
    const response = await fetch(`${this.baseURL}/startup/${requestId}/progress`, {
      headers: {
        Authorization: `Bearer ${localStorage.getItem('auth_token') || ''}`
      }
    })
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`)
    }

    return response.body!
  }

  // ==================== 健康检查与监控 ====================

  /**
   * 系统健康检查
   */
  async healthCheck(): Promise<HealthCheckResponse> {
    return this.api.get('/health')
  }

  /**
   * 获取系统指标
   */
  async getMetrics(): Promise<MetricsResponse> {
    return this.api.get('/metrics')
  }

  // ==================== Agent 管理 ====================

  /**
   * 扫描所有 Agent
   */
  async scanAgents(): Promise<any[]> {
    return this.api.get('/agents/scan')
  }

  /**
   * 获取已连接的 Agent 列表
   */
  async getConnectedAgents(): Promise<any[]> {
    return this.api.get('/agents/connected')
  }

  /**
   * 连接到指定 Agent
   */
  async connectAgent(agentId: string): Promise<any> {
    return this.api.post(`/agents/${agentId}/connect`)
  }

  /**
   * 调用 Agent 的工具
   */
  async callAgentTool(agentId: string, toolName: string, params: any): Promise<any> {
    return this.api.post(`/agents/${agentId}/tools/${toolName}`, params)
  }

  // ==================== 通用方法 ====================

  /**
   * GET 请求
   */
  async get<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    return this.api.get<T, T>(url, config)
  }

  /**
   * POST 请求
   */
  async post<T>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    return this.api.post<T, T>(url, data, config)
  }

  /**
   * PUT 请求
   */
  async put<T>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    return this.api.put<T, T>(url, data, config)
  }

  /**
   * DELETE 请求
   */
  async delete<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    return this.api.delete<T, T>(url, config)
  }
}

// 创建全局 API 实例
const apiClient = new AeternoveAPI(
  import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'
)

export default apiClient
export type { StartupConfig, StartupResponse, TaskStatus, HealthCheckResponse, MetricsResponse }

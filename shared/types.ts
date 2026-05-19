export interface AIAgent {
  id: string
  name: string
  code: string
  level: '集团' | '公司' | '部门'
  role: '执行员' | '协调员' | '分析师' | '管理员' | '自定义'
  capabilities: string[]
  skills: string[]
  status: '启用' | '停用' | '注销'
  tenantId?: string
  createdAt: string
  updatedAt: string
}

export interface Goal {
  id: string
  name: string
  description?: string
  targetValue: number
  deadlineStart: string
  deadlineEnd: string
  responsiblePerson: string
  level: '集团' | '公司' | '部门' | 'AI'
  type: string
  progress: number
  status: '草稿' | '执行中' | '已完成' | '已关闭'
  tenantId?: string
}

export interface Ticket {
  id: string
  code: string
  source: '人类指令' | 'AI决策' | '系统操作'
  type: '任务' | '审批' | '查询' | '通知'
  content: string
  executor: string
  status: '创建' | '执行中' | '待验证' | '已完成' | '归档'
  result?: string
  relatedGoal?: string
  tenantId?: string
}

export interface KnowledgeItem {
  id: string
  title: string
  content: string
  level: '集团' | '公司' | '部门' | '个人'
  tags: string[]
  version: number
  creator: string
  sourceType: string
  tenantId?: string
}

export interface Budget {
  id: string
  level: '集团' | '公司' | '部门' | 'AI'
  type: string
  totalAmount: number
  usedAmount: number
  alertThreshold: number
  overrunPolicy: '预警' | '阻断'
  organization: string
  effectiveStart: string
  effectiveEnd: string
  tenantId?: string
}

export interface Company {
  id: string
  name: string
  code: string
  status: '启用' | '停用' | '注销'
  dataSpaceId: string
  tenantId?: string
}

export interface OrgNode {
  id: string
  name: string
  level: '集团' | '公司' | '部门'
  parentId?: string
  positions?: string[]
  members?: string[]
  status: '启用' | '停用'
  tenantId?: string
}

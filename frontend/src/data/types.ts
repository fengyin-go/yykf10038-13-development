/** 纯前端数据层的公共类型：与全栈版后端返回的结构保持一致，换回后端时页面不用改。 */

export type EntryRow = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  [field: string]: string | number | boolean
}

export type ModuleMeta = {
  key: string
  name: string
  entity: string
  desc: string
  fields: string[]
  statuses: string[]
  actions: string[]
  actionTargets: Record<string, string>
  metrics: string[]
}

export type PageResult = {
  items: EntryRow[]
  total: number
  page: number
  size: number
}

export type ActionResult = {
  ok: boolean
  message: string
}

export type OverviewResult = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}

// --- 线索交接与取证 ---

export type EvidenceProgress = {
  总块数: number
  已收块数: number
  已收分片: number[]
  缺失分片: number[]
  完成: boolean
}

export type EvidenceDisposal = {
  时间: string
  单位: string
  经办人: string
  说明: string
}

export type EvidenceItem = {
  id: number
  证据编号: string
  线索ID: number
  线索编号: string
  路线ID: number
  路线名称?: string
  现场: string
  材料名称: string
  原件指纹: string
  原队: string
  取证时间: string
  材料归属: string
  取证经办人: string
  当前保管单位: string
  状态: string
  上传进度: EvidenceProgress
  采纳: boolean
  回巡护备查: boolean
  采纳待补: boolean
  处置去向: EvidenceDisposal[]
  交接回执?: string | null
  接手单位?: string | null
  接手经办人?: string | null
  对应现场?: string
}

export type ReceiptItem = {
  回执编号: string
  线索ID: number
  线索编号: string
  移交方: string
  接手单位: string
  接手经办人: string
  接手时间: string
  回执状态: string
  反馈签办人: string | null
  反馈单位: string | null
  反馈时间: string | null
  证据出处: Record<string, unknown>[]
  办结采纳材料: number[]
}

export type CredentialItem = {
  凭据号: string
  证据ID: number
  证据编号?: string
  单位: string
  经办人: string
  用途: string
  状态: string
  签发时间: string
  回执编号?: string | null
}

export type ClueHandoverDetail = {
  线索ID: number
  线索编号: string
  线索状态: string
  线索状态说明: string
  移交单位: string
  责任单位: string | null
  责任经办人: string | null
  接手回执: ReceiptItem | null
  取证材料: EvidenceItem[]
  续传凭据: CredentialItem[]
  未传完材料: EvidenceItem[]
  反馈权限: { 允许单位: string; 允许经办人: string; 依据: string } | null
}

export type RouteEvidence = {
  路线ID: number
  路线名称: string
  覆盖区域: string
  取证材料: EvidenceItem[]
  未传完照片: EvidenceItem[]
  办结回巡护备查: EvidenceItem[]
  回执索引: {
    线索ID: number
    线索编号: string
    回执编号: string
    接手单位: string
    接手经办人: string
  }[]
}

export type ClueAudit = {
  线索ID: number
  线索编号: string
  实际签办人: string | null
  反馈责任单位: string | null
  接手经办人: string | null
  证据原队: string[]
  证据清单: Record<string, unknown>[]
  审计事件: { id: number; 事件: string; 单位: string; 经办人: string; 时间: string; 详情: string }[]
}

export type HandoverResponse<T> = {
  ok: boolean
  message: string
  status: number
  data: T
}

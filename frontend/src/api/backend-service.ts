import { request, requestHandover } from './client'
import { moduleMeta } from '@/data/modules'
import type {
  ActionResult,
  ClueAudit,
  ClueHandoverDetail,
  EntryRow,
  HandoverResponse,
  OverviewResult,
  PageResult,
  RouteEvidence,
} from '@/data/types'

export { moduleMeta }

export async function listEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<PageResult> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}?${query}`)
  if (!response.ok) throw new Error('业务数据读取失败')
  return await response.json()
}

export async function createEntry(
  key: string,
  values: Record<string, string>,
): Promise<ActionResult> {
  const response = await request(`/api/${key}`, {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
  return await response.json()
}

export async function runAction(
  key: string,
  id: number,
  action: string,
  actor?: { unit: string; operator: string },
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/actions`, {
    method: 'POST',
    body: JSON.stringify({ action, ...(actor ?? {}) }),
  })
  return await response.json()
}

export async function downloadEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<void> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}/export?${query}`)
  if (!response.ok) throw new Error('业务数据导出失败')
  const url = URL.createObjectURL(await response.blob())
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${key}.csv`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export async function loadOverview(): Promise<OverviewResult> {
  const response = await request('/api/overview')
  if (!response.ok) throw new Error('运营概览读取失败')
  return await response.json()
}

// --- 跨模块联动 API ---

export async function loadCrossDashboard(): Promise<any> {
  const response = await request('/api/cross/dashboard')
  if (!response.ok) throw new Error('跨模块看板读取失败')
  return await response.json()
}

export async function loadRouteObservations(routeId: number): Promise<any> {
  const response = await request(`/api/cross/route/${routeId}/observations`)
  if (!response.ok) throw new Error('路线关联观测加载失败')
  return await response.json()
}

export async function loadRouteIllegalClues(routeId: number): Promise<any> {
  const response = await request(`/api/cross/route/${routeId}/illegal-clues`)
  if (!response.ok) throw new Error('路线关联线索加载失败')
  return await response.json()
}

export async function loadReportSummary(reportId: number): Promise<any> {
  const response = await request(`/api/cross/report/${reportId}/summary`)
  if (!response.ok) throw new Error('报告汇总加载失败')
  return await response.json()
}

// --- 线索交接：接手回执、取证出处、续传与反馈权限 ---

export async function loadClueHandover(
  clueId: number,
): Promise<HandoverResponse<ClueHandoverDetail>> {
  const { body } = await requestHandover<HandoverResponse<ClueHandoverDetail>>(
    `/api/handover/clues/${clueId}`,
  )
  return body
}

export async function acceptHandover(
  clueId: number,
  payload: { unit: string; operator: string; evidence_ids?: number[]; fingerprints?: string[] },
): Promise<{ body: HandoverResponse<ClueHandoverDetail | null>; httpStatus: number }> {
  return await requestHandover<HandoverResponse<ClueHandoverDetail | null>>(
    `/api/handover/clues/${clueId}/accept`,
    { method: 'POST', body: JSON.stringify(payload) },
  )
}

export async function registerEvidence(
  clueId: number,
  payload: { unit: string; operator: string; values: Record<string, unknown> },
): Promise<{ body: HandoverResponse<any> & { reused?: boolean }; httpStatus: number }> {
  return await requestHandover(
    `/api/handover/clues/${clueId}/evidence`,
    { method: 'POST', body: JSON.stringify(payload) },
  )
}

export async function approveSupplement(
  clueId: number,
  evidenceId: number,
  payload: { unit: string; operator: string; reason?: string },
): Promise<{ body: HandoverResponse<any>; httpStatus: number }> {
  return await requestHandover(
    `/api/handover/clues/${clueId}/evidence/${evidenceId}/supplement`,
    { method: 'POST', body: JSON.stringify(payload) },
  )
}

export async function uploadChunk(
  clueId: number,
  evidenceId: number,
  token: string,
  index: number,
): Promise<{ body: HandoverResponse<any>; httpStatus: number }> {
  return await requestHandover(
    `/api/handover/clues/${clueId}/evidence/${evidenceId}/upload`,
    { method: 'POST', body: JSON.stringify({ token, index }) },
  )
}

export async function confirmClueFeedback(
  clueId: number,
  payload: { unit: string; operator: string; material_ids?: number[]; remark?: string },
): Promise<{ body: HandoverResponse<any>; httpStatus: number }> {
  return await requestHandover(
    `/api/handover/clues/${clueId}/feedback`,
    { method: 'POST', body: JSON.stringify(payload) },
  )
}

export async function loadRouteEvidence(
  routeId: number,
): Promise<HandoverResponse<RouteEvidence>> {
  const { body } = await requestHandover<HandoverResponse<RouteEvidence>>(
    `/api/handover/routes/${routeId}/evidence`,
  )
  return body
}

export async function loadClueAudit(clueId: number): Promise<HandoverResponse<ClueAudit>> {
  const { body } = await requestHandover<HandoverResponse<ClueAudit>>(
    `/api/handover/clues/${clueId}/audit`,
  )
  return body
}

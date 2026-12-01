/** 统一请求封装：拼后端地址、抛网络错误、给页脚留一句可读的说明。 */
const API_BASE = import.meta.env.VITE_API_BASE ?? ''

export function request(path: string, init?: RequestInit): Promise<Response> {
  const url = path.startsWith('http') ? path : `${API_BASE}${path}`
  return fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  }).catch((error: unknown) => {
    const detail = error instanceof Error ? error.message : '请求未送达'
    throw new Error(`接口请求失败：${detail}`)
  })
}

export async function fetchJson<T>(path: string): Promise<T> {
  const response = await request(path)
  if (!response.ok) {
    throw new Error(`接口返回 ${response.status}，数据未更新`)
  }
  return (await response.json()) as T
}

/**
 * 交接接口会把业务拒绝原因放在响应体里（403/409 等），页面需要读出来展示，
 * 不能简单吞掉。这里返回解析后的 JSON，并附带 HTTP 状态。
 */
export async function requestHandover<T>(
  path: string,
  init?: RequestInit,
): Promise<{ body: T; httpStatus: number }> {
  const response = await request(path, init)
  const body = (await response.json()) as T
  return { body, httpStatus: response.status }
}

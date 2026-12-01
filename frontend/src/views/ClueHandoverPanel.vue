<template>
  <section class="handover-panel" data-testid="clue-handover-panel">
    <header class="page-head">
      <div>
        <h3>线索接手回执与巡护路线取证</h3>
        <p class="page-desc">
          接手单位签收后生成回执；责任随回执转移，证据的原队、取证时间和材料归属保持不变。
        </p>
      </div>
      <div class="page-actions">
        <button class="btn" type="button" @click="reloadDetail">刷新台账</button>
        <button class="btn" type="button" @click="reloadAudit">回看签办人与原队</button>
      </div>
    </header>

    <form class="filter-bar" @submit.prevent="reloadDetail">
      <label class="filter-item">
        <span>线索ID</span>
        <input v-model.number="clueId" data-testid="handover-clue-id" type="number" min="1" />
      </label>
      <label class="filter-item">
        <span>办理单位</span>
        <input v-model="unit" data-testid="handover-unit" placeholder="如 东队 / 西队" />
      </label>
      <label class="filter-item">
        <span>经办人</span>
        <input v-model="operator" data-testid="handover-operator" placeholder="如 东队·赵敏" />
      </label>
      <button class="btn" type="submit" data-testid="handover-load">加载台账</button>
    </form>

    <p v-if="message" :class="ok ? 'hint-text' : 'error-text'" data-testid="handover-message">
      {{ message }}
    </p>

    <template v-if="detail">
      <div class="stat-row">
        <article class="stat-card">
          <span class="stat-label">线索状态</span>
          <strong class="stat-value">{{ detail.线索状态 }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">责任单位</span>
          <strong class="stat-value">{{ detail.责任单位 ?? '未接手' }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">接手回执</span>
          <strong class="stat-value">{{ detail.接手回执?.回执编号 ?? '—' }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">未传完材料</span>
          <strong class="stat-value">{{ detail.未传完材料.length }}</strong>
        </article>
      </div>

      <div class="page-actions handover-actions">
        <button class="btn primary" type="button" data-testid="handover-accept" @click="accept">
          办理接手回执
        </button>
        <button class="btn" type="button" data-testid="handover-feedback" @click="submitFeedback">
          确认反馈（仅接手单位经办人）
        </button>
        <button class="btn ghost" type="button" data-testid="handover-register" @click="registerOriginal">
          补登同一原件（沿用原取证号）
        </button>
      </div>

      <section v-if="detail.接手回执" class="cross-section">
        <h4>线索接手回执</h4>
        <dl class="handover-receipt">
          <div><dt>回执编号</dt><dd>{{ detail.接手回执.回执编号 }}</dd></div>
          <div><dt>移交方</dt><dd>{{ detail.接手回执.移交方 }}</dd></div>
          <div><dt>接手单位</dt><dd>{{ detail.接手回执.接手单位 }}</dd></div>
          <div><dt>接手经办人</dt><dd>{{ detail.接手回执.接手经办人 }}</dd></div>
          <div><dt>接手时间</dt><dd>{{ detail.接手回执.接手时间 }}</dd></div>
          <div><dt>回执状态</dt><dd>{{ detail.接手回执.回执状态 }}</dd></div>
          <div><dt>反馈签办人</dt><dd>{{ detail.接手回执.反馈签办人 ?? '—' }}</dd></div>
        </dl>
        <p class="page-desc">
          证据出处：
          <span v-for="row in detail.接手回执.证据出处" :key="String(row.证据编号)" class="legend-item">
            {{ row.证据编号 }} / 原队 {{ row.原队 }} / {{ row.取证时间 }} / 归属 {{ row.材料归属 }}
          </span>
        </p>
      </section>

      <section class="cross-section">
        <h4>取证材料与续传</h4>
        <table class="data-table">
          <thead>
            <tr>
              <th>证据编号</th><th>材料</th><th>原队</th><th>取证时间</th>
              <th>材料归属</th><th>当前保管</th><th>状态</th><th>进度</th><th>续传</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in detail.取证材料" :key="row.id" :data-testid="`evidence-${row.id}`">
              <td>{{ row.证据编号 }}</td>
              <td>{{ row.材料名称 }}</td>
              <td>{{ row.原队 }}</td>
              <td>{{ row.取证时间 }}</td>
              <td>{{ row.材料归属 }}</td>
              <td>{{ row.当前保管单位 }}</td>
              <td>{{ row.状态 }}<span v-if="row.回巡护备查" class="badge">已回巡护备查</span></td>
              <td>{{ row.上传进度.已收块数 }}/{{ row.上传进度.总块数 }}</td>
              <td class="row-actions">
                <button
                  v-for="index in row.上传进度.缺失分片"
                  :key="index"
                  class="link"
                  type="button"
                  :data-testid="`upload-${row.id}-${index}`"
                  @click="resume(row, index)"
                >
                  传分片{{ index }}
                </button>
                <span v-if="!row.上传进度.缺失分片.length">—</span>
              </td>
            </tr>
          </tbody>
        </table>
      </section>

      <section class="cross-section">
        <h4>续传凭据</h4>
        <table class="data-table">
          <thead><tr><th>凭据号</th><th>证据</th><th>单位</th><th>经办人</th><th>用途</th><th>状态</th></tr></thead>
          <tbody>
            <tr v-for="row in detail.续传凭据" :key="row.凭据号">
              <td>{{ row.凭据号 }}</td>
              <td>{{ row.证据编号 }}</td>
              <td>{{ row.单位 }}</td>
              <td>{{ row.经办人 }}</td>
              <td>{{ row.用途 }}</td>
              <td>{{ row.状态 }}</td>
            </tr>
          </tbody>
        </table>
        <p class="page-desc">
          反馈权限依据：{{ detail.反馈权限 ? `${detail.反馈权限.允许单位} / ${detail.反馈权限.允许经办人}（${detail.反馈权限.依据}）` : '尚未生成接手回执，任何单位都不能确认反馈' }}
        </p>
      </section>
    </template>

    <section v-if="audit" class="cross-section" data-testid="handover-audit">
      <h4>签办与原队回查 · {{ audit.线索编号 }}</h4>
      <p>
        实际签办人：{{ audit.实际签办人 ?? '—' }}；反馈责任单位：{{ audit.反馈责任单位 ?? '—' }}；
        证据原队：{{ audit.证据原队.join('、') || '—' }}
      </p>
      <table class="data-table">
        <thead><tr><th>时间</th><th>事件</th><th>单位</th><th>经办人</th><th>详情</th></tr></thead>
        <tbody>
          <tr v-for="event in audit.审计事件" :key="event.id">
            <td>{{ event.时间 }}</td>
            <td>{{ event.事件 }}</td>
            <td>{{ event.单位 }}</td>
            <td>{{ event.经办人 }}</td>
            <td>{{ event.详情 }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section v-if="routeView" class="cross-section" data-testid="route-evidence">
      <h4>巡护路线取证回查 · {{ routeView.路线名称 }}</h4>
      <p class="page-desc">
        未传完照片 {{ routeView.未传完照片.length }} 份；办结回巡护备查 {{ routeView.办结回巡护备查.length }} 份。
      </p>
      <table class="data-table">
        <thead><tr><th>证据编号</th><th>现场</th><th>原队</th><th>接手回执</th><th>接手单位</th><th>状态</th></tr></thead>
        <tbody>
          <tr v-for="row in routeView.取证材料" :key="row.id">
            <td>{{ row.证据编号 }}</td>
            <td>{{ row.现场 }}</td>
            <td>{{ row.原队 }}</td>
            <td>{{ row.交接回执 ?? '—' }}</td>
            <td>{{ row.接手单位 ?? '—' }}</td>
            <td>{{ row.状态 }}<span v-if="row.回巡护备查" class="badge">备查</span></td>
          </tr>
        </tbody>
      </table>
    </section>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

import {
  acceptHandover,
  approveSupplement,
  confirmClueFeedback,
  loadClueAudit,
  loadClueHandover,
  loadRouteEvidence,
  registerEvidence,
  uploadChunk,
} from '@/api/backend-service'
import type {
  ClueAudit,
  ClueHandoverDetail,
  EvidenceItem,
  RouteEvidence,
} from '@/data/types'

const props = defineProps<{ initialClueId?: number; initialRouteId?: number }>()

const clueId = ref(props.initialClueId ?? 2)
const routeId = ref(props.initialRouteId ?? 3)
const unit = ref('')
const operator = ref('')
const detail = ref<ClueHandoverDetail | null>(null)
const audit = ref<ClueAudit | null>(null)
const routeView = ref<RouteEvidence | null>(null)
const message = ref('')
const ok = ref(true)

function note(text: string, success = true) {
  message.value = text
  ok.value = success
}

async function reloadDetail() {
  try {
    const body = await loadClueHandover(Number(clueId.value))
    detail.value = body.ok ? body.data : null
    if (!body.ok) note(body.message, false)
    if (props.initialRouteId !== undefined) {
      const route = await loadRouteEvidence(Number(routeId.value))
      routeView.value = route.ok ? route.data : null
    }
  } catch (error) {
    note(error instanceof Error ? error.message : '交接台账读取失败', false)
  }
}

async function reloadAudit() {
  try {
    const body = await loadClueAudit(Number(clueId.value))
    audit.value = body.ok ? body.data : null
    if (!body.ok) note(body.message, false)
  } catch (error) {
    note(error instanceof Error ? error.message : '回查失败', false)
  }
}

function requireActor(): boolean {
  if (!unit.value.trim() || !operator.value.trim()) {
    note('请先填写办理单位和经办人', false)
    return false
  }
  return true
}

async function accept() {
  if (!requireActor()) return
  const { body, httpStatus } = await acceptHandover(Number(clueId.value), {
    unit: unit.value.trim(),
    operator: operator.value.trim(),
    evidence_ids: detail.value?.取证材料.map((row) => row.id) ?? [],
    fingerprints: detail.value?.取证材料.map((row) => row.原件指纹) ?? [],
  })
  note(body.message, httpStatus < 400)
  await reloadDetail()
}

async function resume(row: EvidenceItem, index: number) {
  if (!requireActor()) return
  const credential = detail.value?.续传凭据.find(
    (item) => item.证据ID === row.id && item.单位 === unit.value.trim() && item.状态 === '有效',
  )
  if (!credential) {
    note(`「${unit.value}」没有该证据的有效续传凭据，不能续传`, false)
    return
  }
  const { body, httpStatus } = await uploadChunk(Number(clueId.value), row.id, credential.凭据号, index)
  note(body.message, httpStatus < 400)
  await reloadDetail()
}

async function registerOriginal() {
  if (!requireActor()) return
  const target = detail.value?.取证材料[0]
  if (!target) {
    note('没有可补登的取证材料', false)
    return
  }
  const { body, httpStatus } = await registerEvidence(Number(clueId.value), {
    unit: unit.value.trim(),
    operator: operator.value.trim(),
    values: { 原件指纹: target.原件指纹, 材料名称: target.材料名称, 总块数: target.上传进度.总块数 },
  })
  note(body.message, httpStatus < 400)
  await reloadDetail()
}

async function submitFeedback() {
  if (!requireActor()) return
  const ready = (detail.value?.取证材料 ?? []).filter((row) => row.状态 === '已上传')
  if (!ready.length) {
    note('没有可采纳的已上传材料', false)
    return
  }
  const { body, httpStatus } = await confirmClueFeedback(Number(clueId.value), {
    unit: unit.value.trim(),
    operator: operator.value.trim(),
    material_ids: ready.map((row) => row.id),
  })
  note(body.message, httpStatus < 400)
  await reloadDetail()
  await reloadAudit()
}

watch(() => props.initialClueId, (value) => {
  if (value !== undefined) {
    clueId.value = value
    void reloadDetail()
  }
})

onMounted(async () => {
  await reloadDetail()
  if (props.initialRouteId !== undefined) {
    const route = await loadRouteEvidence(Number(routeId.value))
    routeView.value = route.ok ? route.data : null
  }
})
</script>

<style scoped>
.handover-panel { margin-top: 24px; border-top: 1px solid var(--border); padding-top: 12px; }
.handover-panel h3, .handover-panel h4 { margin: 10px 0; }
.handover-actions { margin: 8px 0 12px; }
.handover-receipt { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px 16px; margin: 0 0 8px; }
.handover-receipt dt { color: var(--muted); font-size: 12px; }
.handover-receipt dd { margin: 2px 0 0; font-size: 13px; }
.badge { margin-left: 6px; padding: 1px 6px; border-radius: 8px; background: #dcfce7; color: #166534; font-size: 11px; }
.hint-text { color: #166534; }
</style>

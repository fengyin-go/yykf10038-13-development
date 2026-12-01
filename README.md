# 生态巡护协同台

保护站、巡护员和管理局协同记录巡护路线、上报动植物观测、跟踪违法线索、评估栖息地变化并进行年度统计归档。

这是一个前后端分离的管理平台：前端 Vue 3 + Vite + TypeScript，后端 FastAPI（Python）。
两边各自独立启动，前端 dev server 已关掉自动打开页面，启动后按终端打印的地址手工打开。

## 目录结构

```text
.
├── frontend/                 Vue 3 + Vite + TypeScript 前端
│   ├── src/views/WorkbenchView.vue|tsx  全部模块共享工作台
│   ├── src/data/modules.ts              18个业务模块配置
│   ├── src/api/              统一请求封装
│   └── vite.config.ts        dev server 配置（open: false）
├── backend/                  FastAPI（Python） 后端
│   ├── app/routers/resource.py  通用查询/导出/登记/动作接口
│   ├── app/services/<key>.py    每个模块独立领域逻辑
│   ├── app/services/base.py     共享服务骨架
│   └── app/store.py          内存数据仓库与示例数据
├── .gitignore
└── docker-compose.yml
```

## 启动

### 后端

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh
```

健康检查：`curl http://127.0.0.1:8000/api/health`

### 前端

```bash
cd frontend
npm ci
npm run dev
```

前端默认监听 `http://127.0.0.1:5173/`，dev server 不会自动打开浏览器，
需要自己访问。`/api` 由 vite 代理到后端 `http://127.0.0.1:8000`。

## 业务模块

| 模块 | 目录 | 业务对象 | 主要字段 |
| --- | --- | --- | --- |
| 巡护路线 | `patrol_route` | 路线 | 路线名称、覆盖区域、路线长度 |
| 物种观测 | `observation` | 观测记录 | 观测物种、观测数量、发现位置 |
| 违法线索 | `illegal_clue` | 线索 | 线索编号、违法类型、发现地点 |
| 栖息地评估 | `habitat` | 评估记录 | 评估区域、植被覆盖率、水源情况 |
| 红外相机 | `camera_trap` | 相机 | 相机编号、安装位置、安装日期 |
| 样本采集 | `sample` | 样本 | 样本编号、样本类型、采集地点 |
| 突发事件 | `incident` | 事件 | 事件类型、发生地点、发生时间 |
| 社区共管 | `community` | 共管记录 | 社区名称、共管区域、共管事项 |
| 装备管理 | `equipment` | 装备 | 装备名称、型号规格、配备人员 |
| 培训管理 | `training` | 培训记录 | 培训主题、培训对象、培训日期 |
| 气象记录 | `meteorology` | 气象数据 | 记录站点、气温、降水量 |
| 防火监测 | `fire_prevention` | 监测记录 | 监测区域、监测方式、火险等级 |
| 访客管理 | `tourism` | 访客 | 访客姓名、到访日期、到访区域 |
| 科研合作 | `research` | 合作项目 | 项目名称、合作单位、研究方向 |
| 种质保存 | `seed_bank` | 保存记录 | 物种名称、采集地点、采集数量 |
| 资金使用 | `funding` | 资金单 | 资金编号、资金来源、拨付金额 |
| 年度报告 | `report` | 报告 | 报告年份、报告类型、报告内容 |
| 志愿者管理 | `volunteer` | 志愿者 | 姓名、专业背景、服务领域 |
| 疫病监测 | `disease` | 监测记录 | 监测物种、疑似症状、样本送检 |
| 植被恢复 | `restoration` | 恢复记录 | 恢复区域、恢复面积、种植物种 |

## 约定

- 全部模块共享`frontend/src/views/WorkbenchView.vue|tsx`和一套资源路由。
- 每个业务模块的领域逻辑位于 `backend/app/services/`。
- 列表接口统一返回 `{ items, total, page, size }`，动作接口统一返回 `{ ok, message }`。
- 状态流转只允许在 `app/services` 里改，路由层不做业务判断。

## 违法线索责任队移交与取证协同

`backend/app/services/clue_handover.py` 负责线索交接的领域逻辑，
`backend/app/routers/handover.py` 暴露 `/api/handover` 接口，违法线索页面
（`/illegal_clue`）底部有一个「线索接手回执与巡护路线取证」面板。

核心规则：

- **责任归属**：接手单位签收线索后生成`线索接手回执`（`JS-2026-xxxx`）。
  一条线索只有一张回执，重复接手返回 409。受理方必须是该线索证据之外的单位。
- **证据出处**：回执冻结每份证据的证据号、原件指纹、原队、取证时间与材料归属。
  接手只改变当前保管单位，不改证据号、原队和材料归属。
- **同一原件去重**：登记取证以原件指纹为幂等键。西队从原页补传、东队拿到的
  同一原件都沿用原取证号，不会另占证据号。
- **断线续传**：分片上传按「凭据号 + 证据号」写回原证据；移交前签发的西队凭据
  不因移交失效，接手时再为东队签发一张接手续传凭据，两队可各自续传。重复分片
  幂等忽略；越界分片、跨证据凭据、无凭据上传全部拒绝。
- **反馈权限**：只有回执上的接手单位**经办人**能确认反馈。其他单位（包括证据原队）
  的确认/修改请求一律拒绝；经通用动作接口 `POST /api/illegal_clue/{id}/actions`
  走同样校验，需带上 `unit` 和 `operator`。
- **办结回巡护**：办结采纳且已上传的材料标记为「回巡护备查」；仍在传输中的
  材料挂起，续传完成后自动归档，无需再点一次反馈。
- **可回查**：`GET /api/handover/clues/{id}/audit` 返回实际签办人、证据原队与
  完整审计事件；`GET /api/handover/routes/{id}/evidence` 按路线列出取证、
  未传完照片、接手回执索引和已回巡护备查的材料。

接口一览：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/handover/clues/{id}` | 线索交接台账（回执、材料、凭据、反馈权限） |
| GET | `/api/handover/clues/{id}/receipt` | 接手回执（含证据出处快照） |
| GET | `/api/handover/clues/{id}/feedback-permission?unit=&operator=` | 反馈权限判定 |
| POST | `/api/handover/clues/{id}/accept` | 接手单位签收并生成回执 |
| POST | `/api/handover/clues/{id}/evidence` | 登记取证（同一原件沿用原取证号） |
| POST | `/api/handover/clues/{id}/evidence/{eid}/supplement` | 签发补证/续传凭据 |
| GET/POST | `/api/handover/clues/{id}/evidence/{eid}/upload` | 查询进度 / 上传分片 |
| POST | `/api/handover/clues/{id}/feedback` | 接手单位经办人确认反馈 |
| GET | `/api/handover/clues/{id}/audit` | 回看实际签办人与证据原队 |
| GET | `/api/handover/routes/{id}/evidence` | 巡护路线取证与回执索引 |

示例数据准备在线索 `ILLE-2026-002`（id=2）：西队移交前获批补拍照片，只传到
2/4 分片就断线，凭据 `UP-WEST-0001` 仍有效。测试见
`backend/tests/test_clue_handover.py`。


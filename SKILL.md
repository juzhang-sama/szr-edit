---
name: szr-edit
description: 使用 OpenMontage、Remotion 和 FFmpeg 制作以人物口播为主、本地素材贴片增强的视频。用于需要完整保护主素材、理解本地素材、匹配口播语义、规划可解释节奏、制作字幕与画册式版式、按确认门调用可选 AI 素材并完成技术验收的剪辑任务；支持快速模式和精细模式。
---

# SZR Edit：口播增强剪辑

把本 Skill 作为单一入口，把 OpenMontage `hybrid` pipeline 作为项目状态机。不要另造 pipeline，也不要绕过其 director、checkpoint、review 或 Provider registry。

## 启动顺序

1. 运行 `scripts/环境诊断.py`，发现 OpenMontage、分析工具、Remotion、HyperFrames、FFmpeg 和可选 Provider。只报告密钥是否配置，绝不显示密钥值。
2. 选择 `通用口播增强` 或 `品牌故事` 预设，并向用户展示所有可修改项。
3. 生成 `workflow_contract.json`，等待用户确认。主素材策略默认 `protect_complete`；快速模式也不能跳过首次确认。
4. 在 OpenMontage 中初始化 `hybrid` 项目，打开 Backlot 作为只读观察面板。按 manifest 顺序读取每个 stage director。
5. 按下面的资源路由执行，并把每次批准后的工件保存为不可变快照。

## 按需读取

- 盘点、抽帧、人物与品牌识别：读取 [素材分析工作流](workflows/素材分析工作流.md)。
- 将口播与素材对应并找视觉缺口：读取 [口播语义匹配工作流](workflows/口播语义匹配工作流.md)。
- 决定切入、停留、版式、PiP 和转场：读取 [节奏决策工作流](workflows/节奏决策工作流.md)。
- 处理项目、AI、样片和交付审批：读取 [确认门工作流](workflows/确认门工作流.md)。
- 构建 Remotion 参数、渲染、FFmpeg 合流和 QA：读取 [渲染验收工作流](workflows/渲染验收工作流.md)。
- 需要理解工件关系时读取 [工件说明](references/工件说明.md)。
- 首次安装、跨电脑迁移或需要调用示例时读取 [使用与安装](references/使用与安装.md)。
- 环境或渲染失败时读取 [故障与回退](references/故障与回退.md)。
- 用户接受成片并希望复用偏好时，先生成偏好提案，再读取 [工件说明](references/工件说明.md) 中的偏好更新规则。

## 不变量

- 默认完整保留主素材画面、时序、停顿、气口和原声；贴片默认静音。
- 未经明确批准，不调用 AI 或付费服务。提案状态保持 `proposal_only_not_called`。
- 贴片默认 `contain`、no-upscale；禁止拉伸、裁切铺满、低清放大和模糊素材背景。
- 前三秒必须形成显式 `hook_plan`；要求视觉变化时，声明时刻必须与首个实际渲染窗口一致。
- 每个贴片必须声明素材职责、观众可见文案、内部选择理由、视觉章节、转场类型以及独立的 PiP 入场/出场时长。
- 同一视觉章节的连续贴片共享一次主素材全屏↔PiP 状态动画；主素材按全片时间同步播放，禁止在贴片切换时重启。
- 相邻贴片必须使用真实互补 crossfade 或明确回到主素材；转场手柄不计入有效停留。
- 品牌证据强制隐藏 PiP 和解释卡，媒体区与字幕安全区不得碰撞；字幕样式、单行字数和最大行数来自已确认契约。
- 品牌证据的完整 `render_window` 都是保护区；前后贴片即使有转场重叠，也不得让 PiP 提前进入或延迟退出。
- `title_first` 必须提供非空标题；有效贴片窗口必须完全位于匹配口播窗口内，只有转场手柄可以向外延伸。
- `visual_only` 不显示说明，`short_title` 只显示标题，`full_explanation` 必须提供显示文案；字幕时间轴必须递增、互不重叠且不超出成片。
- 版式、PiP、边框和说明字号随画布缩放；字幕安全区根据字号、行数和底边距计算，无法容纳时在渲染前停止。
- Remotion 负责确定性视觉合成；FFmpeg 负责探测、批准音轨的码流复制和技术验收。
- Provider、模型、runtime 或 composition mode 发生变化时，先沟通，再以相同 `(category, subject)` 追加 decision log。
- 技术通过不等于用户通过。用户实际观看最终成片前，checkpoint 保持 `awaiting_human`。
- 单个项目的修改只能自动形成 `project_only` 偏好提案；未经匹配的批准 ID，不得写入个人偏好。项目契约始终拥有最高覆盖优先级。

## AI 边界

只有 `visual_gap` 或用户确认的 `weak_match` 可以形成提案。先说明用途、真实性边界、Provider、模型、预计费用、时长和本地替代；批准后再读取工具声明的 Layer 3 skill 并调用。不得生成或伪造真实主角、真实门店、品牌历史或未经证实事件。

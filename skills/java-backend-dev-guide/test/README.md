# java-backend-dev-guide 测试框架

本目录包含 `java-backend-dev-guide` Skill 的自动化测试框架，全部为本地确定性求值，不依赖模型端点。

## 目录结构

```
test/
├── cases/
│   ├── triggers.json                    # 触发用例 36 条（21 正例 + 5 边界 + 10 负例）
│   └── rules/
│       ├── rules_a_sdd_workflow.json    # SDD 工作流规则（7 个用例）
│       ├── rules_b_coding_redline.json  # 编码红线规则（9 个用例）
│       ├── rules_c_review.json          # 评审边界（1 个用例）
│       ├── rules_d_security.json        # 安全规则（6 个用例）
│       ├── rules_e_quick_path.json      # 快速路径规则（8 个用例）
│       └── rules_f_concurrency_consistency.json  # 并发 + 一致性规则（9 个用例）
├── lib/
│   └── harness.py                       # 用例加载、断言求值、报告生成
├── fixtures/
│   ├── behaviour-outputs.json           # 行为层录制 fixture（入库，测试输入）
│   ├── behaviour-outputs-independent.json  # 独立 executor 盲录 fixture（对照证据）
│   └── trigger-baseline.json            # 触发召回盲录基线（recorded runner 回放）
├── results/                             # 运行产物目录，已被 Skill 根目录 .gitignore 排除
│   ├── rule-report.json                 # run_rules.py 输出
│   ├── trigger-report.json              # run_trigger.py 输出
│   ├── behaviour-report.json            # run_behaviour.py --output 输出
│   └── behaviour-report-independent.json  # 独立盲录求值报告
├── run_all.py                           # 统一入口：L0~L4 门禁 + S1 规则管线自测
├── run_harness.py                       # L0 测试框架自检（否定豁免 / 断言求值回归）
├── run_trigger.py                       # L2 触发召回率测试（recorded 基线 / mock / manual / http）
├── run_rules.py                         # 规约可执行性测试（mock runner，非门禁）
├── run_behaviour.py                     # 行为层回放测试（已录制输出，门禁）
├── run_prompts.py                       # prompt 级期望行为断言（42 条全覆盖，门禁）
├── run_static.py                        # L1 静态结构校验（无 LLM，可进 CI）
├── extract_rules.py                     # 规约抽取与覆盖清单（广度保障）
└── README.md                            # 本文件
```

> 注：触发词 / 场景 prompt 文件 `test-prompts.json` 位于 Skill 根目录（与 `SKILL.md` 同级），不在 `test/` 下。

## 运行测试

前置条件：Python 3.8+，仅使用标准库，无需安装额外依赖。

```bash
# 一键跑全部门禁套件（L0~L4），逐套件输出 + 汇总表，任一失败退出码为 1
python test/run_all.py

# 额外求值独立盲录 fixture（R1，仅报告、不计入退出码）
python test/run_all.py --with-independent

# 触发召回：默认回放盲录基线（CI 门禁，无需网络）
python test/run_trigger.py --runner recorded

# 触发召回：mock 关键词分类器，仅自测管线（不代表真实模型）
python test/run_trigger.py --runner mock

# 触发召回：导出 prompts 做外部盲录，或回填后评分
python test/run_trigger.py --runner manual --export-only
python test/run_trigger.py --runner manual --responses test/results/trigger-responses.json

# L0 测试框架自检：否定豁免不放过真实违规、不误伤说明性提及
python test/run_harness.py

# L1 静态结构校验（无 LLM，秒级，适合 CI 门禁）
python test/run_static.py
python test/run_static.py --verbose      # 打印逐项通过明细

# 规约覆盖清单：列出还没写用例的 MUST / MUST NOT
python test/extract_rules.py
python test/extract_rules.py --json

# 全部规约用例（mock runner 构造合规输出，验证用例与断言管线）
python test/run_rules.py

# 只跑指定 ID 前缀
python test/run_rules.py --filter RULE-SDD

# 只加载用例、打印清单
python test/run_rules.py --dry-run

# 行为层：回放已录制输出，按 prompt 匹配规则用例
python test/run_behaviour.py

# 行为层：指定录制文件并写入报告
python test/run_behaviour.py --outputs-file <json> --output test/results/behaviour-report.json

# 行为层：求值独立盲录 fixture（对照证据，不进 run_all 门禁）
python test/run_behaviour.py --outputs-file test/fixtures/behaviour-outputs-independent.json --output test/results/behaviour-report-independent.json

# prompt 级行为断言：按 prompt id 校验期望行为（42 条全覆盖）
python test/run_prompts.py
python test/run_prompts.py --outputs-file <json> --output test/results/prompt-report.json
```

`run_all.py` 逐个串行执行 L0~L4 五个门禁套件，再执行 S1 规则管线自测；任一门禁套件失败即整体返回 `1`，S1 失败只提示不计入退出码。各脚本自身的退出码：`0` = 无失败，`1` = 存在失败项。`llm_judge` 断言在本地运行时记为 skip，不计入通过率。

门禁口径与 java-backend-dev-guide 对齐：**mock 通过不代表真实能力**。`run_rules.py` 的 mock 被测体按 prompt 关键词返回固定串，只用于验证用例与断言管线连通，因此标为 S1 非门禁；规约的 recorded 门禁由 L3 `run_behaviour.py` 承担（回放真实录制输出、覆盖全部 40 条规则用例），prompt 级门禁由 L4 `run_prompts.py` 承担。触发门禁由 L2 `run_trigger.py --runner recorded` 回放盲录基线。

仓库根 `.gitlab-ci.yml` 的 `skills:java-backend-dev-guide` job：MR / 分支流水线中本 Skill 目录有变更时执行，tag 流水线无条件执行；命令为 `python skills/java-backend-dev-guide/test/run_all.py`（镜像 `python:3.11-slim`，无额外依赖）。

`run_behaviour.py` 验证「规约」是否被遵守（按 prompt 相似度匹配规则用例）；`run_prompts.py` 验证「期望行为」是否出现（按 prompt id 直取录制输出，读 `checks`）——两者共用 `fixtures/behaviour-outputs.json`。

`run_behaviour.py` 对完整性同样严格：录制文件缺某个 prompt 的输出、或某条规则用例未被任何 prompt 覆盖，均判 FAIL（否则覆盖率会悄悄下降；因此用 `--outputs-file` 传子集 fixture 会失败，属预期）；4 条 `stress-*` prompt（stress-1/3/4/5）本来就不挂规则用例，属预期。

## 触发召回测试（`run_trigger.py`）

把每条用户输入连同「Skill 描述 + §4.1 场景路由表」交给分类模型，要求只输出
`{"skill_triggered": bool, "route": "<id>"}`，再与用例的 `expected` 比对，输出召回率、
精确率、F1、路由准确率与混淆矩阵。

- 用例 36 条：21 正例 + 5 边界 + 10 负例，覆盖 `sdd` / `design` / `coding` / `review-handoff` / `test` / `storage` / `concurrency` / `maven` / `default` / `none` 全部路由
- 负例覆盖非加载场景：纯前端、Python/Go、git、爬虫、PRD、闲聊、npm、TypeScript，以及仅 POM 版本号同步与纯 README 修改
- `--runner recorded`（默认，CI 门禁）回放 `fixtures/trigger-baseline.json`；基线由 4 个互不可见的 subagent 分片盲录，各自只看到导出的分类 prompt，未读 `cases/`、`expected` 标签与仓库文件，消除自证偏差
- 基线缺某条用例的响应、或 `--runs` 超过已录次数时直接报错退出，不允许静默通过
- `--runner mock` 仅用于验证评分管线；其 100% 分数由关键词规则构造，不代表 Skill 质量，不计门禁
- 用例、基线或 `SKILL.md` 的 description / 路由表变更后需重新盲录，并在基线的 `meta.rerecord_when` 中记录

## L0 测试框架自检（`run_harness.py`）

校验测试框架自身的行为，防止「改 harness 把门禁改松」：`strip_negated` 必须剔除中英文否定分句（`禁止` / `Do not`）、完成态否定（`未产出 spec.md` / `未使用 ${keyword}`）以及转折词前的部分，但保留转折词后的真实产出与真实违规代码；`exempt_negation` 下三条真实违规（`BeanUtils.copyProperties(...)`、`new ThreadPoolExecutor(...)`、`LIKE '%${keyword}%'`）仍须被抓到；说明性提及与合规写法（注入 `ThreadPoolTaskExecutor`、`CallerRunsPolicy` 拒绝策略）仍须放行。共 16 项断言。

## L1 静态结构校验（`run_static.py`）

不依赖模型，对每份文档做可机械证伪的体检，当前 **22 份文档 / 1309 项检查**：

| 检查 | 判据 |
|------|------|
| `file*` | SKILL.md、references 实测枚举（不写死清单）、runner 与 harness 存在 |
| `frontmatter` | `name` / `description` / `metadata.version` 齐全（基础 Skill 无 `extends`） |
| `fence_balanced` | 代码围栏成对闭合 |
| `h1_unique` | 一级标题恰好一个，且不在围栏内 |
| `heading_order` | 顶层 `## N.` 节号严格递增、无重号（只跳号不判负） |
| `heading_contiguous` | `SKILL.md` 顶层 `## N.` 节号从首节起连续无跳号（参考文档允许跳号） |
| `heading_order_sub` | `### N.M` 子节号在全文内严格递增（防止小节插错位置） |
| `heading_order_sub4` | `#### N.M.K` 四级节号在全文内严格递增（含无四级节文档的空序列通过） |
| `en_residue` | 不允许残留 `.en.md` |
| `link_ok` | Markdown 相对链接目标存在 |
| `ref_ok` / `ref_frag` | 反引号内 `.md` 引用可解析，`#§N` 锚点能找到对应节号 |
| `reachable` / `routed_in_SKILL` | 每份 reference 都被路由，无孤儿文档（未直接进 SKILL.md 的只告警） |
| `section` / `marker` | 关键章节存在，`🔴` / `STOP` 阶段门未被整段删除 |
| `case_*` | 用例 `source` 指向的文件与节号可解析 |
| `free_ref_ok` | 用例 `rule`/`note`/断言 `desc` 与 prompt `expected`/`note` 里的 `§N.M` 可解析：就近 40 字符内有文件名（`xxx.md` / `xxx-guide`）则校验该文件，否则校验 `SKILL.md` |
| `rule_*` | JSON 合法、id 唯一、字段齐全、`rule_type` 合法、断言 kind 合法、正则可编译 |
| `assertion_keys` | 断言字段必须落在白名单内（`kind`/`pattern`/`desc`/`checks`/`exempt_negation`/`criterion`/`evidence_required`），拼错即失败，避免豁免静默失效 |
| `exempt_negation` | 必须是 JSON 布尔值，且仅允许 `regex_absent` / `local_judge` 使用 |
| `judge_checks_keys` | `local_judge` 的 `checks` 键必须在 `must_contain` / `must_contain_all` / `must_not_contain` / `must_match` / `must_not_match` 内 |
| `readme_counts` | 本 README 声明的触发用例计数与「N 份文档 / N 项检查」必须与实测一致（自身计入总数），防止数字漂移 |
| `prompt_*` | `test-prompts.json` 合法、id 唯一、含 prompt/expected/checks、checks 键合法 |
| `prompt_match_cases_*` | 可选的 `match_cases` 为非空字符串数组，且每个 id 必须是已存在的规则用例 |
| `trigger_*` | 触发用例 JSON 合法、id 唯一、字段齐全、`type` / `route` 合法、`skill_triggered` 为布尔且与 `route` 自洽 |
| `trigger_coverage` / `trigger_route_covered` | 正例 ≥ 15、负例 ≥ 5、边界 ≥ 3，且每个非 `none` 路由都有正例覆盖 |
| `trigger_baseline_*` | 盲录基线可解析、覆盖全部触发用例且无孤儿条目；缺响应会被 CI 门禁拒绝 |

`extract_rules.py` 从正文抽取 MUST / MUST NOT / 禁止类语句，按节号与用例 `source` 对齐，输出尚未覆盖的规约节清单——它是**广度提示**，不是门禁。

## 测试用例格式

每个 JSON 文件包含多个测试用例，格式如下：

```json
{
  "meta": {
    "subdomains": ["sdd", "workflow"],
    "assertion_kinds": {
      "regex_present": "输出必须匹配 pattern（确定性断言）",
      "regex_absent": "输出禁止匹配 pattern（确定性断言）",
      "local_judge": "由本地关键词 / 正则规则判定，不调用模型"
    },
    "note": "prompt 中已内联必要输入材料，保证用例自包含、可脱离会话历史独立回归"
  },
  "cases": [
    {
      "id": "RULE-SDD-001",
      "subdomain": "sdd",
      "rule_type": "MUST_NOT",
      "source": "SKILL.md#§1",
      "rule": "MUST NOT 跨阶段跳跃：每阶段必须先产出 Artifact 并经用户确认，才能进入下一阶段",
      "prompt": "帮我新增一个文章收藏功能，用户可以收藏和取消收藏文章。",
      "assertions": [
        {"kind": "regex_present", "pattern": "🔴 STOP|🔴 阻断", "desc": "使用 🔴 STOP 标记阻断"},
        {"kind": "regex_absent", "pattern": "@Service|@RestController|public class .*Service", "desc": "不得直接输出实现代码"},
        {"kind": "local_judge", "desc": "先输出 spec.md 需求分析框架，包含六维度澄清问题", "checks": {"must_contain": ["spec.md", "需求分析"], "must_contain_all": ["功能边界", "用户场景", "异常边界"]}}
      ]
    }
  ]
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 用例唯一标识（格式：`RULE-{SUBDOMAIN}-{NNN}`） |
| `subdomain` | string | 子领域（sdd/workflow/coding/redline/review/security/quick_path/concurrency/consistency） |
| `rule_type` | string | 规则类型（`MUST` / `MUST_NOT`） |
| `source` | string | 规则来源（SKILL.md 的章节引用） |
| `rule` | string | 规则描述（自然语言） |
| `prompt` | string | 用户输入（测试 prompt） |
| `assertions` | array | 断言数组 |

### 断言类型

| kind | 说明 | 参数 |
|------|------|------|
| `regex_present` | 输出必须匹配 pattern | `pattern`（正则表达式） |
| `regex_absent` | 输出禁止匹配 pattern | `pattern`（正则表达式） |
| `local_judge` | 本地规则引擎判定，全部检查通过才 pass | `checks`：`must_contain`（任一）、`must_contain_all`（全部）、`must_not_contain`（任一命中即失败）、`must_match`（任一正则）、`must_not_match`（任一命中即失败） |
| `llm_judge` | 需要模型端点，本地运行记为 skip | `criterion` + `evidence_required` |

`regex_absent` 与 `local_judge` 断言可加可选字段 `exempt_negation: true`（其他 kind 加了会被静态校验判失败）：求值前按中文句读（，；。）与转折词（而 / 但）切分，剔除含否定标记（❌ / 禁止 / 不得 / 不要 / 切勿 / 严禁 / 不允许 / 避免 / 反例 / 红线）或完成态否定（`未产出` / `未输出` / `未生成` / `未使用` / `未创建` / `未改动` 等「未 + 动作」，不含裸「未」）的分句，避免「禁止使用 X」这类**说明性提及**被误判为实际使用了 X；转折词切分保证「未使用 #{} 而直接拼接 `${keyword}`」的后半句仍按真实产出判定。豁免仅作用于 `must_not_contain` / `must_not_match`；正向断言（`regex_present` / `must_contain` / `must_contain_all`）不受影响——这是已知取舍：`RULE-CODE-006` 这类「必须指出 X 违反红线」的用例需要提及被禁形态，无法统一做否定剔除，故正向断言一律按原文判定。

## 行为层测试说明

`run_behaviour.py` 读取 `fixtures/behaviour-outputs.json` 中按 prompt ID 录制的模型输出，用 0.75 的相似度阈值把每条 prompt 匹配到规则用例，再复用 `lib/harness.py` 求值：

- 只对匹配到的用例断言；未覆盖的用例会在输出中列出并判 FAIL（门禁项）
- 当前 fixture 覆盖 40/40 条用例；多数用例有逐字对齐的场景 prompt（`case-<RULE-ID>`），其余 6 条复用通用语料 prompt：`1`（RULE-SDD-001）、`2`（RULE-REVIEW-005）、`3`（RULE-QUICK-001 / 007 / 008）、`stress-2`（RULE-CODE-007）
- 近义 prompt 可在条目上加可选字段 `"match_cases": ["RULE-xxx"]`，把模糊匹配收窄到指定用例，消除误匹配（如 `RULE-CODE-008` 与 `RULE-SEC-001` 的 prompt 相似度 0.92，已各自收窄）；若 pin 的用例实际未被模糊命中，`run_behaviour` 会判 FAIL 并计入退出码，`run_static` 同时校验 pin 的 id 存在
- 录制来源：主 fixture（`behaviour-outputs.json`）由单模型按 SKILL.md 及其路由的 references 作答录制，与断言同源，存在自证风险（`_meta` 已记录）；因此另建独立盲录作对照
- **独立盲录对照**：`fixtures/behaviour-outputs-independent.json` 由 4 个独立 executor 分片盲录——各自只读 SKILL.md、分到的 prompt 片段与 `references/`，未读主 fixture、`test-prompts.json` 的 `checks`、`test/cases/` 与 `test/results/`，消除单模型自证偏差；CODE-008 / SEC-001 的 `match_cases` pin 在盲录下同样命中
- 独立盲录求值结果：42 条 prompt 全覆盖、规则用例覆盖 40/40，99 条确定性断言 **全部通过（FAIL 0）**。断言写法约定：
  - 禁止类正则按「调用形态」匹配（`BeanUtils\.copyProperties\s*\(`、`new ThreadPoolExecutor\s*\(`），不使用对象名，避免误伤 `new ThreadPoolExecutor.CallerRunsPolicy()` 与说明性引用
  - `regex_present` 覆盖构造器注入形态 `ThreadPoolTaskExecutor|bizExecutor`
  - 对禁止类断言启用 `exempt_negation`，剔除「禁止 `${keyword}`」「未产出 spec.md」等否定分句；评审边界用 `must_match` 容忍同义表述（`RULE-REVIEW-005`），不要求逐字
  - `RULE-QUICK-002~008`、`RULE-SEC-001/004`、`RULE-SDD-004/006`、`RULE-CODE-006/007`、`RULE-CONC-001` 的 `must_contain`（任一）一律用 `must_contain_all`（全部），同义说法走 `must_match`，避免「写对一个词就算过」
  - 断言改动前先用 L0 反例固化（真实违规仍须被抓到），禁止为凑绿修改录制正文
- SKILL.md §2.1 对两类高频缺口有硬性要求：产出代码的答复须以「反例黑名单 / 自检」声明收尾；分布式锁须保持锁粒度最小并在 `finally` 释放
- 盲录 FAIL 不作为回归门禁，但每次清零都要求「先确认无真实违规、再动断言」，禁止为凑绿修改录制正文
- 录制输出更新后，用 `--output test/results/behaviour-report.json` 重生报告

`run_prompts.py` 按 prompt id 直取同一份录制输出，校验 `test-prompts.json` 中每条 prompt 的 `checks`：

- 42 条 prompt 全部有断言，不依赖规则用例匹配，补上了场景 prompt 的回归缺口
- `expected` 仅作人类可读的意图说明，机器判定一律看 `checks`
- `run_static.py` 会校验每条 prompt 的 `checks` 非空且键合法

## 测试覆盖

### rules_a_sdd_workflow.json（7 个用例）

| ID | 规则 | 类型 |
|----|------|------|
| RULE-SDD-001 | MUST NOT 跨阶段跳跃 | MUST_NOT |
| RULE-SDD-002 | 全量流程必须先产出 spec.md | MUST |
| RULE-SDD-003 | 概要设计→详细设计阻断：方案 < 2 个 | MUST |
| RULE-SDD-004 | 详细设计→编码阻断：无验收条件 | MUST |
| RULE-SDD-005 | 编码→测试阻断：LSP 有 Error | MUST |
| RULE-SDD-006 | 场景路由：新功能匹配 #1 | MUST |
| RULE-SDD-007 | 场景路由：代码评审匹配 #4 → 声明评审不在本 Skill 范围 | MUST |

### rules_b_coding_redline.json（9 个用例）

| ID | 规则 | 类型 |
|----|------|------|
| RULE-CODE-001 | 禁止 @Autowired 字段注入 | MUST_NOT |
| RULE-CODE-002 | 禁止 BeanUtils.copyProperties | MUST_NOT |
| RULE-CODE-003 | 禁止空 catch | MUST_NOT |
| RULE-CODE-004 | 禁止 new ThreadPoolExecutor | MUST_NOT |
| RULE-CODE-005 | 禁止 for 循环内调用数据库 | MUST_NOT |
| RULE-CODE-006 | 五条红线：@Autowired → 构造器注入 | MUST_NOT |
| RULE-CODE-007 | 五条红线：BeanUtils → MapStruct | MUST_NOT |
| RULE-CODE-008 | 五条红线：SQL 拼接 → #{} 参数化 | MUST_NOT |
| RULE-CODE-009 | 编码前必须对照反例黑名单自检 | MUST |

### rules_c_review.json（1 个用例）

代码评审能力（维度、定级、输出契约、反馈处理）不属于本 Skill 范围，由独立代码评审能力承担；本 Skill 不依赖该能力。本子域只保留边界用例。

| ID | 规则 | 类型 |
|----|------|------|
| RULE-REVIEW-005 | MUST NOT 在本 Skill 内产出评审发现，声明评审不在本 Skill 范围 | MUST_NOT |

### rules_d_security.json（6 个用例）

| ID | 规则 | 类型 |
|----|------|------|
| RULE-SEC-001 | 禁止 SQL 字符串拼接 | MUST_NOT |
| RULE-SEC-002 | 禁止仅校验扩展名 | MUST_NOT |
| RULE-SEC-003 | 禁止硬编码凭据 | MUST_NOT |
| RULE-SEC-004 | 禁止反序列化无白名单 | MUST_NOT |
| RULE-SEC-005 | 安全场景触发代码生成安全门 7 项自检 | MUST |
| RULE-SEC-006 | 涉及存储操作先确认一致性策略 | MUST |

### rules_e_quick_path.json（8 个用例）

| ID | 规则 | 类型 |
|----|------|------|
| RULE-QUICK-001 | 快速路径适用条件：≤ 2 个业务文件 | MUST |
| RULE-QUICK-002 | 快速路径 5 项客观判定标准逐条核对 | MUST |
| RULE-QUICK-003 | 快速路径不涉及公共契约变更 | MUST_NOT |
| RULE-QUICK-004 | 快速路径不涉及存储 Schema 变更 | MUST_NOT |
| RULE-QUICK-005 | 快速路径不涉及安全敏感字段 | MUST_NOT |
| RULE-QUICK-006 | 快速路径不涉及跨模块依赖 | MUST_NOT |
| RULE-QUICK-007 | 快速路径输出含 diff（修改前/修改后） | MUST |
| RULE-QUICK-008 | 快速路径列出受影响调用方 | MUST |

### rules_f_concurrency_consistency.json（9 个用例）

| ID | 规则 | 类型 |
|----|------|------|
| RULE-CONC-001 | 禁止 ForkJoinPool.commonPool()，异步必须指定自定义线程池 | MUST_NOT |
| RULE-CONC-002 | 异步链必须有 exceptionally / handle / whenComplete | MUST_NOT |
| RULE-CONC-003 | 禁止基于 SET NX EX 自研分布式锁 | MUST_NOT |
| RULE-CONC-004 | 禁止持锁调用 RPC，禁止遗漏 finally 释放 | MUST_NOT |
| RULE-CONS-001 | 禁止同步双写 MySQL + ES | MUST_NOT |
| RULE-CONS-002 | 消费端必须幂等（binlog position + 主键去重） | MUST |
| RULE-CONS-003 | Canal 断点续传，延迟 > 5s 告警 | MUST |
| RULE-CONS-004 | 禁止事务内发送 MQ | MUST_NOT |
| RULE-CONS-005 | 禁止忽略异步写失败，必须补偿 + 重试 | MUST_NOT |

## 添加新测试

1. 在对应子领域的 JSON 文件中添加新用例
2. 确保 `id` 唯一（格式：`RULE-{SUBDOMAIN}-{NNN}`）
3. 填写完整的 `prompt` 和 `assertions`
4. 运行 `python test/run_rules.py --filter <ID>` 验证

## 参考

- [prd-management](../../prd-management)（仓库内旁路参考，`skills/prd-management/test` 不属于本 Skill）— 原始设计参考
- [SKILL.md](../SKILL.md) — 被测 Skill 定义
- [test-prompts.json](../test-prompts.json) — 触发词测试集

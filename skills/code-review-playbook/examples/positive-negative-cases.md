# 逐维度正反例（12 组）

> **Purpose**: L2 examples — calibrate finding output quality by contrasting bad findings against good findings
> **Source**: [SKILL.md](../SKILL.md)
> **Load when**: calibrating the quality of AI review output

Each group's "bad finding" is a real, common failure of AI review; calibrate output quality against its "good finding".

## 维度 1：正确性与业务逻辑

**Bad**：`建议注意边界条件的处理，增强代码健壮性。`
Cause: no location, no evidence, no trigger condition — the author can neither confirm the problem exists nor verify that the fix is complete.

**Good**：`OrderRefundService.java:67 [MAJOR][正确性] 空列表时 get(0) 抛 IndexOutOfBoundsException`
- Evidence: `return amounts.get(0);`
- Analysis: 无明细的退款单 amounts 为空列表，get(0) 必抛越界异常，退款流程整体中断
- Suggestion: 先判空——`if (amounts.isEmpty()) throw new BizException("退款明细为空");`

Why it works: location, evidence, trigger condition, impact scope, and remediation — all five elements present; a single finding is already an executable work item.

## 维度 2：设计与架构

**Bad**：`该类职责过多、耦合度高，建议遵循单一职责原则重构。`
Cause: terminology stacking — neither the specific responsibility nor the coupled objects are named, so the refactoring cannot even begin.

**Good**：`OrderController.java:88 [MAJOR][设计] Controller 直接操作 Mapper 与外部 HTTP，越过 service 层`
- Evidence: `public R cancel(...) { orderMapper.updateById(...); httpClient.send(...); }`
- Analysis: web 层同时承担编排、DB 写与外部推送，推送逻辑无法复用与测试；分层约束被打破后同类写法会被跟风复制
- Suggestion: 抽取 OrderCancelService 承担编排，Controller 只做参数转换与调用

## 维度 3：安全

**Bad**：`代码存在安全隐患，建议加强安全防护。`
Cause: no specific vulnerability type, no location, no exploitation path — a security finding must give a verifiable attack surface, otherwise it says nothing.

**Good**：`UserQueryController.java:31 [BLOCKER][安全] 用户输入直接拼接进 SQL，构成注入`
- Evidence: `queryWrapper.apply("name like '%" + keyword + "%'")`
- Analysis: keyword 为用户可控输入，构造 `%' or 1=1 --` 即可拖库；触发条件：任意带 keyword 的查询请求
- Suggestion: 改用类型安全 API——`queryWrapper.like(User::getName, keyword)`，参数走预编译

## 维度 4：性能

**Bad**：`循环中存在数据库操作，建议优化性能。`
Cause: which loop, at what scale, with what consequence — none stated; "consider optimizing" is neither executable nor verifiable.

**Good**：`OrderListService.java:52 [MAJOR][性能] 循环内逐单查询用户信息，列表页 N+1 放大查询次数`
- Evidence: `for (Order o : orders) { User u = userMapper.selectById(o.getUserId()); ... }`
- Analysis: 每页 50 单即 50 次额外查询；列表页为高频接口，DB 连接被放大消耗
- Suggestion: 循环外一次批量查询——`userMapper.selectBatchIds(userIds)` 后转 Map 按 userId 取用

## 维度 5：并发与线程安全

**Bad**：`多线程环境下可能会有线程安全问题，请注意。`
Cause: "might have" violates the evidence principle; with no explanation of the mechanism, the author cannot judge whether it is real.

**Good**：`ConfigCache.java:19 [MAJOR][并发] static HashMap 做缓存，并发写覆盖造成配置丢失`
- Evidence: `private static final Map<String, Config> CACHE = new HashMap<>();`
- Analysis: HashMap 非线程安全，请求线程读与刷新线程写并发时，写入互相覆盖丢失；无界增长也缺乏上限控制
- Suggestion: 改 `ConcurrentHashMap`；需「不存在才加载」语义时用 `computeIfAbsent` 保证原子性

## 维度 6：错误处理与容错

**Bad**：`异常处理不规范，建议统一异常处理机制。`
Cause: which place, what harm, unified under what mechanism — none stated.

**Good**：`StockService.java:44 [MAJOR][错误处理] catch 后返回 null，上游必然 NPE 且丢失原始异常`
- Evidence: `} catch (Exception e) { return null; }`
- Analysis: 调用方 `stock.get("qty")` 直接 NPE，且原始异常被吞，故障时既无堆栈也无上下文，排查只能靠猜
- Suggestion: 按语义处理——可恢复转业务异常携带上下文上抛：`catch (Exception e) { throw new BizException("库存查询失败 skuId=" + skuId, e); }`；不可恢复则记录 ERROR 后走降级

## 维度 7：数据与存储

**Bad**：`SQL 语句需要优化。`
Cause: which SQL statement, what problem (index / query form / compatibility), how large the impact — none stated.

**Good**：`OrderMapper.xml:23 [MAJOR][数据] 列表查询 offset 深分页，扫描行数随页码线性放大`
- Evidence: `select * from order order by id desc limit #{offset}, 20`
- Analysis: offset=100000 时 MySQL 需扫描并丢弃前 10 万行；运营翻到深页时 DB 出现尖峰
- Suggestion: 游标分页 `where id < #{lastId} order by id desc limit 20`，或延迟关联（先查主键再回表）

## 维度 8：测试质量

**Bad**：`建议补充单元测试，提高测试覆盖率。`
Cause: scope unclear (which branches?) and priority unclear — the result is padding with a pile of assertion-free fake tests.

**Good**：`OrderRefundService（整体）[MAJOR][测试] 三个关键分支零测试：金额为 0、部分退款后余额不足、并发重复退款`
- Evidence: `src/test 下无 OrderRefundServiceTest；现有测试仅覆盖 happy path（金额正常、单次全额退款）`
- Analysis: 未覆盖的三个分支恰是资损高发路径；无测试保护下后续重构会静默破坏退款规则
- Suggestion: 优先补三个负向用例——金额 0（应拒绝）、余额不足（应拒绝且不产生部分扣减）、并发重复退款（应仅一次生效，用乐观锁验证）

## 维度 9：可读性与可维护性

**Bad**：`变量命名不规范，代码可读性差。`
Cause: it does not say which variable or why it is bad; "poor readability" is a conclusion, not evidence.

**Good**：`PromotionCalculator.java:71 [MINOR][可维护性] 单方法 180 行、三层嵌套、变量 a/b/flag2 语义不明`
- Evidence: `double a = p.getPrice() * r; boolean flag2 = ...`（方法体 71-251 行）
- Analysis: 促销规则叠加逻辑埋在长方法与无语义变量中，改一处规则需通读全方法；后续维护者只能试错
- Suggestion: 按促销类型拆分策略方法；变量改为 marketPrice / discountRate / isThresholdMet；嵌套超过 2 层用卫语句提前返回

## 维度 10：规范与一致性

**Bad**：`不符合阿里巴巴 Java 开发规范。`
Cause: it cites a standard but gives no clause and no location, so it is unverifiable; it also fails to state the actual impact on the codebase.

**Good**：`UserController.java:40 [MINOR][规范] 绕过统一 R 封装直接返回 Map，破坏响应契约`
- Evidence: `public Map<String, Object> getUser(...) { return result; }`
- Analysis: 仓库既有接口统一走 R.ok() / R.fail()（全局异常处理器按此契约渲染错误码）；该接口返回裸 Map，前端错误处理分支对它失效
- Suggestion: 改返回 `R<UserVO>`，错误经 BizException 抛出走全局处理

## 维度 11：依赖与构建

**Bad**：`依赖版本较旧，建议升级到最新版本。`
Cause: upgrading is not the goal — the known issues of the old version and the benefit of upgrading are not stated; blind upgrades introduce risk themselves.

**Good**：`order-service/pom.xml:57 [MAJOR][依赖] 新引入依赖压低既有 jackson 版本，编译通过但运行时 NoClassDefFoundError`
- Evidence: `<dependency> <groupId>com.alibaba</groupId> <artifactId>fastjson</artifactId> <version>1.2.75</version> </dependency>`
- Analysis: fastjson 传递依赖与工程既有 jackson 版本冲突，「编译通过」不等于「依赖树正确」；此类冲突往往在启动期或特定序列化路径才暴露
- Suggestion: mvn dependency:tree 验证冲突；在 dependencyManagement 统一版本，或排除传递依赖

## 维度 12：可观测性与文档

**Bad**：`日志打印不够完善，建议增加日志。`
Cause: which place, at what level, with what content — none stated; "add logs" degenerates into System.out everywhere.

**Good**：`ReportSyncJob.java:33 [MINOR][可观测性] 定时任务无起止与计数日志，失败时无法判断影响范围`
- Evidence: `public void sync() { List<Report> all = reportMapper.selectList(null); ... }`（方法体无任何 log 语句）
- Analysis: 任务静默失败时，无人知道同步了多少、卡在哪批；缺少计数日志也无法评估耗时趋势
- Suggestion: 起止各一条 INFO（含总数与耗时），关键失败 ERROR 带上下文——`log.info("[report-sync] start, total={}", all.size());` / `log.info("[report-sync] done, success={}, fail={}, cost={}ms", ...);`

---

What good findings have in common: **location + evidence + mechanism + impact + executable suggestion**; what bad findings share: **treating conclusions as evidence, direction as suggestion, and gut feeling as severity**.

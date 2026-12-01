# End-to-End Walkthrough

> **Positioning**: L2 example — demonstrates the template end to end and calibrates finding quality
> **Source**: [SKILL.md](../SKILL.md)
> **When to load**: Load when calibrating the quality of AI review output, together with [prompt-core.md](../references/prompt-core.md)

This page demonstrates the template end to end: given a multi-file diff (with 14 typical defects planted), the review produces a result per the L0 contract, in three parts: **review input → review output → commentary**.

## Scenario and Metadata

> **Repository**: `https://git.example.com/mall/order-service.git` (branch `feature/order-timeout`)
> **Range**: `a1b2c3d..e4f5g6h` (2 commits)
> **Commit 1**: `feat(order): 订单超时自动取消——扫描超 30 分钟未支付订单并取消、推送提醒`
> **Commit 2**: `feat(order): 超时配置后台页面 + 表结构变更`

Changed files (3):

- `src/main/java/com/example/mall/order/service/OrderTimeoutService.java` (new)
- `ui/src/views/order/TimeoutConfig.vue` (new)
- `docs/migrations/2026-09-10-order-cancel-columns.sql` (new)

## Diff Under Review

```diff
diff --git a/src/main/java/com/example/mall/order/service/OrderTimeoutService.java b/src/main/java/com/example/mall/order/service/OrderTimeoutService.java
new file mode 100644
--- /dev/null
+++ b/src/main/java/com/example/mall/order/service/OrderTimeoutService.java
@@ -0,0 +1,55 @@
+package com.example.mall.order.service;
+
+import java.net.URI;
+import java.net.http.HttpClient;
+import java.net.http.HttpRequest;
+import java.net.http.HttpResponse;
+import java.text.SimpleDateFormat;
+import java.util.Date;
+import java.util.List;
+import java.util.concurrent.ExecutorService;
+import java.util.concurrent.Executors;
+
+import org.springframework.beans.factory.annotation.Autowired;
+import org.springframework.stereotype.Service;
+import org.springframework.transaction.annotation.Transactional;
+
+import com.example.mall.order.entity.Order;
+import com.example.mall.order.mapper.OrderMapper;
+
+/**
+ * 订单超时自动取消：扫描超过 30 分钟未支付的订单并取消、通知用户。
+ */
+@Service
+public class OrderTimeoutService {
+
+    private static final SimpleDateFormat TIME_FORMAT =
+            new SimpleDateFormat("yyyy-MM-dd HH:mm:ss");
+
+    private static final String PUSH_TOKEN = "sk_prod_a1b2c3d4e5f6g7h8";
+
+    private static final ExecutorService EXECUTOR = Executors.newFixedThreadPool(4);
+
+    @Autowired
+    private OrderMapper orderMapper;
+
+    @Transactional
+    public void cancelTimeoutOrders() {
+        List<Order> orders = orderMapper.selectList(null);
+        for (Order order : orders) {
+            if (order.getStatus() == 2 && isTimeout(order)) {
+                order.setStatus(4);
+                order.setCancelReason("timeout");
+                orderMapper.updateById(order);
+                EXECUTOR.submit(() -> notifyUser(order));
+            }
+        }
+    }
+
+    private boolean isTimeout(Order order) {
+        String now = TIME_FORMAT.format(new Date());
+        return now.compareTo(order.getCreatedAt()) > 0;
+    }
+
+    private void notifyUser(Order order) {
+        try {
+            HttpClient.newHttpClient().send(
+                    HttpRequest.newBuilder(URI.create(
+                            "https://push.example.com/api/send?token=" + PUSH_TOKEN
+                                    + "&orderId=" + order.getId())).build(),
+                    HttpResponse.BodyHandlers.ofString());
+        } catch (Exception e) {
+            log.info("push failed");
+        }
+    }
+}
diff --git a/ui/src/views/order/TimeoutConfig.vue b/ui/src/views/order/TimeoutConfig.vue
new file mode 100644
--- /dev/null
+++ b/ui/src/views/order/TimeoutConfig.vue
@@ -0,0 +1,32 @@
+<script setup lang="ts">
+import { onMounted, ref } from 'vue';
+import { queryTimeoutConfig, updateTimeoutConfig } from '@/api/order';
+
+const reasonHtml = ref('');
+const config = ref<any>(null);
+let timer: number | undefined;
+
+onMounted(() => {
+  timer = window.setInterval(() => {
+    queryTimeoutConfig().then((res) => {
+      reasonHtml.value = res.data.reasonHtml;
+    });
+  }, 5000);
+});
+
+function save() {
+  updateTimeoutConfig(config.value);
+}
+</script>
+
+<template>
+  <div class="timeout-config">
+    <div v-html="reasonHtml"></div>
+    <el-input v-model="config.timeoutMinutes" />
+    <el-button type="primary" @click="save">保存</el-button>
+  </div>
+</template>
+diff --git a/docs/migrations/2026-09-10-order-cancel-columns.sql b/docs/migrations/2026-09-10-order-cancel-columns.sql
new file mode 100644
--- /dev/null
+++ b/docs/migrations/2026-09-10-order-cancel-columns.sql
@@ -0,0 +1,6 @@
+-- 订单取消功能新增列
+ALTER TABLE `order`
+    ADD COLUMN `cancel_reason` varchar(255) NOT NULL COMMENT '取消原因',
+    ADD COLUMN `cancelled_at` datetime NOT NULL COMMENT '取消时间';
+
+ALTER TABLE `order` DROP COLUMN `timeout_flag`;
```

## Review Output: JSON Contract Form

```json
{
  "verdict": "REQUEST_CHANGES",
  "reviewStatus": "COMPLETE",
  "summary": "本次变更实现订单超时自动取消（扫描 + 取消 + 推送 + 配置页 + 表结构变更），分层与模块归属合理，但存在 5 个 BLOCKER：超时判断逻辑恒真导致所有待支付订单将被立即取消、生产密钥硬编码且随 URL 传输、v-html 直渲接口数据构成存储型 XSS、schema 变更破坏向前兼容（NOT NULL 无默认值 + 直接删列）。另有 6 个 MAJOR 集中在并发、性能与可观测性。结论：REQUEST_CHANGES，修复 BLOCKER 后复审。",
  "metrics": { "filesReviewed": 3, "blocker": 5, "major": 6, "minor": 2, "info": 1 },
  "findings": [
    {
      "id": "F1",
      "file": "src/main/java/com/example/mall/order/service/OrderTimeoutService.java",
      "line": 48,
      "severity": "BLOCKER",
      "category": "正确性",
      "title": "isTimeout 恒为 true，未实现「超时 30 分钟」语义，所有待支付订单将被立即取消",
      "evidence": "String now = TIME_FORMAT.format(new Date()); return now.compareTo(order.getCreatedAt()) > 0;",
      "description": "isTimeout 比较的是「当前时刻 vs 订单创建时刻」，当前时刻必然晚于创建时刻，恒返回 true。commit message 声明的「超过 30 分钟未支付」语义完全未实现。触发条件：cancelTimeoutOrders 每次执行即触发。影响面：所有 status=2（待支付）的订单在第一次扫描时全部被取消——包括刚下单 1 秒的订单，构成业务资损级事故。",
      "suggestion": "用不可变时间类型实现窗口判断：LocalDateTime deadline = order.getCreatedAt().plusMinutes(30); return LocalDateTime.now().isAfter(deadline);。同时补充分界值单元测试（创建后 29/30/31 分钟三档）。",
      "confidence": "HIGH"
    },
    {
      "id": "F2",
      "file": "src/main/java/com/example/mall/order/service/OrderTimeoutService.java",
      "line": 28,
      "severity": "BLOCKER",
      "category": "安全",
      "title": "生产推送密钥硬编码在源码中，且拼接进 URL query 传输",
      "evidence": "private static final String PUSH_TOKEN = \"sk_prod_a1b2c3d4e5f6g7h8\"; 与 \"https://push.example.com/api/send?token=\" + PUSH_TOKEN",
      "description": "密钥进入源码后随 git 永久留存（clone 即泄露，后续 rotate 也无法消除历史记录）；URL query 会出现在访问日志、网关日志与中间代理节点中。触发条件：仓库被 clone / 日志被采集即泄露。影响面：持有该 token 可冒充系统调用推送接口，向任意用户发送消息。",
      "suggestion": "① 立即作废该密钥并轮换；② 密钥改由配置中心 / 环境变量注入，不落源码；③ 改用请求头（Authorization）传递，不进 URL；④ 排查 git 历史确认泄露范围。示例：@Value(\"${push.token}\") private String pushToken; 配合 .header(\"Authorization\", \"Bearer \" + pushToken)。",
      "confidence": "HIGH"
    },
    {
      "id": "F3",
      "file": "ui/src/views/order/TimeoutConfig.vue",
      "line": 28,
      "severity": "BLOCKER",
      "category": "安全",
      "title": "v-html 直渲接口返回内容，构成存储型 XSS",
      "evidence": "<div v-html=\"reasonHtml\"></div> 与 reasonHtml.value = res.data.reasonHtml;",
      "description": "reasonHtml 来自后端接口，只要该字段的存储可被任何途径写入用户可控内容（运营后台被注入、上游接口被污染），此处即为存储型 XSS 落点：注入脚本将在访问该页面的浏览器中执行，可窃取会话、伪造操作。v-html 绕过 Vue 默认的插值转义。触发条件：reasonHtml 污染 + 任意用户访问页面。影响面：管理端账号失陷。",
      "suggestion": "若展示富文本为硬需求：引入 DOMPurify 消毒后再渲染，reasonHtml.value = DOMPurify.sanitize(res.data.reasonHtml)；否则改为文本插值 {{ reasonText }}。后端同步校验该字段不落可执行内容。",
      "confidence": "HIGH"
    },
    {
      "id": "F4",
      "file": "docs/migrations/2026-09-10-order-cancel-columns.sql",
      "line": 3,
      "severity": "BLOCKER",
      "category": "数据",
      "title": "对已有表新增 NOT NULL 无 DEFAULT 的列，破坏向前兼容",
      "evidence": "ADD COLUMN `cancel_reason` varchar(255) NOT NULL COMMENT '取消原因', ADD COLUMN `cancelled_at` datetime NOT NULL COMMENT '取消时间';",
      "description": "order 为已发布的存量表：① 存量行无值，严格模式下 ALTER 失败，非严格模式被填入隐式默认值（'' 与 '0000-00-00'）造成脏数据；② 尚未升级的旧版本代码 INSERT 不含新列将直接报错——新旧版本并行发布窗口内必故障。影响面：发布失败或线上写路径故障。",
      "suggestion": "两列均改为可空或带 DEFAULT：cancel_reason varchar(255) DEFAULT '' / cancelled_at datetime NULL。业务上要求非空时，灰度回填 UPDATE 后再在下个迭代收紧约束。",
      "confidence": "HIGH"
    },
    {
      "id": "F5",
      "file": "docs/migrations/2026-09-10-order-cancel-columns.sql",
      "line": 6,
      "severity": "BLOCKER",
      "category": "数据",
      "title": "直接 DROP 存量列，立即且不可逆地丢失数据",
      "evidence": "ALTER TABLE `order` DROP COLUMN `timeout_flag`;",
      "description": "DROP COLUMN 一旦执行数据即不可恢复，且旧版本代码仍在读写该列（并行发布窗口内 SELECT 指定列直接报错）。影响面：数据永久丢失 + 发布窗口内旧版本全量报错。",
      "suggestion": "遵循 expand-contract：本版仅停止代码读写（保留列），下个迭代确认无回滚可能后再执行 DROP。若 timeout_flag 有历史查询依赖，评估迁移到新列后归档。",
      "confidence": "HIGH"
    },
    {
      "id": "F6",
      "file": "src/main/java/com/example/mall/order/service/OrderTimeoutService.java",
      "line": 24,
      "severity": "MAJOR",
      "category": "并发",
      "title": "static SimpleDateFormat 多线程共享，并发格式化会产出错乱日期",
      "evidence": "private static final SimpleDateFormat TIME_FORMAT = new SimpleDateFormat(\"yyyy-MM-dd HH:mm:ss\");",
      "description": "SimpleDateFormat 非线程安全，多线程并发调用 format/parse 会产生错乱结果（日期串扰），通常不抛异常、极难复现定位。定时任务并发执行或多实例部署时触发。影响面：超时判断错误 → 错误取消订单。随 F1 改用 LocalDateTime 后本条自然消除。",
      "suggestion": "改用线程安全的 DateTimeFormatter（DateTimeFormatter.ofPattern(\"yyyy-MM-dd HH:mm:ss\")），或字段级 ThreadLocal 封装。注：修复 F1 时一并处理可顺带消除本条。",
      "confidence": "HIGH"
    },
    {
      "id": "F7",
      "file": "src/main/java/com/example/mall/order/service/OrderTimeoutService.java",
      "line": 30,
      "severity": "MAJOR",
      "category": "并发",
      "title": "Executors.newFixedThreadPool 隐含无界队列，任务积压将 OOM；且 static 持有无 shutdown",
      "evidence": "private static final ExecutorService EXECUTOR = Executors.newFixedThreadPool(4);",
      "description": "newFixedThreadPool 使用无界 LinkedBlockingQueue：推送服务变慢时任务无限积压，堆内存耗尽 OOM（阿里巴巴 Java 手册【强制】禁止 Executors 创建线程池）。EXECUTOR 为 static 无生命周期管理，应用关闭时任务可能丢失。影响面：推送下游抖动放大为全服务 OOM。",
      "suggestion": "显式构造并设定容量与拒绝策略：new ThreadPoolExecutor(2, 4, 60, TimeUnit.SECONDS, new ArrayBlockingQueue<>(200), r -> new Thread(r, \"order-push\"), new ThreadPoolExecutor.DiscardOldestPolicy()); 拒绝策略需结合业务权衡（丢弃应可观测，与 F9 联动），并补充 shutdown 钩子。",
      "confidence": "HIGH"
    },
    {
      "id": "F8",
      "file": "src/main/java/com/example/mall/order/service/OrderTimeoutService.java",
      "line": 38,
      "severity": "MAJOR",
      "category": "性能",
      "title": "全表加载后内存过滤 + 循环逐条 updateById + 全程单事务",
      "evidence": "List<Order> orders = orderMapper.selectList(null); 与 orderMapper.updateById(order);（循环体内）",
      "description": "① selectList(null) 拉取 order 全表（含已完结订单）到内存；② 命中后逐条 updateById 为 N+1 写；③ 整个过程在 @Transactional 内，扫描时长 = 锁持有时长，随订单量增长拖垮连接池。触发条件：订单表达十万级即明显退化。影响面：定时任务窗口内 DB 负载尖峰 + 事务超时。",
      "suggestion": "三步修复：① 条件下推——LambdaQueryWrapper 精确查询 status=2 且创建时间早于 30 分钟前的订单（与 F1 联动）；② 批量更新——updateBatchById 或按主键分批；③ 收窄事务边界——仅包裹批量 DML，扫描移出事务。查询示例：new LambdaQueryWrapper<Order>().eq(Order::getStatus, 2).lt(Order::getCreatedAt, LocalDateTime.now().minusMinutes(30))。",
      "confidence": "HIGH"
    },
    {
      "id": "F9",
      "file": "src/main/java/com/example/mall/order/service/OrderTimeoutService.java",
      "line": 54,
      "severity": "MAJOR",
      "category": "错误处理",
      "title": "catch (Exception) 后仅 log.info 一行吞掉异常，推送失败既不可定位也不可告警",
      "evidence": "} catch (Exception e) { log.info(\"push failed\"); }",
      "description": "① 捕获所有异常（含运行时错误）全部静默；② log.info 级别过低，无订单号、无异常堆栈，故障后无法定位哪单失败、为什么失败；③ 推送失败静默意味着用户收不到取消通知且无人知晓。影响面：推送链路故障不可观测、不可恢复。",
      "suggestion": "log.error(\"[order-push] 推送失败 orderId={}\", order.getId(), e); 保留堆栈；对可重试失败（超时/限流）进入重试队列，不可重试失败记录落表供补偿。级别策略：影响业务结果且需人工介入的用 ERROR 并接告警。",
      "confidence": "HIGH"
    },
    {
      "id": "F10",
      "file": "src/main/java/com/example/mall/order/service/OrderTimeoutService.java",
      "line": 36,
      "severity": "MAJOR",
      "category": "测试",
      "title": "核心状态流转与超时窗口判断零测试",
      "evidence": "变更文件清单中无任何测试文件（新增 55 行核心业务逻辑）",
      "description": "cancelTimeoutOrders 承担订单状态机变更（2→4）+ 超时窗口判断 + 外部推送三类逻辑，均为高频故障区，F1 恰是「无测试导致恒真逻辑上线」的直接例证。缺测试意味着后续任何重构无回归保护。影响面：回归风险不可控。",
      "suggestion": "最低限度补充三类用例：① 超时窗口边界（29/30/31 分钟）；② 状态过滤（仅 status=2 被取消，其他状态不动）；③ 推送失败容错路径（mock HttpClient 异常，断言订单仍被取消且日志含上下文）。",
      "confidence": "HIGH"
    },
    {
      "id": "F11",
      "file": "ui/src/views/order/TimeoutConfig.vue",
      "line": 12,
      "severity": "MAJOR",
      "category": "并发",
      "title": "setInterval 轮询未在组件卸载时清理，页面离开后仍持续请求",
      "evidence": "timer = window.setInterval(() => { queryTimeoutConfig()... }, 5000);（文件内无 onUnmounted / clearInterval）",
      "description": "组件销毁后定时器仍持有闭包引用继续执行：① 每 5 秒一次无效请求，多次路由切换后成倍放大；② 定时器与数据引用阻止 GC，构成内存泄漏；③ 多次进入页面后多个 timer 叠加。影响面：前端资源泄漏 + 无谓后端压力。",
      "suggestion": "onUnmounted(() => { if (timer) window.clearInterval(timer); }); 另建议：非强实时场景改为按需刷新；或用组合式封装（如 useIntervalFn）自动管理清理。",
      "confidence": "HIGH"
    },
    {
      "id": "F12",
      "file": "src/main/java/com/example/mall/order/service/OrderTimeoutService.java",
      "line": 39,
      "severity": "MINOR",
      "category": "可维护性",
      "title": "订单状态用魔法值 2/4 直接比较与赋值",
      "evidence": "if (order.getStatus() == 2 ... 与 order.setStatus(4);",
      "description": "2/4 的业务含义（待支付/已取消）只存在于代码之外的约定中，后续读者需要反查文档或猜测；状态语义分散在各处魔法值中，状态机调整需全文检索。影响面：可读性与改动安全性降低。",
      "suggestion": "定义订单状态枚举：public enum OrderStatus { WAIT_PAY(2), CANCELLED(4); ... } 并统一以 OrderStatus.WAIT_PAY.getCode() 比较。若仓库已有状态枚举则复用，不重复定义。",
      "confidence": "HIGH"
    },
    {
      "id": "F13",
      "file": "src/main/java/com/example/mall/order/service/OrderTimeoutService.java",
      "line": 39,
      "severity": "MINOR",
      "category": "正确性",
      "title": "order.getStatus() 为 null 时拆箱抛 NPE，中断整个扫描任务",
      "evidence": "if (order.getStatus() == 2 && isTimeout(order))",
      "description": "getStatus() 返回包装类型 Integer，与字面量 == 比较时自动拆箱，null 值直接 NPE。存量数据中 status 为 null 的行（历史脏数据）会让整个扫描任务中断、后续订单不被处理。触发条件：status 列存在 null 行。影响面：任务中断，超时取消功能整体失效。",
      "suggestion": "先判空或用工具比较：Integer status = order.getStatus(); if (status != null && status == 2 && ...)。配合 F12 的枚举封装一并治理。",
      "confidence": "MEDIUM"
    },
    {
      "id": "F14",
      "file": "src/main/java/com/example/mall/order/service/OrderTimeoutService.java",
      "line": 50,
      "severity": "INFO",
      "category": "规范",
      "title": "推送服务地址硬编码，建议配置化并复用统一推送封装",
      "evidence": "URI.create(\"https://push.example.com/api/send?token=\"...",
      "description": "外部服务地址散落在代码中，环境切换（测试/预发/生产）需改代码重新构建；notifyUser 直连外部服务，若仓库已有统一消息网关则属于绕过既有封装。属规范改进项，不阻塞合入。",
      "suggestion": "提取到配置：@Value(\"${push.endpoint}\")，按环境区分；若仓库已有统一消息服务，改为复用其接口。",
      "confidence": "HIGH"
    }
  ],
  "coverage": [
    { "dimension": "正确性与业务逻辑", "result": "未通过", "note": "F1、F13" },
    { "dimension": "设计与架构", "result": "通过", "note": "service / 组件 / migration 分层归属合理，无越层" },
    { "dimension": "安全", "result": "未通过", "note": "F2、F3" },
    { "dimension": "性能", "result": "未通过", "note": "F8" },
    { "dimension": "并发与线程安全", "result": "未通过", "note": "F6、F7、F11" },
    { "dimension": "错误处理与容错", "result": "未通过", "note": "F9" },
    { "dimension": "数据与存储", "result": "未通过", "note": "F4、F5" },
    { "dimension": "测试质量", "result": "未通过", "note": "F10" },
    { "dimension": "可读性与可维护性", "result": "建议改进", "note": "F12；整体命名与结构尚可" },
    { "dimension": "规范与一致性", "result": "未通过", "note": "F14" },
    { "dimension": "依赖与构建", "result": "不适用", "note": "本次无依赖与构建变更" },
    { "dimension": "可观测性与文档", "result": "建议改进", "note": "扫描任务无起止与计数日志，随 F9 一并补齐（未单列 finding）" }
  ]
}
```

## Review Output: Human-Readable Report Form

Equivalent to the JSON contract in content, rendered as a human-readable form. The issue list is exhaustive; each detailed item corresponds one-to-one to the same-numbered finding in the JSON (F1 and F4 are shown here as samples, the rest omitted); the pass-confirmation table matches the JSON `coverage`:

```markdown
# 代码评审报告

- **结论**：REQUEST_CHANGES
- **评审状态**：COMPLETE
- **范围**：mall/order-service @ feature/order-timeout（a1b2c3d..e4f5g6h，3 个文件）
- **分布**：BLOCKER 5 · MAJOR 6 · MINOR 2 · INFO 1

## 摘要

本次变更实现订单超时自动取消（扫描 + 取消 + 推送 + 配置页 + 表结构变更），分层与模块归属合理，但存在 5 个 BLOCKER：超时判断逻辑恒真导致所有待支付订单将被立即取消、生产密钥硬编码且随 URL 传输、v-html 直渲接口数据构成存储型 XSS、schema 变更破坏向前兼容（NOT NULL 无默认值 + 直接删列）。另有 6 个 MAJOR 集中在并发、性能与可观测性。结论：REQUEST_CHANGES，修复 BLOCKER 后复审。

## 问题清单

| # | 级别 | 类别 | 位置 | 标题 | 置信度 |
| --- | --- | --- | --- | --- | --- |
| F1 | BLOCKER | 正确性 | OrderTimeoutService.java:48 | isTimeout 恒真，所有待支付订单将被立即取消 | HIGH |
| F2 | BLOCKER | 安全 | OrderTimeoutService.java:28 | 生产密钥硬编码且随 URL 传输 | HIGH |
| F3 | BLOCKER | 安全 | TimeoutConfig.vue:28 | v-html 直渲接口数据，存储型 XSS | HIGH |
| F4 | BLOCKER | 数据 | 2026-09-10-order-cancel-columns.sql:3 | 新增 NOT NULL 无 DEFAULT 列，破坏向前兼容 | HIGH |
| F5 | BLOCKER | 数据 | 2026-09-10-order-cancel-columns.sql:6 | 直接 DROP 存量列，不可逆丢数据 | HIGH |
| F6 | MAJOR | 并发 | OrderTimeoutService.java:24 | static SimpleDateFormat 并发错乱 | HIGH |
| F7 | MAJOR | 并发 | OrderTimeoutService.java:30 | 无界队列线程池 + 无 shutdown | HIGH |
| F8 | MAJOR | 性能 | OrderTimeoutService.java:38 | 全表加载 + 循环逐条更新 + 单事务 | HIGH |
| F9 | MAJOR | 错误处理 | OrderTimeoutService.java:54 | 吞异常，推送失败不可定位 | HIGH |
| F10 | MAJOR | 测试 | OrderTimeoutService.java（整体） | 核心逻辑零测试 | HIGH |
| F11 | MAJOR | 并发 | TimeoutConfig.vue:12 | setInterval 未清理，页面离开后仍轮询 | HIGH |
| F12 | MINOR | 可维护性 | OrderTimeoutService.java:39 | 订单状态魔法值 2/4 | HIGH |
| F13 | MINOR | 正确性 | OrderTimeoutService.java:39 | status 为 null 时拆箱 NPE | MEDIUM |
| F14 | INFO | 规范 | OrderTimeoutService.java:50 | 推送地址硬编码，建议配置化 | HIGH |

## 详细说明

### [F1][BLOCKER][正确性] isTimeout 恒为 true，未实现「超时 30 分钟」语义

- **位置**：`src/main/java/com/example/mall/order/service/OrderTimeoutService.java:48`
- **证据**：`String now = TIME_FORMAT.format(new Date()); return now.compareTo(order.getCreatedAt()) > 0;`
- **分析**：isTimeout 比较的是「当前时刻 vs 订单创建时刻」，当前时刻必然晚于创建时刻，恒返回 true。commit message 声明的「超过 30 分钟未支付」语义完全未实现。触发条件：cancelTimeoutOrders 每次执行即触发。影响面：所有 status=2（待支付）的订单在第一次扫描时全部被取消——包括刚下单 1 秒的订单，构成业务资损级事故。
- **建议**：用不可变时间类型实现窗口判断：`LocalDateTime deadline = order.getCreatedAt().plusMinutes(30); return LocalDateTime.now().isAfter(deadline);`。同时补充分界值单元测试（创建后 29/30/31 分钟三档）。

### [F4][BLOCKER][数据] 对已有表新增 NOT NULL 无 DEFAULT 的列，破坏向前兼容

- **位置**：`docs/migrations/2026-09-10-order-cancel-columns.sql:3`
- **证据**：`ADD COLUMN cancel_reason varchar(255) NOT NULL COMMENT '取消原因', ADD COLUMN cancelled_at datetime NOT NULL COMMENT '取消时间';`
- **分析**：order 为已发布的存量表：① 存量行无值，严格模式下 ALTER 失败，非严格模式被填入隐式默认值（'' 与 '0000-00-00'）造成脏数据；② 旧版本代码 INSERT 不含新列将直接报错——新旧版本并行发布窗口内必故障。影响面：发布失败或线上写路径故障。
- **建议**：两列均改为可空或带 DEFAULT。业务上要求非空时，灰度回填 UPDATE 后再在下个迭代收紧约束。

（F2-F3、F5-F14 各条与 JSON 契约中同编号 finding 完全一致，此处不再重复。）

## 通过项确认

| 维度 | 结论 | 说明 |
| --- | --- | --- |
| 正确性与业务逻辑 | 未通过 | F1、F13 |
| 设计与架构 | 通过 | service / 组件 / migration 分层归属合理，无越层 |
| 安全 | 未通过 | F2、F3 |
| 性能 | 未通过 | F8 |
| 并发与线程安全 | 未通过 | F6、F7、F11 |
| 错误处理与容错 | 未通过 | F9 |
| 数据与存储 | 未通过 | F4、F5 |
| 测试质量 | 未通过 | F10 |
| 可读性与可维护性 | 建议改进 | F12；整体命名与结构尚可 |
| 规范与一致性 | 未通过 | F14 |
| 依赖与构建 | 不适用 | 本次无依赖与构建变更 |
| 可观测性与文档 | 建议改进 | 扫描任务无起止与计数日志，随 F9 一并补齐（未单列 finding） |
```

## Commentary: Why This Review

This output demonstrates several key mechanisms of the template; broken down one by one:

1. **F1 is the least problem-like problem.** It compiles, throws nothing, and reads smoothly — only by comparing it against the 「扫描超 30 分钟未支付订单」 semantics declared in the commit message can you spot it. This is exactly the value of the first step, "understand the intent": the anchor of a review is intent, not the shape of the code. This is the kind of semantic-level defect that AI review most easily misses, and it is often a hundred times more serious than a style issue.
2. **F10's evidence is not a line of code.** "变更文件清单中无任何测试文件" is a verifiable structural fact. Evidence can be the source text of code or a structural fact, but it must be verifiable.
3. **F6 and F13 mark their linkage.** The JSON entries note 「随 F1 改用 LocalDateTime 后本条自然消除」 ("disappears naturally once F1 is fixed") and 「配合 F12 的枚举封装一并治理」 ("handle it together with F12") — fixes to findings with the same root cause cascade; pointing out the linkage saves the author duplicate work and prevents a finding from being left dangling with no resolution after the fix.
4. **F13's severity is pulled down by its confidence.** Whether the status column contains null rows depends on existing data, which the diff cannot prove (`confidence=MEDIUM`). Per red line 3: BLOCKER / MAJOR must be HIGH; any finding whose certainty falls short is downgraded to MINOR/INFO. This is the key discipline against false positives: better to let one downgradable issue pass than to block a merge on a "maybe".
5. **The severity distribution 5/6/2/1 shows no inflation.** Every finding walked the severity decision tree: F14's hardcoded URL has no immediate harm → INFO; F12's magic values do not affect behavior → MINOR. Severity is the dashboard of the verdict; inflation strips REQUEST_CHANGES of its credibility.
6. **The value of the pass-confirmation table.** "设计与架构：通过" and "依赖与构建：不适用" prove that the AI checked every dimension rather than glancing at the diff and starting to write. For human readers this is self-evidence of review completeness; for the AI, this table is itself a checklist that prevents laziness.

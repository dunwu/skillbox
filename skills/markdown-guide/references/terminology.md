# 术语表

> 确定性校验：`python scripts/md_lint.py terms <路径>`；确认后加 `--fix` 输出改写全文，`--write` 原地写回。
> 确定性格式化：`python scripts/md_format.py format --rules terms <路径>`（与 `md_lint` 同一术语表，保留路径、文件名与 MIME 中的小写形式）。

> 以下术语在普通文本中应统一为右侧规范形式。代码块、命令参数、链接路径、行内代码中的术语保持原样。

## Java 生态

| 不规范/混用 | 规范形式 |
|---|---|
| java（指 Java 语言/平台时） | Java |
| Jvm、jvm | JVM |
| Jdk、jdk | JDK |
| jre | JRE |
| Hotspot | HotSpot |
| Intellij Idea | IntelliJ IDEA |
| Eclipse ide | Eclipse IDE |
| servlet | Servlet |
| jsp | JSP |
| jni | JNI |
| jmx | JMX |
| jndi | JNDI |

## JVM 内存与 GC

| 不规范/混用 | 规范形式 |
|---|---|
| 年轻代 | 新生代 |
| 年老代、old 代 | 老年代 |
| minor gc | Minor GC |
| mixed gc | Mixed GC |
| full gc | Full GC |
| PermGen、永久代 | 永久代 |

Java 8 及以后的内存区域统一写 Metaspace，不做中文替换。

## 常用软件与中间件

| 不规范/混用 | 规范形式 |
|---|---|
| tomcat | Tomcat |
| jetty | Jetty |
| spring boot | Spring Boot |
| spring cloud | Spring Cloud |
| nginx | Nginx |
| apache | Apache |
| redis | Redis |
| kafka | Kafka |
| rabbitmq | RabbitMQ |
| zookeeper | ZooKeeper |
| elasticsearch | Elasticsearch |
| mysql | MySQL |
| postgresql | PostgreSQL |
| mongodb | MongoDB |
| docker | Docker |
| kubernetes | Kubernetes |
| linux | Linux |
| windows | Windows |
| macos | macOS |

## Web 与网络

| 不规范/混用 | 规范形式 |
|---|---|
| http | HTTP |
| https | HTTPS |
| tcp | TCP |
| udp | UDP |
| ip | IP |
| url | URL |
| uri | URI |
| html | HTML |
| css | CSS |
| json | JSON |
| xml | XML |
| restful | RESTful |
| api | API |

## 扩展原则

- 首次出现英文缩写时，在括号中给出中文标注，例如：IOC（International Olympic Committee，国际奥林匹克委员会）。
- 专有名词中每个实词首字母大写；非专有名词保持小写。
- 如遇本表未收录的术语，保持原样、不替换；如需统一写法，按 SKILL.md Step 4 交用户确认。

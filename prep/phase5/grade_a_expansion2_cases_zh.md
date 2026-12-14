# 20 个 Aider / OpenCode 状态恢复失败案例（含链接）

**日期：** 2026-12-09
**范围：** 第二批扩展中的 20 个案例，Aider 10 个、OpenCode 10 个。
**内容来源：** `grade_a_expansion2_zh.md` 第三节，案例正文原样照搬；每个案例新增"链接"一行。
**链接来源：** `grade_a_expansion2.json`（`issue_url`、`fix_pr`、`fix_commit`、`repo`）。
**机器可读版本：** `grade_a_expansion2.json`
**逐例重放日志：** `grade_a_expansion2_replay.md`

**链接说明：**
- 提交链接由 `repo` + `fix_commit` 拼接得到，短 SHA 在 GitHub 上可直接解析。
- 部分案例的记录本身就是 PR（没有单独的 issue），此类只列一次 PR 链接。
- `AIDER-882` 没有独立修复 PR，修复由两个直接提交完成。
- `OPENCODE-39736` 的定案证据是核心侧 PR #62727；原始客户端侧 PR #65831 一并列出。

---

## 一、Aider（10 个）

### 1. `AIDER-882` — 撤销"新增文件"的提交时中途崩溃

- **链接：** [Issue #882](https://github.com/Aider-AI/aider/issues/882) · [修复提交 3ce3799f8d](https://github.com/Aider-AI/aider/commit/3ce3799f8d) · [修复提交 6fdb4f8214](https://github.com/Aider-AI/aider/commit/6fdb4f8214)
- **出了什么事：** 让 Aider 新建一个文件并提交，然后 `/undo`，它抛出 `pathspec ... did not match any file(s)`，撤销中止。
- **机制：** 撤销时把这次提交涉及的每个文件都从上一个提交里检出。新增的文件在上一版里根本不存在，检出失败，异常没有被接住。
- **修复前：** 逐个文件检出，遇到不存在的路径就崩；此时可能已经改了一部分，留下"恢复了一半"的工作区。
- **修复后：** 先判断哪些文件不能安全撤销（有未提交改动、或上一版不存在），整体拒绝并说明原因；"第一个提交无法撤销"也单独处理。
- **它约束的恢复边界：** 撤销的范围应当等于这次提交真正改动的文件集合，并与上一版的文件集合对齐。要么完整恢复，要么安全拒绝，绝不能做到一半崩掉。
- **类型：** 越界 / 未拦住 / 卡住

### 2. `AIDER-5874` — 撤销成功了，但模型不知道

- **链接：** [Issue #5874](https://github.com/Aider-AI/aider/issues/5874) · [修复 PR #5881](https://github.com/Aider-AI/aider/pull/5881) · [修复提交 02b8799e9797](https://github.com/Aider-AI/aider/commit/02b8799e9797)
- **出了什么事：** 打开"撤销后回复"选项时，`/undo` 执行了，模型却没收到"已撤销"的消息，仍以为刚才的修改还在。
- **机制：** 撤销函数其实返回了一句确认文本，但调用它的地方没有把返回值交回去；只有命令的返回值会被转发给模型。
- **修复前：** 撤销生效，确认文本被丢掉，模型看到的历史和实际状态不一致。
- **修复后：** 把确认文本原样返回，模型收到"已重置到上一个提交"。
- **它约束的恢复边界：** 撤销的结果要与模型看到的历史一致。撤销必须让模型知道它刚才的修改被回退了，否则它可能把同一个修改再做一遍。
- **类型：** 不一致

### 3. `AIDER-5878` — 空的 `/code` 把已有对话换成了摘要

- **链接：** [Issue #5878](https://github.com/Aider-AI/aider/issues/5878) · [修复 PR #5892](https://github.com/Aider-AI/aider/pull/5892) · [修复提交 5307a3a0d7b4](https://github.com/Aider-AI/aider/commit/5307a3a0d7b4)
- **出了什么事：** 在 ask 模式下输入空的 `/code`，已完成的对话被一段摘要替换；用 `/chat-mode code` 则不会。
- **机制：** 空参数的 `/code` 把编辑格式直接交给切换模式的函数，意外触发了"总结历史"；另一个入口走的是普通代码模式。
- **修复前：** 一次空的模式切换静默压缩并替换了完整历史。
- **修复后：** 空或纯空白的 `/code` 走普通代码模式，历史原样保留；带内容的 `/code` 行为不变。
- **它约束的恢复边界：** 模式切换的路径要与历史保留分开。切换模式不能顺手改写已经完成的对话。
- **类型：** 不一致

### 4. `AIDER-5689` — 后台总结失败，历史被清空

- **链接：** [PR #5689](https://github.com/Aider-AI/aider/pull/5689)（记录即修复 PR） · [修复提交 98ea8baed0ac](https://github.com/Aider-AI/aider/commit/98ea8baed0ac)
- **出了什么事：** 后台总结抛出异常时，整段对话历史变成空列表 `[]`。
- **机制：** 失败分支只打了一条警告，没有保留原快照；收尾函数把"空结果"当成了总结结果写回去。
- **修复前：** 一次失败就把本来可用的历史抹掉。
- **修复后：** 失败时回退到原快照；如果总结期间历史又被改过，仍然阻止覆盖。
- **它约束的恢复边界：** 失败的转换要么换成新结果，要么保持原样。不能把"失败"写成"空"，也不能覆盖并发改动。
- **类型：** 不一致 / 未拦住

### 5. `AIDER-6048` — 恢复对话时丢掉标题和代码注释

- **链接：** [PR #6048](https://github.com/Aider-AI/aider/pull/6048)（记录即修复 PR） · [修复提交 df90ed9db60b](https://github.com/Aider-AI/aider/commit/df90ed9db60b)
- **出了什么事：** 用 `--restore-chat-history` 恢复对话后，回复里以 `# ` 开头的行（例如 `# Summary` 或 Python 注释）消失了。
- **机制：** 解析器把所有以 `# ` 开头的行都当成文件头的会话标题，而不是只跳过真正的那一行。
- **修复前：** 标题和正文共用同一个前缀，正文被误删。
- **修复后：** 只跳过真正的会话标题，正文里的标题和注释都保留。
- **它约束的恢复边界：** 会话头与同前缀的正文必须区分。恢复出来的历史要和保存时一致。
- **类型：** 不一致

### 6. `AIDER-5410` — 恢复时丢掉末尾的工具输出

- **链接：** [PR #5410](https://github.com/Aider-AI/aider/pull/5410)（记录即修复 PR） · [修复提交 f95bffe7a4aa](https://github.com/Aider-AI/aider/commit/f95bffe7a4aa)
- **出了什么事：** 历史最后一行是工具输出（`> ` 开头）时，恢复后这一行不见了。
- **机制：** 解析到输入末尾时，把助手和用户的缓冲都冲刷了，唯独漏了工具缓冲。
- **修复前：** 末尾的工具输出被静默丢弃。
- **修复后：** 补上工具缓冲的冲刷；不以工具输出结尾、或明确不包含工具输出时，行为不变。
- **它约束的恢复边界：** 输入结束时的收尾要覆盖所有缓冲。转写必须完整，不能因为"最后一行"就漏掉。
- **类型：** 不一致

### 7. `AIDER-6017` — detached HEAD 下的差异包含已不存在的改动

- **链接：** [PR #6017](https://github.com/Aider-AI/aider/pull/6017)（记录即修复 PR） · [修复提交 9c554ac72bce](https://github.com/Aider-AI/aider/commit/9c554ac72bce)
- **出了什么事：** 在 detached HEAD 状态下，先暂存一次修改、再改一次、再把文件恢复，生成提交信息时仍出现两段互相抵消的差异。
- **机制：** 取差异时把"工作区差异"和"暂存区差异"直接拼起来。detached HEAD 下应当相对 HEAD 计算净变化。
- **修复前：** 提交信息描述的是中间状态，包含已经不在文件里的内容。
- **修复后：** 检测 HEAD 是否真的有提交，有就相对 HEAD 计算；没有提交时保留原来的回退路径。
- **它约束的恢复边界：** 差异的基准要与工作区/暂存区状态对齐。提交边界上只能描述净变化。
- **类型：** 越界 / 不一致

### 8. `AIDER-5845` — 中文文件名被转义，后续匹配不上

- **链接：** [PR #5845](https://github.com/Aider-AI/aider/pull/5845)（记录即修复 PR） · [修复提交 da9821cb7847](https://github.com/Aider-AI/aider/commit/da9821cb7847)
- **出了什么事：** 文件名含中文或重音字符时，"有改动的文件"列表返回带引号的转义字符串，后续步骤匹配不到真实路径。
- **机制：** Git 默认把非 ASCII 路径转义并加引号；解析器没有要求以 NUL 分隔的输出。
- **修复前：** 路径身份错了，提交或恢复会漏文件、错认文件。
- **修复后：** 用 NUL 分隔读取，拿到真实路径；纯 ASCII 路径和空仓库行为不变。
- **它约束的恢复边界：** "哪些文件算有改动"决定了提交和恢复覆盖的范围。路径身份必须准确，否则边界本身就是错的。
- **类型：** 越界 / 不一致

### 9. `AIDER-5085` — 索引损坏时启动崩溃，而不是报告损坏

- **链接：** [Issue #5061](https://github.com/Aider-AI/aider/issues/5061) · [修复 PR #5085](https://github.com/Aider-AI/aider/pull/5085) · [修复提交 a38747a7e778](https://github.com/Aider-AI/aider/commit/a38747a7e778)
- **出了什么事：** `.git/index` 被截断或损坏时，Aider 启动直接抛 `struct.error` 崩溃，而不是提示"仓库损坏"。
- **机制：** 读取索引条目的底层库抛出的不是 Git 异常，已有的损坏处理接不住。
- **修复前：** 一个坏索引等于无法启动，还附一屏报错。
- **修复后：** 探测已跟踪文件时捕获这类底层异常，走已有的"仓库损坏"提示。
- **它约束的恢复边界：** 损坏的持久化状态要被报告和处理，不能变成崩溃。启动阶段也必须遵守"坏输入不等于可以继续"。
- **类型：** 未拦住 / 卡住

### 10. `AIDER-5987` — 缺少 git 用户名时提交崩溃

- **链接：** [PR #5987](https://github.com/Aider-AI/aider/pull/5987)（记录即修复 PR） · [修复提交 4d5f67f20ac4](https://github.com/Aider-AI/aider/commit/4d5f67f20ac4)
- **出了什么事：** 仓库没有配置 `git user.name` 时，提交路径抛出未捕获的 Git 错误。
- **机制：** 读取原始用户名和邮箱的代码在异常保护之外，错误直接冒出去。
- **修复前：** 缺一个可选配置，整个提交动作就崩掉。
- **修复后：** 防御式读取，读不到就用配置里的作者/提交者身份兜底。
- **它约束的恢复边界：** 身份查询失败要被当作一种可处理的失败，而不是未捕获的崩溃。缺少可选信息不能升级成 harness 崩溃。
- **类型：** 未拦住 / 卡住

---

## 二、OpenCode（10 个）

### 11. `OPENCODE-39736` — 撤销选中了"已接收但还没落库"的消息

- **链接：** [Issue #39736](https://github.com/anomalyco/opencode/issues/39736) · [修复 PR #62727（核心侧）](https://github.com/anomalyco/opencode/pull/62727) · [修复提交 d96c28465b](https://github.com/anomalyco/opencode/commit/d96c28465b) · 另见[客户端侧 PR #65831](https://github.com/anomalyco/opencode/pull/65831)
- **出了什么事：** 助手回复到一半，用户插话又中断，再 `/undo`，提示 `Message not found`，最新的可见消息撤不掉。
- **机制：** 界面把"已接收但还没写入消息表"的输入显示出来，并把它当作撤销边界；服务端只在消息表里找边界，那时还没有这条。
- **修复前：** 界面上可见的消息被当成可撤销，但服务端解析不了，撤销失败并停在半路。
- **修复后：** 边界不在消息表里时，从"已接收的输入"解析；提交撤销时只删除收件箱里该边界之后的部分。
- **它约束的恢复边界：** 界面上可见的撤销边界必须和服务端真正落库的历史一致。服务端解析不了的边界，不能提供给用户当撤销点。
- **类型：** 越界 / 卡住 / 未拦住

### 12. `OPENCODE-54150` — 撤销已发送的提示，但这一轮还留在上下文里

- **链接：** [Issue #54150](https://github.com/anomalyco/opencode/issues/54150) · [修复 PR #54163](https://github.com/anomalyco/opencode/pull/54163) · [修复提交 29bdd1f558c7](https://github.com/anomalyco/opencode/commit/29bdd1f558c7) · 相关后续修复 [PR #65314](https://github.com/anomalyco/opencode/pull/65314)
- **出了什么事：** 发送后立刻 `/undo`，输入框恢复了，但那一轮仍在会话里，下一次请求还带着它；反复撤销重发会存下重复内容。
- **机制：** 界面依据一个滞后于服务端的"待处理"视图选择分支，并把取消接口返回的 204 当成"已经撤回"。可如果消息已经送达，取消是空操作；取消请求还可能先于发送请求到达。
- **修复前：** 撤销看起来成功，实际上这一轮已经进入模型上下文。
- **修复后：** 撤销排进每个会话的发送队列，等"是否已接收"确定后再执行；取消后回读消息；撤回接口明确返回"已撤回"或"已送达"。
- **它约束的恢复边界：** "输入被接收"和"输入被取消"必须是同一个确定的判断。暂存的撤销不能和模型上下文脱节。
- **类型：** 越界 / 不一致

### 13. `OPENCODE-56667` — 撤销之后 shell 命令被静默卡住

- **链接：** [Issue #56667](https://github.com/anomalyco/opencode/issues/56667) · [修复 PR #56691](https://github.com/anomalyco/opencode/pull/56691) · [修复提交 829405fac24e](https://github.com/anomalyco/opencode/commit/829405fac24e)
- **出了什么事：** `/undo` 之后执行 shell 命令，没有输出、没有转圈、也没有报错；重启仍在，直到随便完成一轮对话才恢复。
- **机制：** shell 命令不会提交暂存的撤销；命令其实跑了、输出也存了，但界面把它藏在"待提交的撤销"后面。
- **修复前：** 恢复状态把普通 shell 卡死，用户以为命令没执行。
- **修复后：** shell 成功启动后先提交当前撤销，再记录 shell 历史；启动失败则保留撤销/重做。
- **它约束的恢复边界：** 暂存撤销的生命周期不能跨过无关操作。恢复动作结束后，工作区要能继续正常使用。
- **类型：** 卡住

### 14. `OPENCODE-61550` — 分叉后同时回放新旧两版指令

- **链接：** [Issue #61550](https://github.com/anomalyco/opencode/issues/61550) · [修复 PR #61551](https://github.com/anomalyco/opencode/pull/61551) · [修复提交 192ba5d83cd9](https://github.com/anomalyco/opencode/commit/192ba5d83cd9)
- **出了什么事：** 历史分叉后，继承的基线已经是最新指令值 C，却又回放了旧的 B 更新，下一次请求里出现"B 覆盖前值"。
- **机制：** 分叉时把通知整段复制过来，没有标记那些"已经被继承基线取代"的条目。基线已经是 C，所以系统不会再生成纠正更新。
- **修复前：** 新旧两条指令同时出现在上下文里，模型看到互相矛盾的规则。
- **修复后：** 给被取代的复制通知打标记，保留行和 ID 供引用，但从模型上下文里排除。
- **它约束的恢复边界：** 分叉的基线要与复制过来的指令历史对齐。当前生效的规则只能有一份。
- **类型：** 不一致 / 越界

### 15. `OPENCODE-62027` — 撤销重建了基线，却留下矛盾的旧通知

- **链接：** [Issue #62027](https://github.com/anomalyco/opencode/issues/62027) · [修复 PR #62028](https://github.com/anomalyco/opencode/pull/62028) · [修复提交 b42e774ad970](https://github.com/anomalyco/opencode/commit/b42e774ad970)
- **出了什么事：** 连续改三次上下文设置，撤销到第二次，下一次请求的基线是最新值，却又带着一条旧通知说另一个值覆盖前值。
- **机制：** 撤销时重建了基线，但没有让撤销边界之前的通知失效；旧测试只检查系统提示，没有检查回放的消息。
- **修复前：** 同一个设置出现两个"当前值"。
- **修复后：** 撤销清空指令折叠时，把遗留通知标记为已取代，保留行和 ID，但不进入模型上下文。
- **它约束的恢复边界：** 重建基线必须同时清理旧规则。撤销后的上下文只能反映撤销点之后的状态。
- **类型：** 不一致

### 16. `OPENCODE-62138` — 撤销之后 `/goal` 永远不执行

- **链接：** [Issue #62138](https://github.com/anomalyco/opencode/issues/62138) · [修复 PR #62504](https://github.com/anomalyco/opencode/pull/62504) · [修复提交 a9693b0b1d5b](https://github.com/anomalyco/opencode/commit/a9693b0b1d5b)
- **出了什么事：** `/undo` 之后输入 `/goal`，界面显示目标已激活，但永远不开始执行。
- **机制：** 新提示会先提交暂存的撤销，但目标的启动走另一条"合成消息"通道，这条通道在撤销暂存期间被挂起；如果在命令之后再提交撤销，又会把刚排进去的启动消息删掉。
- **修复前：** 恢复状态把新排入的命令饿死。
- **修复后：** 只在两条会排队的路径上，在目标插件内部先提交暂存撤销，并在提交前重新读取会话。
- **它约束的恢复边界：** 暂存撤销不能阻止后续新工作进入队列。恢复完成后，队列里的命令必须能跑。
- **类型：** 卡住 / 越界

### 17. `OPENCODE-63282` — 迟到的暂存把已删除的撤销边界写了回去

- **链接：** [Issue #63282](https://github.com/anomalyco/opencode/issues/63282) · [修复 PR #66405](https://github.com/anomalyco/opencode/pull/66405) · [修复提交 ea97dd3f609b](https://github.com/anomalyco/opencode/commit/ea97dd3f609b)
- **出了什么事：** 一次迟到的暂存把已经被提交删除的撤销边界又写回去；此后每次发送都报 `Revert boundary message not found`，会话永久卡死。
- **机制：** 暂存动作在"检查边界是否存在"和"发布已暂存事件"之间还做了一段快照工作。这段时间里一次提交删掉了边界，迟到的写入又把指针恢复。
- **修复前：** 悬空的边界指针被持久化，会话再也发不出消息。
- **修复后：** 发布已暂存事件前再确认边界还在；提交时若边界已不存在，视为已经应用并清掉指针。
- **它约束的恢复边界：** 暂存与提交的发布顺序必须保证指针有效。提交之后不允许残留指向已删除边界的指针。
- **类型：** 越界 / 不一致 / 卡住 / 未拦住

### 18. `OPENCODE-61189` — 按字符串比较 ID，切错或切掉整段对话

- **链接：** [Issue #61189](https://github.com/anomalyco/opencode/issues/61189) · [修复 PR #57581](https://github.com/anomalyco/opencode/pull/57581) · [修复提交 c33a824a5dd5](https://github.com/anomalyco/opencode/commit/c33a824a5dd5) · 相关后续修复 [PR #66168](https://github.com/anomalyco/opencode/pull/66168)
- **出了什么事：** 撤销后界面隐藏了错误的消息；一次已提交的撤销甚至能把整段已加载的对话删掉；刷新也不一定恢复。
- **机制：** 客户端把消息 ID 当字符串比较，服务端按序号排序和删除。`msg_x_10` 会排在 `msg_x_9` 前面；当边界 ID 排在第一条已加载消息之前，切点变成 0，整段被切掉。
- **修复前：** 分叉 ID、大小写混合 ID、同毫秒 ID 都会导致切错位置。
- **修复后：** 增加"按边界在列表中的位置切分"的函数，app、client、TUI 三处统一使用。
- **它约束的恢复边界：** 客户端的边界比较要与服务端的顺序一致。转写完整性不能依赖 ID 的字典序。
- **类型：** 越界 / 不一致

### 19. `OPENCODE-37751` — 撤销还没完成，执行就已经开始

- **链接：** [Issue #37751](https://github.com/anomalyco/opencode/issues/37751) · [修复 PR #55394](https://github.com/anomalyco/opencode/pull/55394) · [修复提交 e29dc6a0ff75](https://github.com/anomalyco/opencode/commit/e29dc6a0ff75)
- **出了什么事：** 撤销还在暂存状态时，会话被唤醒或恢复，模型就开始继续执行；有时编辑后的重发在撤销完成前就被保存，顺序错乱。
- **机制：** 暂存动作和"排空队列"读取状态没有共用同一把收件箱锁，唤醒可以穿过尚未完成的快照恢复。
- **修复前：** 撤销和下一次修改交叉执行，工作区既不等于旧边界，也不等于新边界。
- **修复后：** 撤销暂存期间暂停执行；暂存与排空读取共用锁；收尾时重新读取边界并处理重试。
- **它约束的恢复边界：** 暂存撤销与执行准入必须互斥。跨收件箱和快照的恢复要么全部完成，要么完全不做。
- **类型：** 越界 / 不一致

### 20. `OPENCODE-44357` — 撤销后立刻重发，新提示被迟到的撤销删掉

- **链接：** [Issue #44357](https://github.com/anomalyco/opencode/issues/44357) · [修复 PR #55403](https://github.com/anomalyco/opencode/pull/55403) · [修复提交 da4198cd2efb](https://github.com/anomalyco/opencode/commit/da4198cd2efb)
- **出了什么事：** `/undo` 之后立刻重发恢复出来的提示，这条新指令被迟到的撤销一并删掉，界面显示"回退了 2 条消息"。
- **机制：** 已提交的撤销会删掉还在等待确认的替换输入；客户端又按 ID 顺序裁剪，可能把过期的读结果重新发布。
- **修复前：** 针对旧边界的一次撤销，吃掉了属于新边界的输入。
- **修复后：** 保留乐观插入的替换行，按边界位置裁剪，重新加载仍然存在的待处理项，拒绝过期读。
- **它约束的恢复边界：** 已提交的撤销只能处理它自己那个边界内的输入。新提示的所有权属于新边界，不能被旧撤销删除。
- **类型：** 越界 / 不一致 / 未拦住

---

## 三、链接汇总

| # | 案例 | 记录 | 修复 PR | 修复提交 |
|---:|---|---|---|---|
| 1 | `AIDER-882` | [Issue #882](https://github.com/Aider-AI/aider/issues/882) | —（直接提交） | [`3ce3799f8d`](https://github.com/Aider-AI/aider/commit/3ce3799f8d) · [`6fdb4f8214`](https://github.com/Aider-AI/aider/commit/6fdb4f8214) |
| 2 | `AIDER-5874` | [Issue #5874](https://github.com/Aider-AI/aider/issues/5874) | [#5881](https://github.com/Aider-AI/aider/pull/5881) | [`02b8799e9797`](https://github.com/Aider-AI/aider/commit/02b8799e9797) |
| 3 | `AIDER-5878` | [Issue #5878](https://github.com/Aider-AI/aider/issues/5878) | [#5892](https://github.com/Aider-AI/aider/pull/5892) | [`5307a3a0d7b4`](https://github.com/Aider-AI/aider/commit/5307a3a0d7b4) |
| 4 | `AIDER-5689` | [PR #5689](https://github.com/Aider-AI/aider/pull/5689) | 同左 | [`98ea8baed0ac`](https://github.com/Aider-AI/aider/commit/98ea8baed0ac) |
| 5 | `AIDER-6048` | [PR #6048](https://github.com/Aider-AI/aider/pull/6048) | 同左 | [`df90ed9db60b`](https://github.com/Aider-AI/aider/commit/df90ed9db60b) |
| 6 | `AIDER-5410` | [PR #5410](https://github.com/Aider-AI/aider/pull/5410) | 同左 | [`f95bffe7a4aa`](https://github.com/Aider-AI/aider/commit/f95bffe7a4aa) |
| 7 | `AIDER-6017` | [PR #6017](https://github.com/Aider-AI/aider/pull/6017) | 同左 | [`9c554ac72bce`](https://github.com/Aider-AI/aider/commit/9c554ac72bce) |
| 8 | `AIDER-5845` | [PR #5845](https://github.com/Aider-AI/aider/pull/5845) | 同左 | [`da9821cb7847`](https://github.com/Aider-AI/aider/commit/da9821cb7847) |
| 9 | `AIDER-5085` | [Issue #5061](https://github.com/Aider-AI/aider/issues/5061) | [#5085](https://github.com/Aider-AI/aider/pull/5085) | [`a38747a7e778`](https://github.com/Aider-AI/aider/commit/a38747a7e778) |
| 10 | `AIDER-5987` | [PR #5987](https://github.com/Aider-AI/aider/pull/5987) | 同左 | [`4d5f67f20ac4`](https://github.com/Aider-AI/aider/commit/4d5f67f20ac4) |
| 11 | `OPENCODE-39736` | [Issue #39736](https://github.com/anomalyco/opencode/issues/39736) | [#62727](https://github.com/anomalyco/opencode/pull/62727)（核心） | [`d96c28465b`](https://github.com/anomalyco/opencode/commit/d96c28465b) |
| 12 | `OPENCODE-54150` | [Issue #54150](https://github.com/anomalyco/opencode/issues/54150) | [#54163](https://github.com/anomalyco/opencode/pull/54163) | [`29bdd1f558c7`](https://github.com/anomalyco/opencode/commit/29bdd1f558c7) |
| 13 | `OPENCODE-56667` | [Issue #56667](https://github.com/anomalyco/opencode/issues/56667) | [#56691](https://github.com/anomalyco/opencode/pull/56691) | [`829405fac24e`](https://github.com/anomalyco/opencode/commit/829405fac24e) |
| 14 | `OPENCODE-61550` | [Issue #61550](https://github.com/anomalyco/opencode/issues/61550) | [#61551](https://github.com/anomalyco/opencode/pull/61551) | [`192ba5d83cd9`](https://github.com/anomalyco/opencode/commit/192ba5d83cd9) |
| 15 | `OPENCODE-62027` | [Issue #62027](https://github.com/anomalyco/opencode/issues/62027) | [#62028](https://github.com/anomalyco/opencode/pull/62028) | [`b42e774ad970`](https://github.com/anomalyco/opencode/commit/b42e774ad970) |
| 16 | `OPENCODE-62138` | [Issue #62138](https://github.com/anomalyco/opencode/issues/62138) | [#62504](https://github.com/anomalyco/opencode/pull/62504) | [`a9693b0b1d5b`](https://github.com/anomalyco/opencode/commit/a9693b0b1d5b) |
| 17 | `OPENCODE-63282` | [Issue #63282](https://github.com/anomalyco/opencode/issues/63282) | [#66405](https://github.com/anomalyco/opencode/pull/66405) | [`ea97dd3f609b`](https://github.com/anomalyco/opencode/commit/ea97dd3f609b) |
| 18 | `OPENCODE-61189` | [Issue #61189](https://github.com/anomalyco/opencode/issues/61189) | [#57581](https://github.com/anomalyco/opencode/pull/57581) | [`c33a824a5dd5`](https://github.com/anomalyco/opencode/commit/c33a824a5dd5) |
| 19 | `OPENCODE-37751` | [Issue #37751](https://github.com/anomalyco/opencode/issues/37751) | [#55394](https://github.com/anomalyco/opencode/pull/55394) | [`e29dc6a0ff75`](https://github.com/anomalyco/opencode/commit/e29dc6a0ff75) |
| 20 | `OPENCODE-44357` | [Issue #44357](https://github.com/anomalyco/opencode/issues/44357) | [#55403](https://github.com/anomalyco/opencode/pull/55403) | [`da4198cd2efb`](https://github.com/anomalyco/opencode/commit/da4198cd2efb) |

**合并状态（来自 JSON）：** 已合并 1 个（`AIDER-882`，直接提交）；关闭未合并但带测试 5 个（`OPENCODE-54150`、`OPENCODE-56667`、`OPENCODE-62138`、`OPENCODE-37751`、`OPENCODE-44357`）；其余为开放 PR。合并状态不用于降低证据等级。

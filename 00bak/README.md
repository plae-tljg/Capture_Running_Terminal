# 捕获运行中程序输出的测试记录

## 测试场景

测试脚本：`continuous_print.py` - 一个多线程程序，持续打印时间戳到终端

**核心问题**：程序已经在运行，输出直接到终端，没有提前重定向。如何事后捕获其输出？

## 测试方法及结果

### ❌ 无效方法

#### 1. 读取 `/dev/pts/N` 设备文件
```bash
pid=$(pgrep -fn continuous_print.py)
tty=$(ps -o tty= -p $pid | tr -d ' ')
stdbuf -o0 cat /dev/$tty | tee -a captured.log
```
**结果**：无输出。原因：`/dev/pts/N` 只能读取键盘输入，无法读取程序输出。终端是单向设备，显示的内容无法被其他进程回读。

#### 2. 读取 `/proc/<pid>/fd/1` 文件描述符
```bash
tail -f /proc/$pid/fd/1 | tee -a captured.log
```
**结果**：通常无效。当进程的 stdout 已连接到终端时，该文件描述符无法被其他进程读取。

#### 3. 使用 `strace` 附加到进程
```bash
sudo strace -p $pid -e write=1 -s 9999 -o python.log
```
**结果**：需要 root 权限，且系统默认 `kernel.yama.ptrace_scope=1` 时普通用户无法使用。即使有权限，也可能影响程序性能。

### ✅ 有效方法（但需要提前准备）

#### 1. 启动时使用 `tee` 重定向
```bash
python continuous_print.py | tee -a captured.log
```
**结果**：有效。但不符合"程序已经运行"的场景。

#### 2. 使用 `script` 命令记录整个会话
```bash
script -f session.log
python continuous_print.py
# Ctrl+D 退出 script
```
**结果**：有效。但需要在运行程序前启动 `script`。

#### 3. 在 tmux/screen 中运行并使用 `pipe-pane`
```bash
# 在 tmux 中运行程序后
tmux pipe-pane -o 'cat >> captured.log'
# 停止记录
tmux pipe-pane -o
```
**结果**：有效。但需要程序在 tmux/screen 中运行。

#### 4. 使用 `reptyr` 迁移进程（需要 root）
```bash
sudo reptyr -T $pid
# 然后在新的终端会话中记录
```
**结果**：理论上有效。但需要 root 权限或调整系统 ptrace 设置。

## 结论

**在普通用户权限下，如果程序已经在运行且输出直接到终端，无法事后捕获其输出。**

原因：
- 终端显示是单向的（程序 → 显示），没有 API 可以回读屏幕内容
- 进程的 stdout 一旦连接到终端，其他进程无法读取该文件描述符
- 需要 ptrace 权限的方法（如 `reptyr`、`gdb`）在默认系统安全策略下不可用

## 建议的解决方案

### 预防性方案（推荐）

1. **使用 `tee` 包装常用命令**
   ```bash
   alias runlog='function _runlog(){ "$@" 2>&1 | tee -a ~/session.log; }; _runlog'
   runlog python continuous_print.py
   ```

2. **默认在 tmux/screen 中工作**
   - 可以随时开启/关闭日志记录
   - 不影响程序性能

3. **使用 `script` 命令**
   ```bash
   script -f ~/session.log
   # 运行所有命令
   exit
   ```

### 如果必须事后捕获

- 提升权限：`sudo sysctl kernel.yama.ptrace_scope=0`，然后使用 `reptyr` 或 `gdb`
- 接受现实：已滚出终端缓冲区的输出无法恢复，只能从此刻开始记录

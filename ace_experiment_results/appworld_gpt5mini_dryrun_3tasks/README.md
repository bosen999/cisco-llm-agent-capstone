# ACE-AppWorld：GPT-5-mini 三任务 dry-run

本目录保存 Capstone 的小规模训练流程验证材料，任务为 `82e2fac_1`、`82e2fac_2`、`82e2fac_3`。三个任务的本地评估报告各有 2 项通过、0 项失败。这不是独立测试集评估，也不能推断总体成功率。

## 保存的材料

- `patches/`：两项已提交的本地修复的代码差异（仅清理一行尾随空白）；第一项修正本地及服务端的 evaluation 返回值解包，第二项只向并行 adaptation 传递 batch_size。原始提交号见 `provenance.json`。
- `configs/`：实际 dry-run 配置及其直接导入的基础配置。其余代码和 prompts 由固定上游提交提供。
- `playbooks/`：初始 playbook 和 dry-run 生成的最终 playbook；最终 playbook 是输出，不应作为本次复现的初始输入。
- `logs/`：16 条 LLM 调用的脱敏元数据，以及 terminal 日志的受限导出。提示词、回复、调用 ID、模拟账户及认证载荷全部省略，不能用于完整轨迹重放。原始日志保留在原本地 ACE-AppWorld 项目。
- `results/`：逐任务评估报告、版本信息及汇总。
- `environment.json`：本机 Python 和已安装包版本快照，不含环境变量、安装源或本地 editable 路径；这是环境记录，不是跨平台锁文件。
- `UPSTREAM_LICENSE`：上游许可证。此包不包含上游数据、数据库、虚拟环境、`.env` 或 API key。

## 成本与结果边界

`cost.txt` 中三项值分别为 0.01、0.02、0.04；16 条 LLM 日志的 cost 字段合计约 0.113804。两种来源的统计口径不同，均保留在 `results/summary.json`，不将其解释为最终账单。配置中的 0.25/任务与 1.0/整体是程序参数，不是服务商侧硬性消费限制。

模型服务可能变化；相同配置不能保证输出完全一致。本次整理没有重新调用付费 API，也没有重新执行实验。

## 从固定版本复现

在新的研究目录中执行以下步骤，避免覆盖原来的实验结果。需要 Git LFS 和 Python 3.11；安装步骤来自该上游版本的 README。

```bash
git clone https://github.com/ace-agent/ace-appworld.git ace-appworld-repro
cd ace-appworld-repro
git checkout -b reproduce/ace-dryrun 928e86877d34cd10eaba159606386f93a1765090
# 将 BUNDLE 设置为本交付目录的绝对路径
BUNDLE=/absolute/path/to/cisco-llm-agent-capstone/ace_experiment_results/appworld_gpt5mini_dryrun_3tasks
# 按顺序应用；每一步成功后再执行下一步
git apply --check "$BUNDLE/patches/01-evaluation-return.patch"
git apply "$BUNDLE/patches/01-evaluation-return.patch"
git apply --check "$BUNDLE/patches/02-sequential-batch-size.patch"
git apply "$BUNDLE/patches/02-sequential-batch-size.patch"
cp "$BUNDLE/configs/ACE_offline_no_GT_adaptation.jsonnet" experiments/configs/
cp "$BUNDLE/configs/ACE_dryrun_gpt5mini_3tasks.jsonnet" experiments/configs/
cp "$BUNDLE/playbooks/appworld_initial_playbook.txt" experiments/playbooks/
git lfs install
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install -e 'experiments[simplified]'
appworld install --repo
appworld download data
export APPWORLD_PROJECT_PATH="$PWD"
```

根据 `environment.json` 核对依赖版本。通过本地安全方式设置 `OPENAI_API_KEY`，不要在文档或命令历史中粘贴实际 key。确认预算和环境后运行（会产生 API 费用）：

```bash
mkdir -p experiments/dryrun_logs
set -o pipefail
appworld run ACE_dryrun_gpt5mini_3tasks 2>&1 | tee experiments/dryrun_logs/ace_gpt5mini_3tasks_terminal.log
```

新产生的日志包含完整载荷，需要重新脱敏和审核，不能直接加入本交付目录。不要对这 3 个 train 任务使用 test_normal/test_challenge 汇总命令并据此报告测试集成绩。

## 提交与检查

本交付包使用明确文件清单暂存；不要使用 `git add .` 或 `git add -A`。仓库原有 `metaclaw_experiment_results/runs/.DS_Store` 修改应始终留在暂存区之外。`.gitignore` 不会自动取消对既有文件的跟踪。

推送前检查 `git diff --cached --stat`、`git diff --cached --check`、完整 `git diff --cached` 和 `git diff --cached --name-only`。只推送 feature branch。`manifest.sha256` 记录交付文件的摘要；安全检查说明见 `SECURITY_REVIEW.md`。

# リエンジニアリング用 Skill 棚卸し｜2026-12-28

[仕様書 §1](RenCrow_Reengineering_Spec_v1.md) ／ [KIT 実行指示](reengineering-audit-kit.md)

Nyukimin 配下で RenCrow 検索に該当した53リポジトリと agent_skills の計54件を照合。52件のRenCrowツリーとagent_skillsのツリーから SKILL.md 99ファイルの本文を取得し、用途別に分類した。RenCrow_Code はリポジトリ情報上サイズ0、ツリー未取得。配置違い・サンプルを含むファイル数であり、独立した機能数ではない。GitHub上の確認であり、KIT端末の配布状況・ローカル限定版・動作確認は含まない。

採用7件、対象外64件、条件付13件、後続15件。

**判断**　既存Skill本体の変更と新規Skillの作成は当面不要。反復を判定する規則と記録形式を全体仕様に追加する。機械集計は既存の集計器・証跡で足りない範囲に絞る。各行のリンクは確認版。実行時は現行版と突合する。

| 区分 | 適用範囲 |
|---|---|
| 採用 | 調査・仕様化の該当工程で既存手順を使用。全手順の一括起動はしない |
| 条件付 | 該当する問題、対象、権限があるときだけ参照。実装、配備、実送信は含めない |
| 後続 | 実装・レビュー・配備等の別工程。今回は実行しない |
| 対象外 | 制作専用、環境管理、見本、重複入口、単体ツール等。調査対象コードから除外する意味はない |

## agent_skills（9件）

| 配置元 | 区分 | 用途・判断 |
|---|---|---|
| [analyze-codebase](https://github.com/Nyukimin/agent_skills/blob/36b28870753872ab797790d8199618eb1070a0c8/analyze-codebase/SKILL.md) | 採用 | 往復解析、差分更新、ギャップ照合 |
| [create-rule](https://github.com/Nyukimin/agent_skills/blob/36b28870753872ab797790d8199618eb1070a0c8/create-rule/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [create-skill](https://github.com/Nyukimin/agent_skills/blob/36b28870753872ab797790d8199618eb1070a0c8/create-skill/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [create-subagent](https://github.com/Nyukimin/agent_skills/blob/36b28870753872ab797790d8199618eb1070a0c8/create-subagent/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [debug-investigate](https://github.com/Nyukimin/agent_skills/blob/36b28870753872ab797790d8199618eb1070a0c8/debug-investigate/SKILL.md) | 条件付 | 該当する専門調査だけで参照 |
| [migrate-to-skills](https://github.com/Nyukimin/agent_skills/blob/36b28870753872ab797790d8199618eb1070a0c8/migrate-to-skills/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [skill-creator](https://github.com/Nyukimin/agent_skills/blob/36b28870753872ab797790d8199618eb1070a0c8/skill-creator/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [skill-installer](https://github.com/Nyukimin/agent_skills/blob/36b28870753872ab797790d8199618eb1070a0c8/skill-installer/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [update-cursor-settings](https://github.com/Nyukimin/agent_skills/blob/36b28870753872ab797790d8199618eb1070a0c8/update-cursor-settings/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |

## RenCrow_Workspace（1件）

| 配置元 | 区分 | 用途・判断 |
|---|---|---|
| [project-root/codex-skills/global-engineering-rules](https://github.com/Nyukimin/RenCrow_Workspace/blob/816acd54a31c9c0a8598408db15e05260c70e6c6/project-root/codex-skills/global-engineering-rules/SKILL.md) | 条件付 | 配布版の整合確認。共通規則の正本はEcoSystem |

## RenCrow_TTS（1件）

| 配置元 | 区分 | 用途・判断 |
|---|---|---|
| [tools/pronunciation_dictionary](https://github.com/Nyukimin/RenCrow_TTS/blob/56c946e2de78d7fd00ceda80438ed22335cb5871/tools/pronunciation_dictionary/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |

## RenCrow_CORE（44件）

| 配置元 | 区分 | 用途・判断 |
|---|---|---|
| [.agents/skills/aidesigner-frontend](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/aidesigner-frontend/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.agents/skills/figma-code-connect](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/figma-code-connect/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.agents/skills/figma-create-new-file](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/figma-create-new-file/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.agents/skills/figma-generate-design](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/figma-generate-design/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.agents/skills/figma-generate-diagram](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/figma-generate-diagram/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.agents/skills/figma-generate-library](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/figma-generate-library/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.agents/skills/figma-use-figjam](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/figma-use-figjam/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.agents/skills/figma-use-slides](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/figma-use-slides/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.agents/skills/figma-use](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/figma-use/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.agents/skills/goal-workflow-hardening](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/goal-workflow-hardening/SKILL.md) | 条件付 | 該当する専門調査だけで参照 |
| [.agents/skills/launch-readiness-qa-loop](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/launch-readiness-qa-loop/SKILL.md) | 対象外 | 同名別配置。COREのskills/core側を参照 |
| [.agents/skills/shadcn](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/shadcn/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.agents/skills/stt-debug-report](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.agents/skills/stt-debug-report/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.claude/skills/launch-readiness-qa-loop](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.claude/skills/launch-readiness-qa-loop/SKILL.md) | 対象外 | 同名別配置。COREのskills/core側を参照 |
| [.claude/skills/stt-debug-report](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/.claude/skills/stt-debug-report/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [prompts/skills/file_list](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/prompts/skills/file_list/SKILL.md) | 対象外 | 実行プリミティブ |
| [prompts/skills/file_read](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/prompts/skills/file_read/SKILL.md) | 対象外 | 実行プリミティブ |
| [prompts/skills/file_write](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/prompts/skills/file_write/SKILL.md) | 対象外 | 実行プリミティブ |
| [prompts/skills/shell](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/prompts/skills/shell/SKILL.md) | 対象外 | 実行プリミティブ |
| [prompts/skills/subagent](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/prompts/skills/subagent/SKILL.md) | 対象外 | 実行プリミティブ |
| [prompts/skills/web_search](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/prompts/skills/web_search/SKILL.md) | 対象外 | 実行プリミティブ |
| [skills/core/build-daily-source-brief](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/skills/core/build-daily-source-brief/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [skills/core/codebase-complexity-hotspot](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/skills/core/codebase-complexity-hotspot/SKILL.md) | 条件付 | 該当する専門調査だけで参照 |
| [skills/core/launch-readiness-qa-loop](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/skills/core/launch-readiness-qa-loop/SKILL.md) | 条件付 | 機能棚卸しのみ |
| [skills/core/rencrow-full-system-verification](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/skills/core/rencrow-full-system-verification/SKILL.md) | 採用 | 対象と証跡の照合。実行済みとは扱わない |
| [skills/core/rencrow-remediation-loop](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/skills/core/rencrow-remediation-loop/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [skills/core/rencrow-service-rebuild-restart](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/skills/core/rencrow-service-rebuild-restart/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [skills/core/stt-latency-debug](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/skills/core/stt-latency-debug/SKILL.md) | 条件付 | 該当する専門調査だけで参照 |
| [skills/core/understand-rencrow-graph](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/skills/core/understand-rencrow-graph/SKILL.md) | 条件付 | 該当する専門調査だけで参照 |
| [skills/core/viewer-live-verification](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/skills/core/viewer-live-verification/SKILL.md) | 条件付 | 該当する専門調査だけで参照 |
| [workspace/skills/backlog-maturation-revalidation](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/backlog-maturation-revalidation/SKILL.md) | 条件付 | 該当する専門調査だけで参照 |
| [workspace/skills/branch-review](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/branch-review/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [workspace/skills/delivery-verification](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/delivery-verification/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [workspace/skills/design-to-spec](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/design-to-spec/SKILL.md) | 採用 | 決定済み部分の契約化 |
| [workspace/skills/development-intake](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/development-intake/SKILL.md) | 採用 | 目的・範囲・所有者の確定 |
| [workspace/skills/finish-implementation-unit](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/finish-implementation-unit/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [workspace/skills/implementation-planning](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/implementation-planning/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [workspace/skills/log-ops](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/log-ops/SKILL.md) | 条件付 | 該当する専門調査だけで参照 |
| [workspace/skills/plan-conflict-ruling](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/plan-conflict-ruling/SKILL.md) | 条件付 | 該当する専門調査だけで参照 |
| [workspace/skills/rencrow-development-loop](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/rencrow-development-loop/SKILL.md) | 採用 | 全体の進行管理。仕様化で止める |
| [workspace/skills/systematic-debugging](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/systematic-debugging/SKILL.md) | 条件付 | 該当する専門調査だけで参照 |
| [workspace/skills/task-review](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/task-review/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [workspace/skills/tdd-task-implementation](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/tdd-task-implementation/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [workspace/skills/worktree-baseline-setup](https://github.com/Nyukimin/RenCrow_CORE/blob/8eb8e1493a3d157a8c60b11c1e20daa5b5ec7c67/workspace/skills/worktree-baseline-setup/SKILL.md) | 採用 | 作業ツリーと環境の読取確認 |

## RenCrow_PORTAL（1件）

| 配置元 | 区分 | 用途・判断 |
|---|---|---|
| [skills/rencrow-avatar-manager](https://github.com/Nyukimin/RenCrow_PORTAL/blob/f7cf265b311b9c83e391bbda7b1423ae0cd7870d/skills/rencrow-avatar-manager/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |

## RenCrow_Tools（6件）

| 配置元 | 区分 | 用途・判断 |
|---|---|---|
| [tools/observability/ren2_supervisor/skills/rencrow-switch-supervisor](https://github.com/Nyukimin/RenCrow_Tools/blob/ff7fa5022ce4412d1d010b9851b2cad4a157ae29/tools/observability/ren2_supervisor/skills/rencrow-switch-supervisor/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [tools/observability/switch_audit/skills/rencrow-switch-audit](https://github.com/Nyukimin/RenCrow_Tools/blob/ff7fa5022ce4412d1d010b9851b2cad4a157ae29/tools/observability/switch_audit/skills/rencrow-switch-audit/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [tools/quality/skill_ab/example_skill](https://github.com/Nyukimin/RenCrow_Tools/blob/ff7fa5022ce4412d1d010b9851b2cad4a157ae29/tools/quality/skill_ab/example_skill/SKILL.md) | 対象外 | サンプル |
| [tools/workspace/semantic_skills/skills/semantic-coding](https://github.com/Nyukimin/RenCrow_Tools/blob/ff7fa5022ce4412d1d010b9851b2cad4a157ae29/tools/workspace/semantic_skills/skills/semantic-coding/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [tools/workspace/semantic_skills/skills/semantic-development-cycle](https://github.com/Nyukimin/RenCrow_Tools/blob/ff7fa5022ce4412d1d010b9851b2cad4a157ae29/tools/workspace/semantic_skills/skills/semantic-development-cycle/SKILL.md) | 条件付 | assess相当の観測・原因分類のみ |
| [tools/workspace/semantic_skills/skills/semantic-refactoring](https://github.com/Nyukimin/RenCrow_Tools/blob/ff7fa5022ce4412d1d010b9851b2cad4a157ae29/tools/workspace/semantic_skills/skills/semantic-refactoring/SKILL.md) | 採用 | audit限定 |

## RenCrow_Movie（19件）

| 配置元 | 区分 | 用途・判断 |
|---|---|---|
| [.agents/skills/anatomy-reveal](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/anatomy-reveal/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/anatomy](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/anatomy/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/hairline-adopt](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/hairline-adopt/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/hairline-create](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/hairline-create/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/motion-design](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/motion-design/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-best-practices](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-best-practices/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-captions](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-captions/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-create](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-create/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-docs](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-docs/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-elements](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-elements/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-interactivity](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-interactivity/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-license](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-license/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-maps](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-maps/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-markup](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-markup/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-multimedia](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-multimedia/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-render](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-render/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-saas](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-saas/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-studio](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-studio/SKILL.md) | 対象外 | 映像制作・編集 |
| [.agents/skills/remotion-upgrade](https://github.com/Nyukimin/RenCrow_Movie/blob/b81674b360ebdbc08d47f9cdba74c9ba3876d76c/.agents/skills/remotion-upgrade/SKILL.md) | 対象外 | 映像制作・編集 |

## RenCrow_Switch_Core（18件）

| 配置元 | 区分 | 用途・判断 |
|---|---|---|
| [.agents/skills/rencrow-security-review](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.agents/skills/rencrow-security-review/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [.codex/skills/babysit-pr](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/babysit-pr/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.codex/skills/code-review-breaking-changes](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/code-review-breaking-changes/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [.codex/skills/code-review-change-size](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/code-review-change-size/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [.codex/skills/code-review-context](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/code-review-context/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [.codex/skills/code-review-testing](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/code-review-testing/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [.codex/skills/code-review](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/code-review/SKILL.md) | 後続 | 変更後の作業。調査段階では起動しない |
| [.codex/skills/codex-pr-body](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/codex-pr-body/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.codex/skills/path-types](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/path-types/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.codex/skills/remote-tests](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/remote-tests/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.codex/skills/test-tui](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/test-tui/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [.codex/skills/update-v8-version](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/.codex/skills/update-v8-version/SKILL.md) | 対象外 | 固有用途。共通の解析・収束判定は担当しない |
| [codex-rs/skills/src/assets/samples/imagegen](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/codex-rs/skills/src/assets/samples/imagegen/SKILL.md) | 対象外 | サンプル |
| [codex-rs/skills/src/assets/samples/openai-docs](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/codex-rs/skills/src/assets/samples/openai-docs/SKILL.md) | 対象外 | サンプル |
| [codex-rs/skills/src/assets/samples/plugin-creator](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/codex-rs/skills/src/assets/samples/plugin-creator/SKILL.md) | 対象外 | サンプル |
| [codex-rs/skills/src/assets/samples/review-agent](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/codex-rs/skills/src/assets/samples/review-agent/SKILL.md) | 対象外 | サンプル |
| [codex-rs/skills/src/assets/samples/skill-creator](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/codex-rs/skills/src/assets/samples/skill-creator/SKILL.md) | 対象外 | サンプル |
| [codex-rs/skills/src/assets/samples/skill-installer](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/a882c29c018c9059ae37476bb9337bf7a95ce3f5/codex-rs/skills/src/assets/samples/skill-installer/SKILL.md) | 対象外 | サンプル |

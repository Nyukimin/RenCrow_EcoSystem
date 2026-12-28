# RenCrow EcoSystem documentation

**障害時は最初に:** [サービス・ポート台帳と切り分け](endpoint-registry.md)。

この directory は ecosystem 全体にだけ適用される現行文書を置きます。
module 固有の API、設定、実装、テスト仕様は各 module repo が正本です。

## Read order

1. [Architecture](architecture.md) — 全体構造と依存方向
2. [Interaction surfaces](interaction-surfaces.md) — 現行PORTAL／CMDと段階実装中ASSISTANTの境界
3. [ASSISTANT boundary](assistant-boundary.md) — 段階実装中の生活Routine、CORE、端末の境界
4. [PORTAL–CORE contract](portal-core-contract.md) — 外部UIと中核runtimeの接続・公開境界
5. [Modules](modules.md) — 各 repository の責務
6. [Runtime layers](runtime-layers.md) — primary binaryと外部runtimeの配布境界
7. [Go distribution](go-distribution.md) — CORE正本に従うGo artifact、外部compute、optional sidecarの統合状態
8. [Binary placement](binary-placement.md) — control／compute／interaction hostへの配置規則
9. [Binary redeployment](binary-redeployment.md) — 配置済みbinaryとpinの整合、再build・再配置
10. [Go build identity](build-identity.md) — CI candidate、明示adoption、owner live identityの分離
11. [Installation](installation.md) — 現在利用できる導入方法
12. [Compatibility](compatibility.md) — version 固定と統合 release 手順
13. [Check Plan pruning](check-plan-pruning.md) — 検査前の不要check除外とEvidence契約
14. [Full-system verification](full-system-verification.md) — 全owner check、5 phase Plan、owner Evidence自己収集、receipt集約契約
15. [Backup and recovery](backup-and-recovery.md) — 通常backup、Migration Artifact、分散owner transport、復旧受入条件
16. [Test Execution Policy](test-execution-policy.md) — Canonical Test Plan拡張、Impact選択、Shadow CI、receiptと保守的Full fallback

[Host 207 transition](host-207-transition.md) — 現行CORE／PORTAL配置、旧206互換入口、Workspace取得元と緊急HDD復旧の受入境界。

## Documentation boundary

| EcoSystem に置く | 各 module に置く |
| --- | --- |
| 全体の目的と構成 | module の詳細設計 |
| repository 間の責務境界 | API・設定リファレンス |
| module 間の通信方向とsecurity境界 | endpoint payloadと内部実装 |
| 導入順序 | build・test 手順 |
| host roleごとのbinary配置 | Backend固有の起動引数、Model path |
| 配置済みbinaryとpinの整合 | module内部のbuild設定 |
| 動作確認済み version | module 固有 roadmap |
| 統合 acceptance | module 内部の障害調査 |

記述が競合する場合、module 内部の振る舞いは module repo の実装・テスト・
現行仕様を優先し、組み合わせと統合 release の主張は `ecosystem.yaml` と
この repo の検証記録を優先します。

[Pull前変更の再実装追跡表](stash-reimplementation.md) — 現行ID・schemaを維持した要求と受入条件。

[Codex efficiency rules](codex-efficiency.md) — 開発時の省トークン規定、8要求の受入条件、Tools集計、配布snapshot、端末設定の検査と移行。

Codexコンテキスト整理・要約・引き継ぎ仕様（v0.2草稿はrepo未収録・`Tmp/` に退避済み） — Codex内部を変更せず、現行指示・成果・残件を保持する外部整理CLIと公式機能による引き継ぎ。実運用効果と新セッション引き継ぎは未完了。

[作業別の追加ルール](agent-task-rules.md) — AGENTSから該当作業の節だけ参照。

[WORLD redesign R00–R05 integration record](world-redesign-r04-integration.md) — Mock縦断PoC、Atlas是正、R05 source検証と未確認境界の横断受入証拠。

[WORLD v1.4.0 / StoryPlayer integration](world-storyplayer-integration.md) — 共通WORLD、StoryPlayer、HOUSEのowner境界と将来の実装順。設計採用・製品未実装。

[WORLD R08–R10 未決事項とルミナ決定案](world-r08-r10-open-decisions.md) — CORE projection契約、復元epoch、R09/R10生活行動、canonical route、geometry PoCの決定案と実装順序。

- [共通・module固有ルールの配置](rule-layout.md): 指示の正本、適用条件、配布と検証。

- [全モジュール・リエンジニアリング仕様書 v1.1](RenCrow_Reengineering_Spec_v1.md) — 設計案。全モジュールの棚卸し、責務・処理経路の再設計、再利用判断、AI実装の再発防止と段階移行。

- [KIT向け全モジュール調査指示書](reengineering-audit-kit.md) — 当面はGoを使用し、別言語での全面再実装にも使える仕様と網羅性検査を定義。

- [リエンジニアリング用Skill棚卸し](reengineering-skills.md) — 既存手順の採否と参照版。反復解析の条件は全体仕様§1を参照。

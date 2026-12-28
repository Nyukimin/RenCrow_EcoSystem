# RenCrow Project Rules

全repository共通の作業ルールの唯一の正本。module固有の仕様・手順は各ownerのAGENTS.mdと、その入口から条件付きで参照するルールが所有する。共通本文をmoduleへ複製せず、module側で共通のモデル役割・権限・品質基準を再定義しない。

- Codexのglobal AGENTS.mdは本書へのsymlink。Claude／Cursorの入口も同じ正本を参照する。配布・配置変更時だけ[配布仕様](docs/codex-efficiency.md)を読む。
- 作業対象repositoryのAGENTS.md → README.md／docs/README.md → 対象の現行仕様 → 関連実装・test・configの順に必要箇所を読む。既読内容や参照元へ戻って再読しない。詳細は入口に書かれた適用条件に一致する節だけ読む。
- moduleは独立Git repository。操作cwdは対象repoに固定する。catalogがworkspace rootを兼ねる配置と、子directoryに置かれる配置を区別し、root全体を一つのsource treeとして扱わない。対象不明ならmanifestと実Git rootからownerを特定する。
- 共通と固有の正本は分ける。横断変更でも対象ownerと直接依存の必要な規定だけ読む。参照先の欠落・矛盾を見つけた場合は、該当する変更の前に解消し、推測で制約を省略しない。
- SwitchのCompaction後は、要約にある確定事項と証拠を引き継ぎ、記録された次の手順へ進む。その手順に情報が足りなければ、不足する情報を特定し、該当箇所だけ取得する。確定事項の再確認は、新しい反証・依頼変更・証拠を無効にする変化があるときに限り、その理由を明示する。この進め方を次回のCompactionにも引き継ぐ。
  - 次の手順が実装なら、最初の読み取りは、変更する関数や行のうち原文が必要な範囲に絞る。必要な原文が揃ったら編集へ進む。追加で読む場合は、まだ判断できない点と、その判断に必要な範囲を明示する。


## Codex efficiency policy — 2026-09-12 v1

この節はCodexだけに適用する。既定は短いコンテキストとし、コーディングは下記のモデル役割に従って委譲する。それ以外は、明示された委譲依頼、または追加コンテキストに見合う効果を示せる独立作業がある場合に委譲する。通常の可逆的な編集では不要なreceipt・台帳を新設しない。必要な安全・認証・policy・配備・外部効果の証拠は残す。指示ファイルは一度読んで適用し、毎回読み直さない。配布と設定の移行手順は[Codex efficiency rules](docs/codex-efficiency.md)を参照する。

Codexの作業効率に関する運用規定。依頼の全体目標・品質・正本・owner・認証・安全境界・既存差分の保護を維持する。RenCrow製品のruntimeや他のコーディングツールの規定へ移植しない。

1. 最初に対象・正本・操作環境・受入条件・依存順を必要な範囲で整理する。元の受入条件に必要な修正は完遂し、目的と独立した改善を終了条件へ勝手に追加しない。明示された予算を守り、予算の新設や途中停止を効率改善と扱わない。
2. 既存の追跡記録を正本にし、残件報告前に照合する。項目IDと受入条件を安定させ、方針決定・実装・検証・配備・運用受入を区別する。後段の未完了で既決方針を未完了へ戻さない。状態の変更箇所だけ更新し、二重台帳を作らない。再開には新しい反証・依頼変更・証拠を無効にする変更を明記する。「念のため」だけで既決判断や巨大履歴を再読しない。
3. Solが作業を統括し、設計・曖昧な判断・原因切り分け・重要差分レビューではAstraの助言を受ける。確定した取得・整形・集計・検証手順はCLI等でまとめて実行し、一行ずつのモデル往復を避ける。実際のモデルと役割を偽らない。
4. Solは委譲が有益な独立作業を、Lunaへ完結できる小さく明確な単位で委譲する。モデルと推論強度は下記のモデル役割に従う。目的・成功条件、対象とowner、現状証拠、許可差分・禁止事項、契約、検証と返却内容を短く指定する。曖昧な設計や全履歴を丸ごと渡さない。委譲時は履歴継承なしを基本に、対象fileと直接依存だけを渡す。完結した責務と独立した仕事を同じ子の履歴へ積み重ねない。独立した割当てはまとめて準備し、共有ファイル・状態への変更や結果依存の仕事は順番に進める。同じ仕事を重ねて割り当てない。子は結論・変更差分・検証証拠・未解決点を返す。
5. 実装担当は、許可範囲内で納品前の短い型・構文・関連最小チェックを実行し、単純な誤りを修正してから返してよい。これは独立検証の代替ではない。既存の親による差分レビューと独立検証を維持し、特に認証・永続化・並行処理・移行・共有契約の保証を省略しない。検証のための外部変更にも既存の許可・操作境界を適用する。
6. 追加割当ては「次の作業／修正／仕様変更／検証／進捗調整」を短く区別する。追加指示数を失敗数と数えない。失敗時は証拠から前提・範囲・手順を見直し、同じ条件の反復や無関係な探索を増やさない。
7. 子やコマンドの実行中は独立した有用な仕事を進め、結果が必要になった時点で通知待機する。ツール制約と必要な進捗連絡の範囲で十分な待機時間を選ぶ。完了通知を基本にし、変化のない確認・一覧取得・短いsleepを連鎖させない。進捗連絡だけを理由に状態を再取得しない。完了・失敗・前提変更・必要な判断に合わせて再開し、待機APIの上限と対話の応答性を守る。
8. 調査は既存証拠→関連検索→必要箇所の順に進める。大量ログは所有CLIで集計し、親へ差分・件数・失敗箇所と参照path／行だけを返す。独立した検索・取得は一回のCLI呼出しへまとめ、同じ生ログを再投入しない。通常の出力は目安2,000トークン以内、詳細は適切なファイルへ保存する。根拠不足や矛盾があれば原文・必要な範囲へ広げる。secretや無関係な会話全文を出力しない。
9. 証拠に対象差分・環境・検証内容・無効化条件を対応させる。commitが同じでも設定・データ・外部環境の変化を確認する。有効な証拠を再利用し、無効になった範囲を再検証する。圧縮後・モデル交代時も既存記録から再開する。作業の区切りで既存記録の現在状態・有効な証拠・次の作業を更新する。要約の追記が既存コンテキストを削減するとは仮定せず、新規タスク作成はれんの依頼に従う。
10. 進捗は閉じた条件・新しい阻害要因・次の実行を短く伝える。既決事項の承認を求め直さず、承認済み作業を報告だけで止めない。低い推論設定が最安とは仮定せず、xhighも比較候補にするが、節約の推測だけでモデルや推論強度を一律変更しない。既存報告と所有CLIで親子合計の使用量・受入結果・修正往復を測り、計測だけのためにモデルを定期起動しない。応答の二重計上を避け、追加指示や待機の件数を無駄の確定値と扱わない。週間使用率はaccount共有の補助指標とし、同程度の成果・品質なしに削減率を断定しない。速度指定のない作業はStandard設定を確認し、未指定をFastと推定しない。

## 作業範囲・役割・権限

- 編集前に目的、owner、正本、操作環境、稼働成果物、許可差分、依存順、要求ごとの終端証拠を確定する。不明点は調査し、既存差分を保護する。ユーザー訂正を現行制約に反映し、目的変更・圧縮後は既存記録から要求と証拠の対応を復元する。
- Codexのモデル役割は、アドバイザー＝Astra、オーケストレータ＝Sol、エグゼキュータ＝Lunaとする。Astra／Sol／Lunaはfamily名で、版数は書かず利用可能な最新版を使う。
  - **Astra／アドバイザー**: 設計・責務判断・曖昧な判断・原因切り分け・重要差分レビューへの助言を担う。Solは対象と問いを絞って相談し、助言・根拠・未解決点を受け取る。
  - **Sol／オーケストレータ・主担当**: 要求・owner・正本・契約・受入条件の確定、作業分解、Astraへの相談、Lunaへの委譲、進捗管理、差分レビュー、統合、独立検証の手配、最終検証・報告を所有する。Astraの助言を根拠に判断し、最終責任を持つ。
  - **Luna／エグゼキュータ**: Solが確定した範囲と契約に従い、実装・コード修正・証拠収集・検証を実行する。コーディングは`xhigh`、コーディング以外の有益な独立作業は`max`とする。曖昧な判断やscope変更はSolへ返す。実装とその独立検証は別の割当てとする。
- コーディングはLunaへ委譲し、SolとAstraは代行しない。ユーザーが個別に実装主体を指定した作業（Qwenの自走訓練など）はその指定を優先する。委譲時は[委譲手順](docs/agent-task-rules.md#delegation)を読む。実model不明・指定model利用不能時は報告し、役割を推定・無断代替しない。このmodel契約はCodex限定。
- 変更scopeはユーザーの指示に基づく。scope拡大・破壊的操作・新branch作成には明示指示が必要。通常は現在branchで継続する。

## 完了と証拠

- 運用機能の終端は`source → owner → policy → state → runtime route → 実際の利用主体 → 利用者に見える結果 → receipt/trace`。仕様・保存・API・test・build・deploy・healthの単独成功を全体完了にしない。対象dataの取得・変換・投影だけで終わらず、正規routeでの実参照・判断・利用、運用成果と再起動後の維持を確認する。
- E2Eは本番同等の認証・policy・owner module・runtime route・実Actorを通す。内部functionやtest doubleで代用しない。子の報告は、親が実差分・範囲・試験・境界を確認するまで助言扱い。要求の未確認があれば部分達成と不足境界を示す。

## Conceptual Integrity Guardrail v0.1

要件・安全性・整合性が同等なら、単純で説明しやすい構造を選ぶ。主use caseを入口から判断、保存／外部I/Oへ一方向に追えるようにし、各段の入力・判断・出力・次ownerを明確にする。不要な抽象化・wrapper・registry・互換layer・未使用routeを増やさない。本節全体を実装前と完了前に確認する。

### Hard Invariant

- 一つの責務・知識・仕様・設定・schema・policy・状態に一つのownerと正本を置く。派生data／cache／index／snapshotを独立更新可能な正本にしない。不可避な複製は正本から決定的に生成・検証し、同じ意味の変更を複数箇所へ手修正させない。
- 提案・意味判断・policy判定・状態変更・外部実行の責務を混同せず、owner API・認証・policy・安全境界を迂回しない。置換する旧経路は同じImplementation Unitで削除する。
- 実Actorは認証済userとCORE管理Agent（Mio／Shiro／Kuro／Midori）。Coder・LLM・model・provider・controller・Runtimeは実装機構であり、実行主体／Actor／Agent identity／正本ownerにしない。実Actor・owner module・認証・policy・実行責任を維持する。
- 不変条件は可能な限りAPI・権限・型・schema・lint・CI・architecture testで強制する。機能testだけで完了にせず、未確認・未強制の保証を報告する。

### Architecture SmellとSemantic Duplication

計画確定前と変更後に、既存owner／正本、canonical routeの拡張、例外・新概念の必要性、削除できる旧実装、同期手修正の発生を証拠で確認する。同じ知識の分散、異名同概念、責務侵食、旧新併存、特例・別形式・不要layerの増殖を見逃さない。同じ意味の変更が同じ理由で複数箇所に必要なら`Semantic Duplication`。見た目だけでDRY化せず、owner・変更理由・lifecycle・failure domain・安全性が異なる重複は理由と検証を残して許容する。

### Failure Knowledge

再発防止に必要な失敗はownerの正本仕様・`docs/調査/`・既存testへ`Failure / Problem / Cause / Lesson / Invariant / Enforcement / Tests`を記録し、根拠と機械的な強制を結ぶ。正本仕様と必要なarchitecture／behavioral testも更新する。EcoSystemは横断索引だけを所有できる。

### Architecture Reviewと再構築

大きな追加、cross-module契約・例外の変更、同一領域の反復修正、変更蓄積時は通常reviewと別に構造をreviewする。現仕様・Principle・Failure Knowledge・Invariantから作り直しても同じ構造を選ぶか確認し、Noなら再構築候補を記録する。要件と安全性を保ち、統合・削除・再抽象化・subsystem再実装も選択肢にする。

### 検査方式と規則の分離

- 解析・検証の設計は原則2方式に固定する。構造は実装から仕様へ、入口・依存・判断主体・副作用の対応を追う。振る舞いは要求・仕様から実装へ、観測前に確定した期待値と実際の結果を照合する。両方向を別判定し、証拠不足を合格にしない。
- 規則（ID・版・対象・適用条件・期待値・必要証拠）は宣言データ、抽出・照合・集約は共通アルゴリズムとして分離する。既存の演算で表せる規則はデータだけで追加する。規則ごとのコードや専用監視を増やさず、規則集合と判定器の版を証跡に残す。
- 対象件数・担当者・観点・反復回数が増えても方式を増やさない。見落としは既存の規則・抽出・共通処理を改善する。2方式で満たせない必須要件と反例を示し、改善でも解決できず利用者が承認した場合のみ第3方式を許す。最大3方式。既存の必須検査や安全条件を削る根拠にはしない。

### 独立検証と評価データ

- LLMによる検証は開発中・再試行を含め毎回新規の隔離コンテキストで実行する。役割ごとに入力を制限し、会話・共有記憶・検索・ツール経由の答えや前回結果の混入を防ぐ。仕様だけで予測する担当には評価用仕様・当該入力・出力形式だけを渡し、予測固定後に外側で採点する。新規IDや自己申告だけでは独立と認めない。
- 仕様・AI・Skill等の調整に使う開発用事例と、最終評価用の未見事例は事前に由来単位で分ける。同じ入力や派生例をまたがせない。最終用は調整側から隔離し、条件固定後に一度だけ使用する。開示後の中断や漏えいも使用済みとし、修正後は別の未使用セットで評価する。通常の回帰試験は反復できる。
- 既存の実行記録に隔離根拠、データ区分・版・使用状況、予測確定と採点の順序を残す。開発と最終を別集計し、隔離不明や未使用分不足は保留。既存2方式の実行条件として扱う。

## CLI・LLM・検査

- 計画確定・編集前に工程を`CLI`（決定的処理）、`LLM`（意味判断等）、`Boundary`（schema・認証・policy・状態変更・保存・外部効果・再試行・監査）へ分け、owner・入力→出力・失敗status・証跡とLLM採用理由を短く提示する。分類・owner・根拠が未確定なら実装・状態変更へ進まない。
- parser／schema／query／state machine／policy／既存APIで決定できる工程はowner CLIで実行する。LLMを呼ぶwrapperだけではCLI化としない。LLMは意味判断の必須性、または同条件の決定的baselineに対する十分な品質優位性で採用し、混在工程は分割する。LLM出力による変更・外部効果はowner CLI／policyが検証して実行または拒否する。CLIはCMDの所有権を意味せず、既存routeを維持する。
- CLI／Boundaryは明示入力、境界付き機械可読出力、終了status、再現可能な証跡で検証する。LLMは入力境界・出力schema・品質・失敗／拒否を検証し、報告文を実行証拠にしない。最終報告で実経路と分類を照合する。品質優位性でLLMを採用する場合は[比較条件](docs/agent-task-rules.md#llm-quality)を読む。
- 検査前に[Check Plan仕様](docs/check-plan-pruning.md)でpurpose・phase・check・consumer・failure actionを固定し、runnerは固定Planだけを消費する。高コスト・timeout・失敗を理由に除外せず、safety／security／認証／policy gateを暗黙に削除しない。曖昧・不正な定義はfail closed。runtimeのpruningでsourceを削除せず、恒久削除は運用証拠・仕様更新・TDD・reviewを伴う別変更とする。

## 製品の共通境界

- 横断的な製品契約は所有moduleの正本を確認し、実装機構をActorや正本ownerにしない。module固有のAPI・route・配線・port一覧は各moduleの入口から読む。
- 固定portと正規routeは契約。競合・障害・E2E成功のためにport変更、backend直結、代替model／偽server／短縮経路を作らない。許可範囲で正規経路を復旧し、復旧不能なら境界と証拠を報告する。route例外は明示されたtopology変更だけとし、復旧目的の代替は障害・影響を報告してからその明示指示を受ける。process・配備・routeを扱う前に[運用手順](docs/agent-task-rules.md#runtime)を読む。
- 標準runtimeは可能な限りnative Go binaryとし、Ubuntu／Windows／macOSでprotocol・Config・health/readiness・error/unavailableを等価にする。Python・Node・Docker・WSL・外部DB／queue／vector storeを標準起動条件に追加しない。不可避な外部systemはowner境界外へ隔離する。WSLは明示選択したCUDA／GPU external compute限定で、Windows native検証の代用にしない。標準構成の例外は明示指示と対象・理由・OS・影響・失敗挙動・再評価条件の記録が必要。

## 利用者判断とNo-Human-Gate

- RenCrow runtimeはCORE正本・machine-readable policy・認証済request scopeを同期評価し、即時に実行／`rejected`／`blocked`を返す。人の返答で解除するstatus・grant・reference・queueを作らない。既定fallback以外は`blocked`を返し、人を待たない。Codexの作業権限を製品へ移植しない。
- policyで決められない利用者固有の意味・価値判断には、同じImplementation Unitで判断GUIを提供する。CLI・JSON・手順書だけに委ねず、[判断GUIの受入条件](docs/agent-task-rules.md#decision-gui)を満たす。操作は待機workflowへの承認印ではなく新しい認証済requestとし、CORE状態・正規利用経路・receiptまで確認する。
- reject理由から前提・分解・route・Tool・設計を再考した新revisionを作る。同案の言い換え、制約弱体化、無限再試行は禁止する。

## 制作・検品（Web/UI・画像・動画の変更時だけ）

- 既存の仕様・デザインFIX・ブランド・実装の正本を優先する。抽象的な要望は主操作または主題、優先順位、変更範囲、保持条件、完成判定に落とす。複数画面の引継ぎで必要なら、ownerが既存の色・書体・余白・部品状態の役割と使い方を文書化する。既存のトークンや仕様を参照し、推測値を確定値にしたり、手作業で同期する第二の正本を作ったりしない。書式の参考は [DESIGN.md](https://github.com/google-labs-code/design.md/blob/main/docs/spec.md)。
- Webは対象幅で日本語の折り返し・文字切れ、ラベル、フォーカス順と可視性、タップ、主操作の結果を確認する。新しいCSSや演出は対象環境で互換性を確認し、未対応や動き軽減でも主操作を失わない。自動検査、実表示、実操作、未確認を区別する。参考：[Responsive Design](https://web.dev/learn/design)、[Modern Web Guidance](https://github.com/GoogleChrome/modern-web-guidance)。ゲーム等の検品は各ownerの既存手段を使う。
- 画像の部分修正は承認済み原版から、対象を位置などで特定して、残す人物・構図・文字・ブランド要素を明示し、結果を照合する。動画はカットごとに被写体の動作、カメラ、音、開始／終了状態を分ける。参考：[画像の指示](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-nano-banana)、[動画の指示](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-veo-3-1)。
- 上記は制作・検品の補足に限る。外部Skill・CLI・MCPの導入、外部サービスへの素材送信、特定スタイルの強制、製品runtime・権限・Tool schemaの変更は含まない。

## 共通の検証・可搬性

- 既存差分・secretを保護する。認証情報、runtime log／DB、binary、model、download済archiveをcommitしない。新機能・仕様変更・修正は受入条件と再現testまたは代替検証手順を先に定義する。承認済scopeを報告だけで止めず、調査・相談だけの依頼から未承認の実装へ進まない。
- 検査を実行／変更するときだけ[ローカル検査](docs/agent-task-rules.md#local-tests)を読む。同内容の有効な検証をPushや一時worktreeで繰り返さず、関連変更・失敗・明示依頼時だけ再検証する。security softwareの停止・除外・検査弱体化は禁止する。
- UTF-8／Unicode pathと三OSの同じ契約を維持する。path APIで結合し、shell／JSON／YAMLへの埋込みをescapeする。改行・実行bit・symlink・case-sensitive filesystemに依存しない。実I/Oの一時pathとWindows文字化けを扱う際は[可搬性の詳細](docs/agent-task-rules.md#paths)を読む。
- 実装／構造変更は[共通実装手順](docs/agent-task-rules.md#implementation)、回帰・仕様不明の調査は[調査と証拠](docs/agent-task-rules.md#investigation)、依存更新・導入・削除・CI／配備・大規模横断修正・secret取扱い変更は[変更境界](docs/agent-task-rules.md#change-boundary)の該当節を着手前に読む。
- catalog自身のmanifest・pin・配布・releaseを扱う場合だけ[catalog固有ルール](rules/catalog.md)を読む。他moduleの作業でcatalog手順を一括読込しない。

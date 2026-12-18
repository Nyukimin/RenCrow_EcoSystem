# Modules

| Repository | Product role | Distribution | Runtime relationship |
| --- | --- | --- | --- |
| `RenCrow_EcoSystem` | 公式入口、構成、互換性、統合 release | metadata/docs | 各 release を参照する。実行されない |
| `RenCrow_CORE` | 中核server、Debug Viewer、Persona、Memory、同期policy判定、routing | required binary | runtimeの中心 |
| `RenCrow_ASSISTANT` | 個人・家族向け生活Routine、PUSH、端末配信、COREへのTask移譲 | development binary | 手動通知CLIを提供。常駐server、Routine、ack／snooze、端末clientは未実装 |
| `RenCrow_PORTAL` | 外部利用者向けChat／IdleChat／Games Web UI、PuruPuru overlay | optional/recommended binary | allowlist内のCORE Public APIだけを中継 |
| `RenCrow_BOARD` | 独立した会話・配送基盤。チャンネル、スレッド、メンション、受信箱、MCP/HTTP/SSE | optional Go binary（planned、ローカルMVPあり） | BOARDの会話DBはBOARDのみが所有。Hosted Agent実接続、PORTAL統合、公開運用は未受入 |
| `RenCrow_CMD` | CORE Public API用CLI (`rencrowctl`) | optional/recommended binary | CORE Public API操作とCORE／PORTALのprocess entrypoint |
| `RenCrow_LLM` | Execution RoleをBackend／Modelへ接続するRenCrow LLM Gateway／RenCrow LLM Runtime | optional Gateway binary + Runtime binary + external compute | 正式経路は`CORE -> Gateway -> Runtime -> Backend -> Model`。compute hostへRuntime、Backend、Modelを配置 |
| `RenCrow_STT` | 公開音声契約と認識target差を吸収するGo Gateway | optional binary + external compute | COREから音声を受け、STT targetの結果を正規化 |
| `RenCrow_TTS` | character／style／voiceを解決して合成target差を吸収するGo Gateway | optional binary + external compute | COREから発話要求を受け、TTS targetへ接続 |
| `RenCrow_Vision` | 画像・動画認識interface | optional Go binary + external compute | `rencrow-vision`がCOREからraw mediaを受け、Wildで解析して正規化結果を返す |
| `RenCrow_GAMES` | world、rules、title-local controller、決定論的executor、Replay、Observer | optional extension | COREから起動され、resultとObserverFrameをCOREへ返す |
| `RenCrow_TRADE` | 金融Source、学習、Replay、銘柄選別、撤退契約、Portfolio risk、TradeGate、Ledger | optional Go binary | CORE private contract配下。Broker／Paper／LIVEは未実装 |
| `RenCrow_Tools` | 開発、変換、検証、browser sidecar、任意のNDLOCR-Lite OCR helper | tooling | CORE / Worker と開発運用を補助 |
| [RenCrow_Bench](https://github.com/Nyukimin/RenCrow_Bench) | モデルの役割適性を測る課題・採点器・実行ランナー・測定の版情報 | optional development tooling | 開発時の評価を所有。Agent配置・routingの正本はCORE |
| [RenCrow_Roblox](https://github.com/Nyukimin/RenCrow_Roblox/blob/main/README.md) | Roblox用ローカルゲーム生成と、SSH経由の公式Windows Studio MCPによる制作・プレイテストを行うGo開発CLI | optional tooling | 独立した開発CLI。CORE live Agent連携、自動公開・広告・課金、本番配備は未実装 |
| `RenCrow_Image` | 描画・画像生成interface | optional Go binary + external compute | `rencrow-image`がCOREから生成要求を受け、ForgeNeo／Z-Image等のbackendへ接続 |
| [RenCrow_Switch_Core](https://github.com/Nyukimin/RenCrow_Switch_Core) | OpenAI Codexの非公式Fork、開発用clientと独立Compaction候補CLI | optional development tooling | Codex-switchの起動対象。launcher／Gateway／BackendはRenCrow_LLMが所有し、COREのActor・routing正本は変更しない |
| `RenCrow_Harness` | 委譲された子Task、Run／Action／Attempt、Session、Tool原本、checkpoint、再開、Context再構成を所有する独立実行プログラム`rencrow-harness`。planned（採用済み設計・未実装。source pinとbinary配備は未設定）。境界の正本は[CORE 04「RenCrow_Harness委譲境界」](https://github.com/Nyukimin/RenCrow_CORE/blob/main/docs/04_%E3%82%A2%E3%83%BC%E3%82%AD%E3%83%86%E3%82%AF%E3%83%81%E3%83%A3%E6%A6%82%E8%A6%81.md#rencrow_harness%E5%A7%94%E8%AD%B2%E5%A2%83%E7%95%8C) | optional Go binary（planned） | 人が直接使うCLIと、COREが`serve --stdio`で使う同じService。Agent、Persona、長期Memory、LLM backendは持たず、推論はRenCrow LLM Gatewayの正規Public APIだけを呼ぶ |
| `RenCrow_WORLD` | living-state runtime（計画）。R05の独立Go WORLD kernel、入力検証、one-shot inspect CLIはsource実装済み。R04のMock World read bridge（CORE／PORTAL）は本moduleの実装ではない。WORLD、CORE、PORTALの契約は各owner repositoryが持つ | planned runtime（source commitは実在、release／source pin／binary配備は未設定） | WORLD serviceは未実装・未稼働。実装後にCOREと接続する計画 |
| `RenCrow_StoryPlayer` | 物語のAuthoring、Narrative Manager、Producer/Validator、Presentation Package、Renderer/Playbackのowner。WORLDの事実、COREのActor/Memoryを複製しない | planned runtime（仕様のみ、source pin／binary配備は未設定） | [StoryPlayer実装仕様](https://github.com/Nyukimin/RenCrow_StoryPlayer/blob/main/docs/implementation-spec-v1.4.md)を正本とし、将来WORLDの確定参照からPackageを制作・再生する |
| `RenCrow_Workspace` | `~/.rencrow/workspace`のportableな非secret snapshot | snapshot | backup／復旧用。`~/.rencrow/workspace`自体が実行時の正本であり、runtime serviceではない |

## Music

| Repository | Product role | Distribution | Runtime relationship |
| --- | --- | --- | --- |
| [RenCrow_Music](music-integration.md) | Project、制作計画、生成ジョブ、不変音源、編集版、測定と権利根拠のowner | optional Go binary `rencrow-music`、development | CORE Worker → 認証済みMusic API（canonical統合E2E未受入）。`audio-studio`の任意音源解析とYuE2は別companionで、解析profileはYuE2生成readyを意味しない |

Musicの永続データはMusicが所有し、Workspaceのportable Git snapshotへ音源・DB・secretを入れません。生成・区間ゲイン編集の限定CPU試験と製品全体の受入は分けます。契約と検証範囲は[Music登録記録](music-integration.md)からowner正本を参照します。

## Movie

| Repository | Product role | Distribution | Runtime relationship |
| --- | --- | --- | --- |
| [RenCrow_Movie](https://github.com/Nyukimin/RenCrow_Movie/blob/92d3d0fbd51005d81538a71d0c19def48430fe5c/README.md) | 映像制作asset、render、timingのowner | optional Go binary `rencrow-movie`、development; optional external Node/Remotion renderer | COREがActor authorizationとTask identityを持ち、Movieが素材・render・timingを扱う。rendererは明示設定時だけ利用。CORE canonical integrationとproduction deploymentは未受入 |

## Ownership rule

各 repository は自分の source、詳細仕様、build、test、CI、tag、Release を
所有します。EcoSystem はそれらを複製せず、repository と immutable version を
参照します。

## RenCrow_Bench evaluation boundary

`bench`は任意の評価用componentとして、独立repositoryの実在commitへ固定します。
課題、採点基準、実行条件、結果の保管方針は
[Bench README](https://github.com/Nyukimin/RenCrow_Bench/blob/main/README.md)を正本とします。
EcoSystemへモデル出力・測定データ・採点実装を複製しません。
採点妥当性には[未修正事項](https://github.com/Nyukimin/RenCrow_Bench/blob/main/docs/role-grader-defects.md)があり、
ベンチの合格やcatalogへの登録だけで本番の役割配置・統合互換性を保証しません。
coverage policyのBench要件は、source／artifactの識別、測定のreceipt／trace、
隔離、終了・資源管理、成果物の公開を対象とし、充足済みという宣言ではありません。

## Persistent data ownership and Agent boundary

EcoSystemが記録するDB情報はsemantic ownershipと統合境界だけです。schema、raw path、SQL、
内部store、payload仕様は各owner moduleの正本を参照し、ここへ複製しません。永続データを
Agent能力として提供するownerは、purpose／role／authenticated scope／相関IDを含むbounded
read projectionとnamed route／Tool、およびvalidated write command／workflowを自分のservice
境界で提供します。利用側はraw path、SQL、DB driver、別moduleの内部DBを直接扱いません。

| Owner | Persistent domain at ecosystem level | Agent-facing boundary |
| --- | --- | --- |
| `RenCrow_CORE` | CORE catalogへ20 storeを投影する。ただし各storeのsemantic／physical ownerはCORE正本catalogが定義する | CORE semantic catalogからowner-scoped read projection／named routeとvalidated write workflowを提供 |
| `RenCrow_TRADE` | CORE catalog上の一つの`investment` storeを、`source`、`learning`、`market`、`replay`、`portfolio`、`ledger`の六つのlogical domainとして所有 | `CORE -> RenCrow_TRADE private API gateway`。COREから物理DBを直読・直書きしない |
| `RenCrow_GAMES` | world、session、Replay、Observer export | CORE Agentのlaunch／decision／result contract。PORTAL／CMDはDBへ直結しない |
| `RenCrow_StoryPlayer` | StoryProject／NarrativeGraph、原稿と配役、検証済みPresentation Package、制作・正史採用記録、PlaybackSession | 将来のStoryPlayer owner境界。WORLDの確定事実は版付き参照、COREのActor／Memoryはowner API経由。現行の公開APIとruntimeは未実装 |
| `RenCrow_Image` | 保持対象の生成画像とmanifest | Image owner serviceのbounded API。ForgeNeo／ComfyUI等へCOREが直結しない |
| `RenCrow_ASSISTANT` | Routine、PUSH、delivery状態。現在はlocal-first Delivery記録と手動通知CLIまで | ASSISTANT service/API境界。ASSISTANT／Device clientはCORE Public APIを使い、DBへ直結せず、Agent／MemoryはCOREへ委譲 |
| `RenCrow_Tools` | 未import artifact、staging、再取得可能cache | helper／provider境界のみ。semantic Memory、catalog、control planeを所有しない |
| `RenCrow_Workspace` | machine-readable portable policy／設定projection | snapshotのみ。live DB、認証権限、runtime capabilityの正本ではない |
| `RenCrow_PORTAL` / `RenCrow_CMD` | なし | CORE Public API client。COREまたは他moduleのDBへ直接アクセスしない |
| `RenCrow_LLM` / `RenCrow_STT` / `RenCrow_TTS` / `RenCrow_Vision` | 共通product DBなし | Gateway／service contractでownerへ成果物を返し、他moduleのDBを直読しない |

`restricted`やcatalog登録は利用可能性の宣言ではありません。実装済みと記載するには、ownerが
認証済みscopeを検証し、read projectionとwrite workflowをfail-closedで提供し、Agent actorによる
production-shaped E2Eの証拠を互換性記録へ残す必要があります。

TRADEの六つのdomainに対するCORE Agent operationは次の名前を固定します。

| domain | recall | write |
| --- | --- | --- |
| `source` | `source_record` | `collect_source` |
| `learning` | `learning_candidate` | `import_learning_candidate` |
| `market` | `market_snapshot` | `import_market_snapshot` |
| `replay` | `replay_decision` | `record_replay_decision` |
| `portfolio` | `portfolio_snapshot` | `ensure_portfolio_initialized` |
| `ledger` | `ledger_outcome_report` | `record_shadow_observation` |

`portfolio_snapshot`は`query=current`、`ensure_portfolio_initialized`はempty object、
`record_shadow_observation`は`study_id`と`decision_id`を使います。COREがAgent scope、policy、route projectionを
所有し、TRADEがprivate owner APIとdataを所有する境界は、[RenCrow_CORE/docs/README.md](../RenCrow_CORE/docs/README.md)を正本とします。

## RenCrow_LLM runtime boundary

`RenCrow_LLM`のprimary artifactはRenCrow LLM Gatewayとしてcontrol hostへ置く
Go binary `rencrow-llm`です。compute hostへ置く`rencrow-llm-node`はRenCrow LLM Runtimeの
現行binaryであり、同じmoduleの追加artifactとして別repositoryにしません。
Backendは独立moduleではなく、Runtime配下でModel、重み、KV、計算資源を使用します。
詳細配置は[Binary placement](binary-placement.md)を参照してください。

AgentからExecution Roleへの割当はCOREが所有します。推論経路は
`CORE -> RenCrow LLM Gateway -> RenCrow LLM Runtime -> Backend -> Model`であり、
GatewayがRoleからRuntime、RuntimeがBackend／Modelへのmappingを所有します。
Execution RoleはCOREとRenCrow_LLM間の論理契約であり、物理Model名ではありません。

`RenCrow_GPT120B`、`RenCrow_Qwen36_35B_A3B_M5Mac`、`RenCrow_Gemma4_26B_A4B_M5Mac`、
`RenCrow_Mellum21_12B`、`RenCrow_Qwen35_9B`、`RenCrow_K2_Horizon_7B`、
`RenCrow_Granite42_8B`、`RenCrow_Qwen38_Strata`、`RenCrow_KATCoder25_35B_A3B`、
`RenCrow_Qwen35_35B_A3B`は、独立Git管理されるhost固有のLLM external runtime
profileです。いずれも`ecosystem.yaml`の`runtime_profiles`で
ownerを`llm`として宣言しますが、独立module、Agent、routing ownerにはしません。

2026-10-25時点のmacOSメイン環境では、Gemma4はGemma 4 26B-A4B IT uncensored heretic、
QwenはQwen3.6 35B-A3B uncensored hereticを基準とします。両方ともllama.cppのQ4_K_M版で、
各Backendの`/health`はHTTP 200でした。既存の`gemma4`／`qwen36-27b`登録を使い、
Qwenのprofile IDは互換性のため維持します。repository名は現行モデルとM5Macに合わせ、
`RenCrow_Gemma4_26B_A4B_M5Mac`／`RenCrow_Qwen36_35B_A3B_M5Mac`へ変更しました。
モデル・projector・起動設定の正本は
[Gemma4のmacOS profile](../RenCrow_Gemma4_26B_A4B_M5Mac/config/llama.macos.env)と
[Qwenのprofile](../RenCrow_Qwen36_35B_A3B_M5Mac/config/qwen36.env)です。
Gemma4のWindows profileは別構成として維持します。この登録とBackend health確認は、
COREからの統合E2Eや再起動後の稼働保証を意味しません。

RX 6800 host 206の4 profileは各repositoryの`config/profile.conf`が設定正本です。
2026-10-25にprofile repositoryごとのrevisionをpinし、Runtime設定を分割後の構成へ更新しました。
Aka/Mellum、Ao/Qwen、Kin/K2のmodel-named unitはenabled/activeです。Gin/Granite42はVulkan4未接続のため
disabled/inactiveで、readiness対象外かつlifecycle未設定です。Gateway／Runtime readinessはHTTP 200、
3 model routeと`coder1`〜`coder3`のsmokeはHTTP 200でした。Ginのrouteは503、start actionは409です。
この証拠はCORE Actor E2Eやhost reboot後の維持を示しません。状態と受入境界は
[RX6800 host 206 deployment record](../RenCrow_LLM/docs/rx6800-206-deployment.md)を参照してください。

## RenCrow_STT / RenCrow_TTS runtime boundary

`RenCrow_STT`のprimary artifactは`rencrow-stt`、`RenCrow_TTS`は`rencrow-tts`です。
認識／合成engine、Model、重み、decoder／codec、音声資産、GPU／CPUはそれぞれの
external compute targetへ付随し、Go binaryへ同梱しません。
COREはRenCrow_STT／RenCrow_TTS Gatewayだけを参照し、Gatewayが各targetへ接続します。

`RenCrow_Whisper`（whisper.cppによる音声認識target、ownerは`stt`）と
`RenCrow_Irodori_TTS`（Irodori-TTSによる音声合成target、ownerは`tts`）は、
独立Git管理されるhost固有のengine profileです。LLMのprofileと同じく
`ecosystem.yaml`の`runtime_profiles`で宣言し、`runtime.companions`の
external compute targetに対応しますが、独立module、Agent、routing ownerにはしません。
公開contract、認証、正規routeはownerのGatewayが所有し、COREはengineへ直接接続しません。

## CORE, PORTAL, CMD and ASSISTANT

`RenCrow_CORE`がserver behavior、状態、`/viewer/*` API、Debug Viewerの正本です。
`RenCrow_PORTAL`は外部利用者向けの`Chat`／`IdleChat`／`Games`を所有し、debug/admin APIを中継しません。
`IdleChat`は読み取り専用、`Chat`と`Games`は各modeの明示allowlist内だけ操作可能です。
COREとの接続、active-control、TTS／STT、公開境界は
[PORTAL–CORE contract](portal-core-contract.md)を参照してください。
`RenCrow_CMD`は`rencrowctl`としてCORE Public APIだけを利用し、COREとPORTALの
process entrypointを提供します。PORTALとCMDはruntime状態を別実装として所有しません。

PORTALはWeb renderer、CMDはterminal clientとして、COREのChat／IdleChat／Games／event等の
共通意味論を利用します。ASSISTANTはproactive triggerとDevice deliveryを加える
plannedのstateful application serviceです。詳細は
[Interaction surfaces](interaction-surfaces.md)を参照してください。

Tool／Skill／MCPの追加反映では、COREがsource検証、policy、Runtime Capability
Snapshot、durable receipt、再起動後検証を所有します。CMDは採用済みの
`rencrowctl capability apply|status`から認証済みCORE Public APIを呼ぶfacadeだけを
所有します。Toolsは再利用可能なexecutable helper、Workspaceはportable sourceを
所有しますが、どちらもCapability control plane、Snapshot、receipt、CORE再起動を
所有しません。詳細はCORE正本の[Capability revisionとapply／restart境界](https://github.com/Nyukimin/RenCrow_CORE/blob/main/docs/04_%E3%82%A2%E3%83%BC%E3%82%AD%E3%83%86%E3%82%AF%E3%83%81%E3%83%A3%E6%A6%82%E8%A6%81.md#capability-revision%E3%81%A8applyrestart%E5%A2%83%E7%95%8C)と
[Capability Applyとstatus](https://github.com/Nyukimin/RenCrow_CORE/blob/main/docs/06_Public_API%E4%BB%95%E6%A7%98.md#capability-apply%E3%81%A8status)を参照します。
CLI、API、receipt store、supervisorは現時点で採用済み・未実装です。

CORE Workerの`image.ocr`は、workspace内にあるraster画像だけを処理するopt-inのローカルOCRです。
Shiroの`subagent.enabled: true`と、既存PolicyRunnerによる`image.ocr`のscope許可が必要です。
global `security.enabled`の変更は不要です。helperは標準の`RENCROW_TOOLS_ROOT`から解決し、
COREが使うPythonは`RENCROW_NDLOCR_PYTHON`で専用virtualenvの絶対pathを明示します。
利用者がopt-inした場合だけNDLOCR-Lite 2.0.0をそのvirtualenvへ導入し、同じ環境の公式CLIで
モデルcacheを事前取得します。CORE起動前にhelperの`--probe-offline`でcacheを検証します。
OCRとreadiness probeは常にofflineで、モデルcache未準備はreadiness失敗となり、実行中にdownloadしません。
このEcoSystem版はhelperを含むTools source revisionとmanaged file hashを固定し、helperを配布対象にします。
hostで使うには上記の専用環境、model cache、ShiroのPolicyRunner設定が必要です。このmanifest登録は
hostへの配置やlive activationを意味しません。[NDLOCR-Lite helper README](https://github.com/Nyukimin/RenCrow_Tools/blob/0ff93c4c39f17642827b058e2ed0bb41a89b0e7f/tools/document/ndlocr_lite/README.md)、
[NDLOCR-Lite 2.0.0 CLI](https://github.com/ndl-lab/ndlocr-lite/tree/2.0.0#コマンドラインからの利用)。

DBをAgent能力として扱うときは、COREがsemantic DB capability catalog、用途別の
`movie_catalog.lookup`／`glossary.lookup`、Debug ViewerのDB Catalogを所有します。
評価済み人物の関連作品もCOREが`person_related_catalog.lookup | collect`、TTL receipt、
`hobby_graph`、Mio自動収集、Viewer projectionまでを所有します。RenCrow_Toolsの人物関連providerは
契約不要の公開sourceを固定・bounded artifactへ変換するoptional providerであり、DB query、catalog、
assessment、control planeを所有しません。
人物関連revisionは、COREがsummary job／translation／identity mappingを、Toolsが固定IDの外部adapterを
所有する境界で実装完了です。受賞はWikidata CC0 statement、小説は利用申請不要なNDL全国書誌に
限定します。Knowledge Memoryの日本語索引、scope、migration、semantic ToolはCOREだけが所有します。
COREのUbuntu／Windows SelfTest／macOS CIとToolsのUbuntu／Windows SelfTest CIは対応commitで成功済みです。
LINE private ingressは署名webhook境界E2Eを完了し、production実LINE eventは利用者が明示的にスキップしたため未実行であり、完了条件とclosure evidenceから除外されています。
実装状態とgate証拠はCORE正本の
[08 実装状況・ロードマップ](https://github.com/Nyukimin/RenCrow_CORE/blob/main/docs/08_%E5%AE%9F%E8%A3%85%E7%8A%B6%E6%B3%81%E3%83%BB%E3%83%AD%E3%83%BC%E3%83%89%E3%83%9E%E3%83%83%E3%83%97.md)
に従います。
RenCrow_ToolsのMovie Catalog gatewayはoptionalな外部crawl artifact providerであり、
DB query、catalog、control planeの所有者ではありません。詳細契約はCORE正本の
[DB semantic capability境界](https://github.com/Nyukimin/RenCrow_CORE/blob/main/docs/04_%E3%82%A2%E3%83%BC%E3%82%AD%E3%83%86%E3%82%AF%E3%83%81%E3%83%A3%E6%A6%82%E8%A6%81.md#agent-runtime-capability-catalog)
に従います。

## ASSISTANT, CORE, PORTAL and devices

`RenCrow_ASSISTANT`は生活Routine、personal／family scope、proactive delivery、
acknowledgementを所有するplannedのGo serviceです。Agent人格、Agent Memory、
Knowledge、複雑なTaskはCOREへ委譲します。Deviceはcapabilityを申告してPUSHを受ける
薄いclientです。横断境界は
[ASSISTANT boundary](assistant-boundary.md)を参照してください。

## Vision and image boundaries

画像・動画認識は`CORE -> RenCrow_Vision -> Wild backend -> RenCrow_Vision -> CORE`、
画像生成は`CORE -> RenCrow_Image -> ForgeNeo / Z-Image`を正規経路とします。
COREはraw mediaをWild／RenCrow_LLMへ直接送りません。ForgeNeo、ComfyUI、
Z-Image等のbackend endpoint、Model、workflow、生成parameterもCOREへ複製しません。

Vision／Imageの標準artifactは実装済みのGo Gatewayです。Python実装はdevelopment、
contract比較、移行用として残しますが、標準installerの必須runtimeにはしません。
Wild、ForgeNeo、ComfyUI、Z-Image、Model、weights、GPU runtimeはexternal computeとして
Go binaryへ同梱しません。詳細な統合状態は[Go distribution](go-distribution.md)を参照してください。

## CORE and GAMES boundary

ゲーム開始は`CORE Agent -> POST /viewer/games/launch -> GAMES Observer`です。
起動後はCORE上の対象Agentが各turnの行動を決定し、GAMESのdeterministic executorが
検証して実行し、resultとObserverFrameをCOREへ返します。COREは
`/viewer/games/observer`でGAMES Observerをユーザーへproxyし、resultを候補記憶へ
記録します。

CORE／LLMはworld stateを直接変更せず、GAMESは本番LLM provider、Persona、
Recall、confirmed memory、起動意思を所有しません。

## RenCrow_Switch_Core development boundary

`switch_core`は独立Git repositoryとしてsource pinを管理する開発用componentです。
製品runtimeの必須依存ではなく、`--include switch_core`で取得対象に含めます。
Forkの[改変ルール](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/main/FORK_RULES.md)、
[build・Codex-switch接続](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/main/FORK_BUILD.md)、
[Compaction仕様](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/main/COMPACTION_SPEC.md)、
[独立CLI](https://github.com/Nyukimin/RenCrow_Switch_Core/blob/main/COMPACTION_CLI.md)を正本として参照します。
EcoSystemはForkのsourceや実装規定を複製しません。

登録はsourceの取得・再現と監査対象の宣言であり、公開binary release、配備済みbinaryとの一致、
通常Compactionへの適用、三OSや統合互換性の受入を意味しません。
## Irodori日次発音チェックの配置

EcoSystemの `ecosystem.yaml` にある `runtime_profiles.irodori.pronunciation_check_host` を
`"205"` または `"207"` に設定する。数字ではなく文字列。未指定／`null` では既存のCORE設定を保持する。

- `"205"`: CORE（207）から `http://192.168.1.205:7892` の発音チェックToolへ。
- `"207"`: COREと同居する `http://127.0.0.1:7892` の発音チェックToolへ。

```console
python scripts/validate_ecosystem.py ecosystem.yaml
python scripts/render_irodori_pronunciation_config.py ecosystem.yaml --core-host 207 --source <protected-input-core.json> --output <protected-new-core-candidate.json>
```

現行CORE設定と同じJSON形式（拡張子が `.yaml` でも内容がJSONなら可）を入力する。
保護されたディレクトリで候補を生成し、認証情報を含み得るため共有・コミットしない。
候補の `tts.pronunciation_check.tool_base_url` 一箇所のみを変更し、他の設定は保持する。
通常の読み上げ先（7870）、発音チェックの有効・無効、実行時刻、GPU条件、Shiro/Workerを変更しない。
候補の生成だけでは本番は変わらない。適用前に当該ホストの専用Toolの待受と正規CORE設定を確認し、
既存の構成適用手順で受け入れる。無断で自動探索やフォールバックはしない。

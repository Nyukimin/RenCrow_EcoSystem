# Runtime layers

EcoSystem manifestは、module repositoryとversionだけでなく、利用者へ配布するprimary runtimeと、利用環境側で別途用意するcompanion runtimeを区別します。

## Contract

```text
module release
  `- runtime.primary
       implementation: Goなど
       artifact: 配布artifact名
       status: planned / development / available

user environment
  `- runtime.companions[]
       external compute、system serviceなど
```

- `primary`はEcoSystem releaseが取得・checksum検証する配布単位です。
- `companions`はprimaryと連携しますが、別process、別runtime、別計算資源として扱います。
- `external-compute`はmodule releaseへbundleしません。
- companionを独立したRenCrow moduleとして登録するかは、独立repository、release、公開contractを持つ場合だけ別途判断します。
- module内部の配置、API、Config詳細は各module repositoryを正本とします。

EcoSystemはPORT実値の二重正本を作りません。配布対象のlistenerは所有moduleのConfigが
`task_id`と予約PORTを定義し、installer／supervisorは前の同一Taskを停止して解放確認後に
同じPORTで置換します。別PORTを自動割当せず、別Task／所有不明listenerは競合とします。
正本は
[RenCrow_COREの「予約PORTと同一Taskの置換起動契約」](https://github.com/Nyukimin/RenCrow_CORE/blob/main/docs/04_アーキテクチャ概要.md#予約portと同一taskの置換起動契約)
です。

独立Git repositoryを持つhost固有profileは、componentへ昇格させず
`runtime_profiles`へ登録します。各profileは`owner_component`を必須とし、owner moduleの
公開contract、正規route、health、認証、response normalizationを迂回できません。

## RenCrow_LLM

```text
primary
  rencrow-llm             RenCrow LLM Gateway / control host
       |
       `-> rencrow-llm-node  RenCrow LLM Runtime / compute host
             |-> local Backend -> Model + weights + KV + compute
             `-> provider / Agent Runtime Backend -> Model
```

BackendとModelはRenCrow LLM Runtimeに付随し、EcoSystemの独立componentにはしません。
`rencrow-llm-node`もRenCrow_LLMとBackend契約、status schema、release cadenceを共有するため、
別moduleにしません。EcoSystemはGateway／Runtimeの同一module version、認証、
status schema、Backend contract、実生成を組み合わせて互換性を記録します。

現行の`RenCrow_GPT120B`、`RenCrow_Qwen36_35B_A3B_M5Mac`、`RenCrow_Gemma4_26B_A4B_M5Mac`、
`RenCrow_Mellum21_12B`、`RenCrow_Qwen35_9B`、`RenCrow_K2_Horizon_7B`、
`RenCrow_Granite42_8B`、`RenCrow_Qwen38_Strata` repositoryは、独立Git管理される
LLM external runtime profileです。host固有の起動、health、benchmark、Model取得を
所有できますが、COREから直接呼ばず、RenCrow_LLM Runtime配下のBackendとしてだけ使います。

2026-11-04、host 205のRTX 5060 Ti BackendをStrataからBasaltへ切り替えました。
当時の正式経路は`CORE -> Gateway (207) -> Runtime (205) -> Basalt -> Model`で、既存model routeは維持しました。
Basaltのadapter・運用profile・起動手順はRenCrow_LLMが所有し、独立repositoryや追加companionは作りませんでした。
認証済CORE request、Tool streaming、managed restart、既存boot sequencerの再開を確認しました。
当時は5060 Ti単体で稼働し、4060 Tiは未使用でした。Strataとupdaterは無効化し、復旧資産を保持しました。
host reboot後の維持は未確認です。稼働binaryはmodified sourceからのbuildであり、catalogのsource pinと
clean-build一致を主張しません。artifact digest、設定、受入証拠は
[LLM ownerのBasalt導入記録](https://github.com/Nyukimin/RenCrow_LLM/blob/main/docs/basalt-205-deployment.md)を正本とします。

2027-01-01の205採用構成は、Qwen3.8-Flash-Next-Uncensored IQ4_XS のStrata A1 parallel-2 profileです。
正式経路は`CORE -> Gateway (207) -> Runtime (205) -> Strata -> Model`、既存のShiro／Switch
route・認証・役割を維持します。起動と復帰は205の既存boot管理が担当し、旧profileは並行稼働させず
明示的な切戻し用に保持します。詳細な配備・試験証拠はLLM ownerとexternal profile ownerの記録を参照してください。

RX 6800 host 206の4 profileは、それぞれのrepositoryと`config/profile.conf`が所有します。
Nodeの`node_id` `rx6800-coder-trio`は既存のopaqueなホストidentityで、repository名やprofile数を
表しません。2026-10-25のRuntime更新後、Mellum、Qwen、K2のmodel-named unitはenabled/activeです。
GraniteはVulkan4未接続のためdisabled/inactive、readiness対象外でlifecycleもありません。
Gateway／Runtime readinessと3 model route、`coder1`〜`coder3`のsmokeは成功しましたが、CORE Actor E2Eと
host reboot後の維持は未確認です。詳細なrevision、receipt、失敗境界は
[RX6800 host 206 deployment record](../RenCrow_LLM/docs/rx6800-206-deployment.md)を参照してください。

## RenCrow_STT

```text
primary
  rencrow-stt             Go binary
       |
       v
companion: stt-target     bundled=false / required=true
  transcription engine + Model + weights + decoder + compute

```

Go Gatewayは公開HTTP `POST /v1/audio/transcriptions`、音声入力validation、
target adapter、文字起こし結果とerrorの正規化を所有します。Viewer向けWebSocket
`/stt`はCOREが所有し、受け取った音声chunkをGatewayのHTTP公開APIへ中継します。
Model load、decode、warmup、GPU最適化はSTT targetの責務です。COREは
RenCrow_STT Gatewayの公開HTTP APIだけを使用し、物理targetへ直接接続しません。
現行の`RenCrow_Whisper`（whisper.cppとWhisper large-v3-turbo）はこのtargetに該当し、
`runtime_profiles`のowner `stt`として登録します。
STT Gatewayの配置先はCOREホストのuser systemd、またはmacOS音声hostのsystem LaunchDaemonです。
後者ではCOREホストの転送unitが同じloopback portを提供し、manifestの
`deployment.user_systemd`の`remote_gateway`契約が、転送unitのactiveとURLのreadyを検査します。
macOS音声host側のLaunchDaemonはdeployment契約とdrift検査の対象外で、扱いは
[Binary redeployment](binary-redeployment.md)の`remote_gateway`と既知の限界に従います。

## RenCrow_TTS

```text
primary
  rencrow-tts             Go binary
       |
       v
companion: tts-target     bundled=false / required=true
  synthesis engine + Model + weights + voice assets + codec + compute

```

Go Gatewayは文章整形、character／style／voice routing、target adapter、WAV中継を
所有します。reference音声、seed、engine parameter、Model load、合成演算はTTS target
の責務です。現行の`RenCrow_Irodori_TTS`はこのtargetに該当し、
`runtime_profiles`のowner `tts`として登録します。
TTS Gatewayの配置先もSTTと同じく、COREホストのuser systemd、またはmacOS音声hostのsystem
LaunchDaemonです。後者ではCOREホストの転送unitが同じloopback portを提供し、
`remote_gateway`契約で検査します（[Binary redeployment](binary-redeployment.md)）。

## RenCrow_Vision

```text
primary
  rencrow-vision          Go binary
       |
       v
companion: vision-backend bundled=false / required=true
  Wild backend + Model + weights + GPU + optional FFmpeg/FFprobe
```

`RenCrow_Vision`はCOREとWild backendの間の必須認識interfaceです。media検証、
動画frame sampling、Wild request、結果正規化を所有します。COREはVisionのbase URLだけを
持ち、Wild endpoint、Model、media変換parameterを持ちません。標準primaryはGo binaryで、
Python serviceはdevelopment／移行用です。

## RenCrow_Image

```text
primary
  rencrow-image           Go binary
       |
       v
companion: image-backend  bundled=false / required=true
  ForgeNeo / ComfyUI / Z-Image + Model + weights + GPU + output storage
```

`RenCrow_Image`はCOREとForgeNeo／Z-Image等のbackendの間の必須画像生成interfaceです。
公開HTTP contract、backend profile、Model／workflow／生成parameterの所有境界を持ちます。
標準primaryはGo binaryで、Python Gatewayはdevelopment／移行用です。

## 3 OSの受入条件

`ecosystem.yaml`の`runtime_policy`はCORE正本のGo／3 OS／health／CUDA用WSL境界を宣言し、
`scripts/validate_ecosystem.py`がschema v4の現行componentと併せて検査します。
binary／extensionはGo primaryを宣言します。Ubuntu、Windows、macOSのbuildと公開contractを
別々に検証し、WSL内の成功をWindows nativeの合格に数えません。
詳細と今回の採用判断は[再実装追跡表](stash-reimplementation.md)を参照します。
runtime policyの適合だけでdeployment policy検査や実稼働E2Eを代用しません。

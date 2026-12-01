# Binary redeployment

## 目的

`ecosystem.yaml`のpinと、hostで実際に動いているbinaryの一致を検証し、ズレたbinaryを
pinへ戻す。[Binary placement](binary-placement.md)が「どのhostへ何を置くか」を定めるのに対し、
この文書は「置かれた物が正しいrevisionか」を定める。

## 背景

manifestの検証は`scripts/validate_ecosystem.py`が担うが、これはmanifestとsource treeの
一致しか見ない。**manifestと配置済みbinaryの一致は、どのcheckも見ていなかった。**

この穴は実害を出した。RenCrow_TTSは2026-08-08の`5754145`で読み辞書の承認契約を
`approved`から`active`へ変更し、`configs/pronunciations.json`も同時に書き換えた。しかし
配置済みbinaryは2026-08-03の`ff3e0e7`のままだった。旧binaryは`active`を知らず、
辞書loaderの`DisallowUnknownFields()`が起動ごとにconfigを拒否し、
`rencrow-tts.service`は13日間で225,468回再起動した。

source側は正しく、CIも通っていた。欠けていたのはdeployだけであり、
それを検出する手段が無かった。

## 責務境界

この仕組みはoperatorが明示的に起動する検証・再配置toolであり、常時processを監視して
自動修復するcontrol planeではない。[Binary placement](binary-placement.md)の
「EcoSystemはruntime control planeにならない」という境界を保つため、次を守る。

- timerやdaemonから自動実行しない。実行はoperatorのcommand invocationに限る。
- 既定動作は報告のみとし、host状態の変更は`--apply`の明示を必要とする。
- 任意のunit名やcommandを受け取らない。対象はmanifestのcomponentへ解決できたunitに限る。
- 所有不明のlistenerやprocessを停止しない。

CORE自身のcapability適用に伴う置換は、binary-placementの
「Capability Apply supervisor（採用済み・未実装）」が所有する別契約である。
そちらはCORE配布物内のsupervisor workerが固定Task`rencrow-core`だけを置換し、
apply APIのreceipt確定を前提とする。この文書のtoolはoperator起点でmodule横断の
pin整合を扱うものであり、supervisor workerを代替しない。

## 導出契約

対応表を人手で維持しない。次の3段で全て導出する。

| 段 | 入力 | 得るもの |
| --- | --- | --- |
| 1 | systemd unitの`ExecStart` | 実際に動いているbinaryのpath |
| 2 | binary内のGo build stamp | main package、module、`vcs.revision`、`vcs.modified` |
| 3 | moduleとcomponentの`repository`の前方一致 | manifest component、すなわちpin |

段2はGoがbuild時に自動で埋め込むため、moduleへの改修を必要としない。

段3はmoduleがrepository直下に無い場合がある（RenCrow_TTSはmoduleが`gateway/`配下）ため
前方一致とし、nested moduleが親repositoryへ誤解決しないよう最長一致を採る。

一つのrepositoryが独立配備される複数Go moduleを持つ場合は、
`components.<id>.deployment.go_binaries`で`module`、`main_package`、`version`と、
catalog管理する配置先がある場合は`installed_path`を宣言する。componentの`version`はrepository source pin、各binaryの`version`は
そのbinaryをbuildしたsource revision pinであり、未宣言binaryだけがcomponent source pinを継承する。
adopted artifactのSHA-256は[Go build identity](build-identity.md)が別に記録します。
これにより検証toolだけの変更で無関係なprovider binaryを再build・再起動しない。
serviceを持たないowner verifierも同じ宣言からinventoryと標準再配置の対象にする。

`installed_path`はcatalogが管理する配置先があるbinaryにだけ記録します。省略されたbinaryは
runtime／build identity登録に使えますが、installed-file inventoryやこの文書の`--apply`再配置対象には
しません。稼働中のserviceから配置先を推測して補いません。既存の`installed_path`を持つ宣言の
inventoryと再配置契約は維持します。

同一binaryを複数unitが共有する場合（`rencrow-trade`は`rencrow-trade.service`と
`rencrow-trade-learning.service`が共有）、それらを1件へ束ねる。

## 判定

| status | 条件 | 意味 |
| --- | --- | --- |
| `MATCH` | `vcs.revision` == pin かつ `vcs.modified` == false | 検証済み一致 |
| `MISMATCH` | `vcs.revision` != pin | pinとのズレ。何commit前かを併記する |
| `DIRTY` | revisionはpinと同一だが`vcs.modified` == true | SHAは合うが未コミット差分入りでbuildされており、SHAで内容を保証できない |
| `UNSTAMPED` | `vcs.revision`が無い | driftを測定できない |
| `UNMAPPED` | Go binaryでない、またはmanifestに対応componentが無い | 対象外 |

`DIRTY`と`UNSTAMPED`は「壊れている」ではなく「**SHAでは検証できない**」を表す。
検証可能性と正しさを同じ状態へ丸めない。

## 再ビルド契約

再配置は必ずpinのlocal cloneからbuildする。稼働中の作業treeからbuildしない。

```
git clone --local --no-checkout <module> <tmp>/src
git -C <tmp>/src checkout --detach <pin>
go build -o <staged> <target>
```

linked worktree（`git worktree add`）を使ってはならない。**worktreeは`.git`がfileになり、
Goはそれを見るとVCS情報を黙って落とす。** `-buildvcs=true`を明示してもerrorにならず、
stampの無いbinaryが出来上がる。それを配置するとdriftを解消したかどうかを永久に
検証できなくなる。local cloneは実体のある`.git` directoryを持つためstampが機能し、
同時にcheckoutがcleanであることも保証される。

buildしたbinaryは、**hostへ触れる前に**検証する。

- `vcs.revision`がpinと一致すること
- `vcs.modified`がfalseであること

満たさない場合はhost状態を一切変更せず中止する。driftを解消しない再buildの配置は、
何もしないより悪い。

## 配置と再起動契約

検証を通過した後、次の順で行う。

1. 旧binaryを`~/.rencrow/backups/<name>.replaced-<sha>`へ退避する。
2. 入れ替え前に各unitの`ActiveState`を記録する。`oneshot`が`active`または`activating`なら、
   build・backup・stop・copyを行わず`deferred` receiptを残して終了する。
3. 全unitを停止し、binaryを差し替える。
4. **入れ替え前にactiveだったunitだけ**を起動する。
5. manifestのreadiness契約を満たすまで確認する。
6. 異常なら旧binaryへ戻し、再度起動して復帰を確認する。

### 停止中unitを起動しない

binaryを共有するunitには、timerを持たない`Type=oneshot`が混ざる。
`rencrow-trade-learning.service`はoffline学習ジョブ、`rencrow-resilience.service`は
reconcileであり、再配置の巻き添えで起動すると誰も依頼していない処理が走る。
停止していたunitは停止したまま据え置く。

稼働中oneshotも配置都合で中断しない。完了後の新しいoperator requestで再配置する。
`deferred`は配備成功ではなく、対象revisionのdriftを残した非完了状態として扱う。

### manifest-owned readiness

`Type=simple`はprocessをforkした時点で起動成功を返す。configを拒否して即座に終了する
binaryも「起動した」ように見える。**TTSが13日間「配置済み」であり続けたのはこの性質による。**

各 production unit の契約は`ecosystem.yaml`の
`components.<id>.deployment.user_systemd`が正本である。契約の`unit`は実際の
systemd unitと完全一致し、同じunitを複数componentで宣言できない。

- `kind: http_json`は`url`へGETを行い、契約の`timeout_seconds`（1--600秒）内に
  HTTP 2xx、JSON、指定されたdotted `expect.path`とscalar `expect.equals`の一致を要求する。
- `kind: oneshot`は`ActiveState=inactive`かつ`SubState=dead`、`Result=success`、
  `ExecMainStatus=0`を要求する。timeoutはcheckerの固定上限600秒である。
- どちらもsystemdの`failed`または`auto-restart`を即時失敗とする。process生存だけでは成功にしない。
- 稼働中unitの契約がmanifestに無い場合は、build、backup、stop、copyを行わずfail closedする。

### リモートgateway（`remote_gateway`）

gatewayを別hostで動かし、このhostはそのloopback portを転送unit（例: `ssh -L`）で提供する
構成は、`http_json`契約に任意キー`remote_gateway`を付けて宣言する。現在の宣言はSTT窓口とTTS窓口。

```json
{
  "unit": "<転送unit>.service",
  "kind": "http_json",
  "url": "http://127.0.0.1:<port>/health/ready",
  "timeout_seconds": 180,
  "expect": {"path": "ready", "equals": true},
  "remote_gateway": {"replaces": "<退役したlocal gateway unit>.service"}
}
```

- 契約の`unit`は転送unitであり、URLはCOREが実際に使うloopback URLのままとする。検査は通常の
  `http_json`と同じで、転送unitがactiveであること、かつURLが契約の条件を満たす（転送先の
  gatewayがreadyである）ことの両方を要求する。
- 転送unitはGo binaryではないため、build stampではなくmanifestでcomponentへ結び付く。`UNMAPPED`の行
  （`artifact_kind: remote_gateway`）として列挙され、drift通知と`--apply`の再配置の対象にならない。
  `remote_gateway`を持たない契約のunitは従来どおり、Go binaryを持つunitだけがcomponentへ結び付く。
- `replaces`のunitは退役したlocal gatewayで、検査から外れる。`collect()`がそのunitの行を
  作らないため、停止中でも必須にならず、残置されたbinaryはどのpinとも比較されない（artifact pinが
  無くてもsource pinへのfallbackで`MISMATCH`にならない）。そのbinaryを表す`go_binaries`の宣言は
  削除する。同じcomponentのowner verifierのようにこのhostで動き続けるbinaryと`files`は残す。
- 退役したunitが稼働中（`active`／`activating`／`reloading`）なら`--check-readiness`はNGにする。
  local gatewayがportを保持していると、転送が失敗していてもURLがreadyに見えるためである。
  状態を取得できない場合もNGとする。転送unit側にも、portを取得できなければ失敗する設定
  （`ssh`の`ExitOnForwardFailure=yes`）を推奨する。
- 退役したunitのunit fileとbinaryはロールバック用の残置物で、catalogは追跡しない。戻す場合は
  このmanifest変更をrevertし、転送unitを止めてから旧unitを起動し、`--apply --only <component>`で
  pinへ再配置して`--check-readiness`で確認する。残置binaryが古いrevisionのままである点に注意する。
- 宣言はvalidatorがfail closedにする。`remote_gateway`は`http_json`契約だけに付けられ、キーは
  `replaces`のみ、値は`rencrow*.service`形式で自unitと異なること、全componentで一意であること、
  どのcomponentの契約unitとも重複しないことを要求する（宣言順は問わない）。
- 転送unitがhostに存在しない場合は、他componentのunitと同様に検査対象外になる（未検査であり
  成功ではない）。このとき退役unitの稼働検査も行われない。何unit検査したかは最後の
  `readiness OK: N unit(s)`で分かる。

### native host adapter

同じ検出・backup・stop・atomic install・start・readiness・rollback・receipt契約を、
`--host-adapter auto`でOS native supervisorへ投影する。

| OS | adapter | service identity |
| --- | --- | --- |
| Linux | user systemd | `rencrow-image.service` |
| Windows | Windows Service | `rencrow-image`（`.service`を除いた同名） |
| macOS | user launchd | `com.rencrow.image`（COREは`com.rencrow.core`） |

Windows adapterは`Win32_Service`の`PathName`から配置binaryを読み、`Get-Service`、
`Stop-Service`、`Start-Service`だけを使う。launchd adapterは
`~/Library/LaunchAgents`のplistに宣言されたLabelとProgramArgumentsを読み、現在userの
`gui/<uid>` domainだけを`bootout`／`bootstrap`する。どちらもprefix外service、任意command、
未知plistを操作しない。service identityを上表からLinux logical unitへ正規化し、manifestの
同じHTTP JSON／oneshot readinessを再利用する。

### rollback

readiness確認に失敗した場合、退避したbinaryへ戻し、同じ稼働unitへ同じ契約を適用して
復帰を確認する。復帰しない場合は退避先のpathを明示して報告する。

### 配置receipt

dry-runを除く再配置試行は、既定で
`~/.rencrow/receipts/binary-redeployment.jsonl`へ1試行1行のUTF-8 JSONLを残す。
各recordはschema version、receipt ID、UTC開始・終了時刻、component、binary、配置前後の
revision、再起動対象unit、最終phase、成功／失敗、backup path、readiness失敗unit、
rollback結果を持つ。receipt logを事前に作成・fsyncできない場合は、build、backup、stop、
copyを始めずfail closedする。dry-runはreceiptを作らない。

## Guard

| 対象 | 既定 | 理由 |
| --- | --- | --- |
| `core` | `--only core`で明示した時だけ再配置する | 再起動でViewer、Agent、Chat、IdleChat、Memoryが同時に落ちる |
| `UNSTAMPED` | `--only <component>`で明示した時だけ再build対象にする | 検出された不一致ではなく、検証可能にするための判断 |

## 運用

```bash
# 報告のみ
python3 scripts/check_deployed_binaries.py ecosystem.yaml

# 実行計画の確認
python3 scripts/check_deployed_binaries.py ecosystem.yaml --apply --dry-run

# 再配置
python3 scripts/check_deployed_binaries.py ecosystem.yaml --apply --only vision,stt

# COREもmanifestのreadiness timeout（300秒）で確認する
python3 scripts/check_deployed_binaries.py ecosystem.yaml --apply --only core

# unitを変更せず現在のreadinessだけを確認する
python3 scripts/check_deployed_binaries.py ecosystem.yaml --check-readiness
```

| option | 既定 | 意味 |
| --- | --- | --- |
| `--json` | off | 機械可読出力 |
| `--apply` | off | 再build・再配置を実行する |
| `--check-readiness` | off | unitを変更せずmanifest readinessを確認する |
| `--dry-run` | off | `--apply`の計画だけを表示する |
| `--only` | 空 | 対象componentをカンマ区切りで限定する |
| `--receipt-log` | `~/.rencrow/receipts/binary-redeployment.jsonl` | 再配置receiptのJSONL path |
| `--prefix` | `rencrow` | 対象native service identityの接頭辞 |
| `--host-adapter` | `auto` | `systemd`／`windows`／`launchd`を明示、またはOSから自動判定 |
| `--workspace` | manifestのdirectory | catalog root |

| exit code | 意味 |
| --- | --- |
| 0 | `MATCH`／対象外の`UNMAPPED`のみ、または`--apply`が全件成功 |
| 1 | `MISMATCH`、`DIRTY`、`UNSTAMPED`を検出、または`--apply`に失敗があった |
| 2 | manifestが無い、対象unitが無い |

pinを更新したら配置も追随させる。pinだけを進めるとMATCHだったbinaryがMISMATCHへ変わる。

## read-only drift通知

`scripts/check_deployed_binaries_notify.py`はcheckerの`--json`だけを実行し、`--apply`を
呼ばない。`MISMATCH`、`DIRTY`、`UNSTAMPED`の集合が変化した時と、driftが解消した時だけ、
CORE正規経路の`rencrow channels send --message <text> --json`を1回実行する。
送信がexit 1でも、stdoutがCOREの厳密な通知先未登録receipt
(`ok=false`, `component=channels`, `status=unavailable`,
`code=E_NOTIFICATION_DESTINATION_UNAVAILABLE`, RFC3339 `timestamp`)なら、exit 0で
`notification_deferred`を返す。この場合は現在のdrift件数とfingerprintだけを返し、stateを
進めないため、通知先が登録された後の次回timerで同じ通知を再試行できる。

送信のstdoutが空、JSON不正、または別のreceipt／codeの場合は従来どおりexit 1
(`notification_failed`)とし、stateを変更しない。送信成功後だけstateを更新する。deferred判定は
stdoutの構造化receiptだけで行い、stderr文字列やLINE固有のpathには依存しない。
stateは
`~/.rencrow/state/binary-drift-notifier.json`へmode 0600でatomicに保存する。

Linux user systemdへの導入は明示的に次を実行する。installerはchecker、notifier、
`ecosystem.yaml`のsnapshotとunitをuser領域へ配置し、hourly timerを有効化する。

```bash
python3 scripts/install_binary_drift_notifier.py
systemctl --user start rencrow-binary-drift-notify.service
systemctl --user status rencrow-binary-drift-notify.timer --no-pager
```

timerは`OnCalendar=hourly`と`Persistent=true`を使う。検出と通知だけを行い、binaryのbuild、
停止、再配置、再起動は行わない。

## Go以外のmanaged file

Go build stampを持たないrepo所有scriptは、componentの
`deployment.files`に`source_path`、`installed_path`、SHA-256、modeを宣言する。
checkerは配置fileのbytesをhashし、manifestと違えば`MISMATCH`として同じ終了code・通知経路へ
載せる。`--apply --only <component>`では、componentのpinにあるGit blobをbytesのまま読み、
manifest hashを事前検証してからbackup、atomic install、配置後hash検証、receipt記録を行う。
worktreeの未commit差分やOSの改行変換は配置内容へ混ぜない。

現在のmanaged fileはCOREのlog rotate、storage backup、data schedulerと、Toolsのsystem
monitorである。外部backendの`llama-server`、Docker/Gitea、host所有backup scriptはrepo配布物
ではないため、このhash契約へ偽装して取り込まず`UNMAPPED`のまま所有境界を明示する。

## 既知の限界

- **`vcs.modified`はbuild時点の作業treeの状態であり、現在の状態ではない。**
  `DIRTY`はSHAで内容を保証できないことのみを示し、差分の中身は分からない。
- **外部systemは対象外。** Docker/Gitea、`llama-server`、host所有scriptは`UNMAPPED`として
  素通りする。repo所有scriptは上記content hash契約で検証する。
- **hostの`go`に依存する。** buildだけでなくstampの読み取りにも`go version -m`を使う。
- **窓口を別hostのnative service managerへ移した構成の、移設先側はcatalogの契約の外。**
  このhost側は上記`remote_gateway`で表す。移設先（macOS音声hostのsystem LaunchDaemon）は、
  `launchd` host adapterがuser領域のLaunchAgentだけを扱うため、host adapterにも
  `components.<id>.deployment`にも現れず、drift・readiness検査の対象にならない。移設先の確認は
  移設先hostのowner手順で行い、このtoolの結果へ混ぜない。宣言だけ先行させない方針のため、
  LaunchDaemonを表す形式は追加していない。転送先がreadyかどうかは、転送経由の契約URLで間接的に
  確認できるだけである。
  - drift検査: 移設先で動くbinaryはこのhostのartifact pinと無関係で、`remote_gateway`で退役した
    local gatewayのbinaryはpin比較の対象外である。source pin（`components.<id>.version`）は移設先で
    動かすcommitへ進めてよい。
  - 再配置: `--apply`が再起動するのは稼働中のunitだけで、転送unitは`UNMAPPED`のため対象にならない。
    unitをenableまたはstartする処理は無く、このcatalogのscriptで`systemctl enable`を呼ぶのは
    drift通知timerのinstallerだけである。
  - drift通知timerは導入時にcheckerとmanifestのsnapshotを`~/.local/share/rencrow/binary-drift-monitor/`へ置く。
    installerを再実行するまでは、旧snapshotの契約で動き続ける。

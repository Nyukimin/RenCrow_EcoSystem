# ポート台帳と障害時の照合

**接続できないときは、再起動やポート変更の前に、利用者が通る入口から実体までを照合する。** [config/endpoints.json](../config/endpoints.json) がサービス間の通信契約の正本。ポート番号だけを見てサービスを判断しない。閲覧UIが200でも、Botの経路や認証が成功した証拠にはならない。

## どこを引くか

| 調べること | 台帳の項目 |
| --- | --- |
| 利用者はどこに接続するか | `client_routes`（呼出元・宛先ID）、`forwards_to`（転送先）、paths（判明済みのアプリ経路。自動プローブ対象ではない）、`depends`（依存）。未調査の呼出元もある |
| 何が待ち受けるか | エンドポイントの `host`（役割）、`scope`（loopback・LAN・tailnet・wildcard・Unix）、`transport`、`port` または `socket`、`owner`、判明時は `service` |
| 使ってよい条件は何か | `tls`、`auth`、`health.path/codes/readiness`。不明は null・unknown・未記入で、許可や正常を意味しない |
| 何から分かったか | `source` は構成カタログ・各repoの設定/仕様・実機観測を区別する。カタログURLとの対応は `catalog_bindings`。ホスト役割ごとの実IP等はローカル管理 |
| 常に稼働するものか | `active` は契約/配備で利用するもの（観測例を含む）で、稼働保証ではない。`conditional` は構成選択時のみ、`reserved` は割当予約、`retired` は再起動対象外 |

22の構成品と13の実行プロファイルを1件ずつ台帳に含めた。クライアント専用、未配備、ポート根拠未確認は理由を残し、番号を推測しない。モデルの通称やポート一致だけでは重みの同一性は証明できない。UDPも検査対象。短命なクライアントの送信元ポートは割り当てない。

## 初動例：BOARDの画面は開くがBotから接続拒否

| 利用者・機能 | 照合する入口 → 実体 |
| --- | --- |
| 宅内LANのBot | `board-lan` TLS/TCP 18793、/mcp → `board-comm` ループバック18792 |
| 管理用ブラウザ | 8443 または8446 → `board-studio` 18808。同じ実体への別名で、18793とは別のサービス |
| トンネル経由のクライアント | 当該トンネル → 登録された転送先。トンネルのローカルhealth成功と、外部経路・認証済み本文取得は別々 |
| Lumina専用接続 | `lumina-tunnel-health` はKITとは別の待受。ローカルの準備完了と、専用コネクタでの認証付きチャンネル一覧取得を確認済み。返信・電源再起動後の復帰は未試験。 |
| Kuro常駐接続 | `kuro-resident` はUnixソケット。TCPを新設しない。ソケットファイルの存在と実接続も別 |

1. 失敗時刻・利用元役割・接続先ID・期待する操作を確認。接続拒否、タイムアウト、証明書エラー、HTTPステータスを分ける。
2. 対象ホストで所有サービス、bind範囲、待受を照合する。launchdでは登録ドメインも区別する。定義ファイルが存在するだけでは登録・待受を証明しない。
3. 正規のhealthを一つずつ確認する。18793が拒否され18792が正常なら、まず18793の入口を確認する。18792をLANに直接公開して代用しない。
4. 同じ経路を許可された実際のクライアントから確認する。OS上の待受、TCP到達、TLS検証、health、認証済みアプリ応答は別の証拠。許可のない認証・本文取得・投稿で試さない。
5. `live=200`・`ready=503` は、プロセスは応答するが依存先等が未準備という状態。本体が停止したとは断定しない。停止指定のモデル・ワーカーは再起動せず分けて記録する。現象、原因が確定した範囲、未確認、次の1手を残す。

### コマンド（Python標準ライブラリ）

変更前・CIで、カタログの通信URLが登録漏れになっていないか、ポート/TLS・転送先・重複などを検査する。

```sh
python scripts/validate_endpoints.py
python -m unittest discover -s tests -p 'test_*.py'
```

運用時は**実際の対象ホストで**受動的に採取する。次はcontrolホストの例。標準出力はJSONで、公開・commitしない。一回だけ対象のローカルhealthを取得する場合のみ、採取コマンドに `--probe board-comm` を追加する（ループバック・許可済みhealthのみ、2秒、本文・認証・転送なし）。全ポートへのネットワーク走査ではない。

```sh
f="${TMPDIR:-/tmp}/rencrow.snapshot.private.json"
python scripts/collect_endpoint_snapshot.py --host control > "$f" &&
python scripts/check_endpoint_runtime.py --snapshot "$f"
```

PowerShell（文字コードを明示）：

```powershell
$f = Join-Path $env:TEMP 'rencrow.snapshot.private.json'
$out = python scripts/collect_endpoint_snapshot.py --host control
if ($LASTEXITCODE -eq 0) {
  [IO.File]::WriteAllText($f, ($out -join [Environment]::NewLine), [Text.UTF8Encoding]::new($false))
  python scripts/check_endpoint_runtime.py --snapshot $f
}
```

通常のOS権限では全リスナーを断定できないため採取結果は `complete:false`。対応付けられない所有者・インターフェイスは未確認。複数方式を併用して網羅性を確認した場合に限り別途 `complete:true` を渡せる。台帳外ポートは、明示的に登録した所有者との突き合わせ、または個別に確認した設定・観測記録で確認する。無関係なOSプロセスは棚卸ししない。

**設定と利用元での結果を突き合わせる例**（説明用の値で実測ではない）。採取したスナップショットに `settings` と `receipts` を加えて診断する。`settings` は実効設定を確認した場合のみ、`tls_verified` は証明書検証まで成功した場合のみ記録。ヘッダー・本文・トークン・実URLは入れない。

```json
{"host":"control","complete":false,"listeners":[],
 "settings":[{"endpoint_id":"board-lan","transport":"tcp","scope":"lan","port":18793}],
 "receipts":[{"endpoint_id":"board-lan","path":"/health/live","error":"connection_refused"},
             {"endpoint_id":"board-comm","path":"/health/live","status_code":200}]}
```

`SETTING_DRIFT` は設定ずれ、`LISTENER_DRIFT` は待受ずれ、`OWNER_MISMATCH` は所有者不一致。401/403は認証境界への到達を示し得るが、認証成功ではない。404は経路・許可リストを確認し、readyの503は依存先を確認。HTTPSの未検証・失敗は成功にしない。診断の終了値は 0＝報告対象に異常/未確認なし、1＝対応が必要、2＝入力不正、3＝未確認あり。0も全システムの動作保証ではない。

## ホストの重なりと既知の配置差

同じ物理ホスト・同じtransportで同一ポート/範囲を二重に待ち受けることは不可。wildcardは狭いbindとも衝突する。TCPとUDP、別ホスト、異なるインターフェイスへの限定bind、Unixソケット、プロキシの入口と転送先を区別する。論理役割を同居させる場合は**配備時にも**実割当で検査する。共用の汎用ランチャ名だけで所有サービスを決めない。

- 配備前の静的検査：`python scripts/validate_endpoints.py --topology <private-allocation.json>`。形式は `{"hosts":{"k2-profile":"compute-a","muse-profile":"compute-a"},"exclude_endpoints":["muse-glimmer"]}`。同居する役割には同じ仮名を使い、除外は実際に使用しないconditionalだけ。
- 実機採取：`python scripts/collect_endpoint_snapshot.py --host control --topology <private-observation.json>`。こちらは**別形式**で、`addresses` に実機のアドレス→lan/tailnet、`owners` に確認済み実行名→台帳owner、`sockets` にID→現地の絶対パスを任意指定。いずれのファイルもリポジトリ外に置く。
- **Vision・人物カタログ:** Visionの既定8770に対し、control配備は選択された設定ファイルで18770に上書き。人物カタログは既定18087に対し、起動サービスが18797を明示。両者とも設定と実待受が一致する。既定を実機へ書き戻さない。
- **PORTAL:** home-dual-accessプロファイルでは、宅内LANから18791の /living に直接入る経路と、Tailscale Serveの8447から同じアプリケーションの /living に転送する経路を維持する。access_routesのentryは利用者の入口、applicationは実体である。二つのプロセスや新規トンネルを用意するものではない。ローカルhealth URLと既定のloopback配備は残し、確定した実機bindは非公開の配備情報として照合する。宅外公開を許可する契約ではない。
- 正本の既定のbindは変更しない。現地で確認し承認した値をリポジトリ外のファイルに {"profile":"home-dual-access","bind_scopes":{"portal":"<現地で確認したscope>"}} の形で記録し、静的検査・スナップショット診断の両方に --site-profile で渡せる。検査対象の選択だけで、ポート開放や設定変更は行わない。差を消すために未承認の値を採用しない。
- 経路障害時は両経路をそれぞれ許可された端末から確認する。同じ画面の200でも他方を確認したことにはならない。LLMの8091はループバックの埋め込みと異なるインターフェイスのノードに分かれる。

## 変更契約

ポートの新設・移動・統合・廃止時は、(1) 所有モジュールの設定/根拠を確認、(2) 安定IDで台帳のホスト・bind・用途・依存・health・出典を更新、(3) 既存 `ecosystem.yaml` の配備URLと `catalog_bindings` を同時に更新、(4) 静的検証・テスト・配備先の非公開トポロジー検証、(5) 配備後は利用元と実体の両方で確認。別リポジトリの変更は該当モジュールも照合する。CIが自動照合するのはこのリポジトリ内のカタログで、全モジュールの稼働状態をリアルタイム追跡するものではない。ポートを変更したから直った、ではなく原因と終了条件を残す。台帳更新自体は設定の書き換え、外部公開、再起動、認証の解除を行わない。

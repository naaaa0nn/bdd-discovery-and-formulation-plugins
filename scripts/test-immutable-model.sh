#!/usr/bin/env bash
# immutable_model.py（write-persistence の保存設計を検査）を、正例・反例・境界例で確かめる。
# fixture は scripts/fixtures/command-data-model/ にあり、反例は一時ディレクトリへ写した fixture を一か所だけ変えて作る。
# 反例の合格述語は「検査が違反として exit 1 を返し、診断に決まった文言が出る」だけにする。exit 2（入力を読めない）を拒否と誤認しない。
set -uo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
checker="$ROOT/plugins/bdd-discovery-and-formulation/skills/write-persistence/scripts/immutable_model.py"
fixtures="$ROOT/scripts/fixtures/command-data-model"
passed=0 failed=0
pass() { printf 'PASS: %s\n' "$1"; passed=$((passed + 1)); }
fail() { printf 'FAIL: %s\n' "$1"; failed=$((failed + 1)); }
for cmd in python3 perl rg; do
  command -v "$cmd" >/dev/null 2>&1 || { echo "[error] command $cmd が無い" >&2; exit 2; }
done
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# fresh: fixture を一時ディレクトリへ写し直す。
fresh() { rm -rf "$work/m"; mkdir -p "$work/m"; cp -R "$fixtures"/. "$work/m/"; }
# accepts <名前> <資料...>: exit 0 なら合格。
accepts() { local name=$1; shift; python3 "$checker" check "$@" >/dev/null 2>&1 && pass "$name" || fail "$name"; }
# rejects <名前> <診断の文言> <資料...>: exit 1 で、診断に文言が出れば合格。
rejects() {
  local name=$1 expected=$2; shift 2
  local output status
  output=$(python3 "$checker" check "$@" 2>&1); status=$?
  if [ "$status" -eq 1 ] && rg -F -- "$expected" <<< "$output" >/dev/null; then pass "$name"; else fail "${name}（exit ${status}）"; fi
}
# edit <perl の置換>: 一時ディレクトリの valid.md を書き換える。
edit() { perl -0pi -e "$1" "$work/m/valid.md"; }

fresh; accepts "左欄にBDDと業務シナリオを併記した構造の正例" "$work/m/valid.md"
fresh; accepts "技術処理単独の資料は業務知識BDD対応表を要しない" "$work/m/technical-only.md"
fresh; edit 's/^<!-- 保存規約: 基底イベント -->\n//m; s/reservation_base_events/reservation_history/g; s/`occurred_at`/`effective_at`/g; s/(\| `effective_at` \| timestamptz \|  \| 起きた時点 \|)/$1\n| `recorded_at` | timestamptz |  | 記録した時点 |/'; accepts "規約を選ばない資料は独自の表名と二時点を使える" "$work/m/valid.md"
edit 's/\| 保存表現 \|/| 保存の形 |/'; rejects "規約を選ばない資料も分類表の形を検査する" "分類表が0個ある" "$work/m/valid.md"
fresh; edit 's/\| 業務知識のBDD \| この資料のBDD \|/| 業務知識 | この資料 |/'; rejects "業務の資料はBDD対応表を要する" "業務の資料にBDD対応表が無い" "$work/m/valid.md"
fresh; accepts "持ち主を参照する資料との組の正例" "$work/m/valid.md" "$work/m/reader.md"
fresh; accepts "条件付きNULL・状態・削除フラグを含むだけでは拒まない" "$work/m/conditional-null.md"
fresh; edit 's/\| 保存表現 \|/| 保存の形 |/'; rejects "列名が契約と違う分類表を拒否" "分類表が0個ある" "$work/m/valid.md"
fresh; edit 's/\| 現在状態 \|/| イベント列 |/'; rejects "リソース系でイベント列を選んだ分類を拒否" "リソース系の論理テーブルに対し、分類表の「保存表現」列でイベント列を選択している" "$work/m/valid.md"
fresh; rejects "性質が派生のテーブルを拒否" "許可値ではない: 派生" "$work/m/derived.md"
fresh; rejects "未分類のテーブルを拒否" "定義したテーブルが分類表にも参照の表にも無い" "$work/m/unclassified.md"
fresh; edit 's/`occurred_at` \| timestamptz \|  \| 要求した時点/`requested_at` | timestamptz |  | 要求した時点/'; rejects "occurred_at の無い技術イベントを拒否" "occurred_at の列が無い" "$work/m/valid.md"
fresh; edit 's/(\| `reason` \| text \|  \| 取消の理由 \|)/$1\n| `occurred_at` | timestamptz |  | 取り消した時点 |/'; rejects "occurred_at を持つ詳細イベントを拒否" "詳細イベントが occurred_at の列を持つ" "$work/m/valid.md"
fresh; edit 's/(\| `reason` \| text \|  \| 取消の理由 \|)/$1\n| `cancelled_at` | timestamptz |  | 取り消した時点 |/'; accepts "名前が _at で終わるだけの詳細イベントの列は拒まない" "$work/m/valid.md"
fresh; edit 's/(\| `occurred_at` \| timestamptz \|  \| 起きた時点 \|)/$1\n| `recorded_at` | timestamptz |  | 記録した時点 |/'; accepts "名前が _at で終わるだけの基底イベントの列は拒まない" "$work/m/valid.md"
fresh; edit 's/reservation_base_events/reservation_header/g'; rejects "_events で終わらないイベント表を拒否" "_eventsで終わらない" "$work/m/valid.md"
fresh; edit 's/\n\| `version` \| bigint \|  \| 予約の中の順序 \|//'; rejects "version の無い基底イベントを拒否" "基底イベントに適用後のバージョン version が無い" "$work/m/valid.md"
fresh; edit 's/\n\| `current_version` [^\n]*//'; accepts "導出した現在のバージョンを論理リソースに要求しない" "$work/m/valid.md"
fresh; edit 's/\n\| `status` \| text \|  \| いまの状態 \|//'; accepts "導出した現在状態を論理リソースに要求しない" "$work/m/valid.md"
fresh; edit 's/\n\| `reservations` \| `reservation_base_events` [^\n]*//'; rejects "リソースと結ばれていない基底イベントを拒否" "リソース系・業務のテーブルと結ばれていない" "$work/m/valid.md"
fresh; edit 's/\n\| イベント系 \| 技術 \| `cancel_notice_succeeded_events`[^\n]*//; s/\n### `cancel_notice_succeeded_events`.*?(?=\n## )//s'; accepts "要求と完了の形を一律に強制しない" "$work/m/valid.md"
fresh; edit 's/\n\| `version` \| bigint \|  \| 要求の中の回収の順序 \|//'; accepts "回収のバージョンを一律に強制しない" "$work/m/valid.md"
fresh; edit 's/(\| `reason` \| text \|  \| 取消の理由 \|)/$1\n| `refund_due_on` | date |  | 返金の期限 |/'; accepts "詳細イベントの日付の列は拒まない" "$work/m/valid.md"
fresh; edit 's/^## リソース系とイベント系$/## 予約は現在状態、出来事はイベント列で残す/m; s/^## 予約と出来事の関係$/## 予約と二つのイベント表/m'; accepts "見出しの文言に依らず目印で読む" "$work/m/valid.md"
fresh; printf '\n| 系列 | 性質 | 論理テーブル | 保存表現 | 根拠 |\n|---|---|---|---|---|\n' >> "$work/m/valid.md"; rejects "分類の表が二つある資料を拒否" "分類表が2個ある" "$work/m/valid.md"
fresh; edit 's/(### `reservation_cancelled_events`[^\n]*\n\n[^\n]*\n)\n\| 列 .*?\n(?=\n### )/$1/s'; rejects "列の表の無いテーブルを拒否" "分類したテーブルに列の表が無い" "$work/m/valid.md"
fresh; edit 's/(## テーブル定義\n)/$1\n| 列 | 型 | キー | 意味 |\n|---|---|---|---|\n| `note` | text |  | メモ |\n/'; rejects "定義の見出しの外の列の表を拒否" "列の表がテーブルの定義の見出しの下に無い" "$work/m/valid.md"
fresh; edit 's/\| `reason` \| text \|  \|/| `reason` | text | 主キー |/'; rejects "許されないキーの欄を拒否" "列の行が" "$work/m/valid.md"
fresh; edit 's/(\| `reservation_base_events` \| `reservation_cancelled_events` [^\n]*)/$1\n| `reservations` | `rooms` | 多対1 | 予約した会議室 |/'; rejects "分類にも参照にも無いテーブルを結ぶ関係を拒否" "関係の表のテーブルが分類表にも参照の表にも無い" "$work/m/valid.md"
fresh; edit 's/(## テーブル定義\n)/```mermaid\nerDiagram\n    reservations {\n        uuid reservation_id PK\n    }\n```\n\n$1/'; rejects "Mermaid のブロックを拒否" "Mermaid のブロックがある" "$work/m/valid.md"
fresh; rm "$work/m/valid.assets/model.drawio.svg"; rejects "実在しない図の参照を拒否" "図の参照先のファイルが無い" "$work/m/valid.md"
fresh; perl -0pi -e 's/`reservation_id`、`status`/`reservation_id`、`guest_name`/' "$work/m/reader.md"; rejects "持ち主の列の表に無い読む列を拒否" "読む列が持ち主の列の表に無い" "$work/m/reader.md"
fresh; perl -0pi -e 's/\(valid\.md\)/(missing.md)/' "$work/m/reader.md"
output=$(python3 "$checker" check "$work/m/reader.md" 2>&1); status=$?
[ "$status" -eq 0 ] && rg -F '"unverified"' <<< "$output" >/dev/null && pass "まだ無い持ち主は未確認として報告し、合否に数えない" || fail "まだ無い持ち主の扱い（exit ${status}）"
fresh; perl -0pi -e 's/reservation_base_events/room_base_events/g' "$work/m/derived.md"; accepts "残りの引数の資料の違反では判定する資料を落とさない" "$work/m/valid.md" "$work/m/derived.md"
fresh; edit 's/(\| リソース系 \| 業務 \| `reservations` [^\n]*\n)/$1| リソース系 | 技術 | `external_accounts` | 現在状態 | 認証の識別子を失うと利用を続けられない（品質要求） |\n/; s/(### `reservations`)/### `external_accounts`（外部の認証とのひも付け）\n\nひも付け。\n\n| 列 | 型 | キー | 意味 |\n|---|---|---|---|\n| `external_subject` | text | PK | 外部の認証の識別子 |\n| `user_id` | uuid |  | 利用者 |\n\n$1/'; accepts "技術のリソースは status と current_version を求めない" "$work/m/valid.md"
fresh; perl -0pi -e 's/(\| リソース系 \| 業務 \| `entries`[^\n]*\n)/$1| リソース系 | 業務 | `reservations` | 現在状態 | 入室の業務知識 |\n/; s/\n\| `reservations` \| `reservation_id`、`status` \|[^\n]*//; s/^(### `entries`)/### `reservations`（予約）\n\n予約。\n\n| 列 | 型 | キー | 意味 |\n|---|---|---|---|\n| `reservation_id` | uuid | PK | 予約 |\n\n$1/m' "$work/m/reader.md"
rejects "残りの引数の資料も同じテーブルを分類していれば判定する資料で拒否" "同じテーブルをほかの資料も分類している" "$work/m/valid.md" "$work/m/reader.md"
fresh; edit 's/\| BDD-001 \| 対象外 \|/| BDD-001 | 対象外（拒否） |/'; rejects "許されない対応の欄を拒否" "この資料のBDDの欄が許された形ではない" "$work/m/valid.md"
fresh; edit 's/\| BDD-001 \| 対象外 \|/| BDD-001 | BDD-009 |/'; rejects "この資料に無い BDD を指す対応を拒否" "この資料に BDD-009 が無い" "$work/m/valid.md"
fresh; edit 's/\| BDD-001 \| 対象外 \|/| 業務シナリオ001 | 対象外 |/'; rejects "同じ業務シナリオの桁違いによる重複を拒否" "業務知識の 業務シナリオ1 が二行ある" "$work/m/valid.md"
fresh; edit 's/業務シナリオ1/業務シナリオ0/'; rejects "正整数でない業務シナリオを拒否" "対応の行の業務知識の参照が許された形ではない" "$work/m/valid.md"
fresh; edit 's/\| 業務シナリオ1 \| クエリデータモデル \|/| 業務シナリオ1 | 業務シナリオ2 |/'; rejects "右欄の業務シナリオ表記を拒否" "この資料のBDDの欄が許された形ではない" "$work/m/valid.md"
fresh; edit 's/\| 業務シナリオ1 \| クエリデータモデル \|/| 業務シナリオ1 | BDD-101 |/; s/\z/\n### [BDD-101] 確定した事実が残る\n/'; accepts "右欄は自資料にある BDD を参照できる" "$work/m/valid.md"
fresh; perl -0pi -e 's/\(valid\.md\)/(missing.md)/; s/`reservation_id`、`status`/未定/; s/\n\| `reservations` \| `entries` [^\n]*//' "$work/m/reader.md"
output=$(python3 "$checker" check "$work/m/reader.md" 2>&1); status=$?
[ "$status" -eq 0 ] && rg -F '"unverified"' <<< "$output" >/dev/null && pass "持ち主の資料が無い間の未定の参照は未確認として通す" || fail "持ち主の資料が無い間の未定の参照（exit ${status}）"
output=$(python3 "$checker" check-set "$work/m/valid.md" "$work/m/reader.md" 2>&1); status=$?
[ "$status" -eq 0 ] && rg -F '"unverified"' <<< "$output" >/dev/null && pass "複数資料の検査でも持ち主の欠けは未確認にとどめる" || fail "複数資料の未確認（exit ${status}）"
fresh; perl -0pi -e 's/`reservation_id`、`status`/未定/; s/\n\| `reservations` \| `entries` [^\n]*//' "$work/m/reader.md"; rejects "持ち主の資料があるのに残った未定を拒否" "持ち主の資料があるのに「未定」のまま残っている" "$work/m/reader.md"
fresh; perl -0pi -e 's/`reservation_id`、`status`/未定/' "$work/m/reader.md"; rejects "未定の参照を関係の表に載せた資料を拒否" "読む列が「未定」の参照を関係の表に載せている" "$work/m/reader.md"
fresh; edit 's/(\| イベント系 \| 技術 \| `cancel_notice_succeeded_events`[^\n]*\n)/$1| イベント系 | 技術 | `cancel_notice_batch_completed_events` | イベント列 | 取消を知らせる要求 |\n/; s/(### `reservations`)/### `cancel_notice_batch_completed_events`（単位の完了）\n\n単位を終えた事実。\n\n| 列 | 型 | キー | 意味 |\n|---|---|---|---|\n| `batch_id` | uuid | PK | 単位 |\n| `occurred_at` | timestamptz |  | 終えた時点 |\n\n$1/'; accepts "単位の集合を別表に置かない型を許す" "$work/m/valid.md"
fresh; edit 's/(\| `reason` \| text \|  \| 取消の理由 \|)/$1\n| `room_code` | text |  | 会議室 |/'
output=$(python3 "$checker" check "$work/m/valid.md" 2>&1); status=$?
[ "$status" -eq 0 ] && rg -F '"warning": "reservations.room_code"' <<< "$output" >/dev/null && pass "リソースと詳細イベントの同じ名前の列は警告にとどめる" || fail "写しの警告（exit ${status}）"
fresh; python3 "$checker" check-set "$work/m/valid.md" "$work/m/reader.md" >/dev/null 2>&1 && pass "複数資料の検査の正例" || fail "複数資料の検査の正例"
fresh; perl -0pi -e 's/\| `reservations` \| `reservation_id`、`status` \| \[[^\n]*/| 未定 | 未定 | [予約のコマンドデータモデル](missing.md) |/; s/\n\| `reservations` \| `entries` [^\n]*//' "$work/m/reader.md"
output=$(python3 "$checker" check "$work/m/reader.md" 2>&1); status=$?
[ "$status" -eq 0 ] && rg -F '"unverified"' <<< "$output" >/dev/null && pass "テーブル名も未定の参照は未確認として通す" || fail "テーブル名も未定の参照（exit ${status}）"
fresh; perl -0pi -e 's/\| `reservations` \| (`reservation_id`、`status`) \|/| 未定 | $1 |/' "$work/m/reader.md"; rejects "テーブル名が未定なのに読む列を書いた参照を拒否" "テーブル名が「未定」なのに読む列が書かれている" "$work/m/reader.md"
fresh; perl -0pi -e 's/\[予約のコマンドデータモデル\]\(valid\.md\)/範囲の外: [要件](..\/要件.md)/' "$work/m/reader.md"; accepts "範囲の外の持ち主の参照は照合しない" "$work/m/reader.md"
python3 "$checker" check-set "$work/m/reader.md" >/dev/null 2>&1 && pass "範囲の外の持ち主は複数資料の検査でも違反に数えない" || fail "範囲の外の持ち主の複数資料の検査"
python3 "$checker" check >/dev/null 2>&1; [ $? -eq 2 ] && pass "引数の無い呼び出しは exit 2" || fail "引数の無い呼び出しの終了code"
python3 "$checker" check "$work/none.md" >/dev/null 2>&1; [ $? -eq 2 ] && pass "読めない資料は exit 2" || fail "読めない資料の終了code"

printf '\nimmutable_model.py: %d passed, %d failed\n' "$passed" "$failed"
[ "$failed" -eq 0 ]

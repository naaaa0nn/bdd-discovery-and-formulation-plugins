#!/usr/bin/env bash
# query_model.py（write-query-model のクエリモデルを検査）を、正例・反例・境界例で確かめる。
# fixture は scripts/fixtures/query-data-model/valid.md で、持ち主は scripts/fixtures/command-data-model/valid.md である。
# 反例は一時ディレクトリへ写した fixture を一か所だけ変えて作り、合格述語は「exit 1 と決まった診断の文言」だけにする。
set -uo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
checker="$ROOT/plugins/bdd-discovery-and-formulation/skills/write-query-model/scripts/query_model.py"
fixtures="$ROOT/scripts/fixtures"
passed=0 failed=0
pass() { printf 'PASS: %s\n' "$1"; passed=$((passed + 1)); }
fail() { printf 'FAIL: %s\n' "$1"; failed=$((failed + 1)); }
for cmd in python3 perl rg; do
  command -v "$cmd" >/dev/null 2>&1 || { echo "[error] command $cmd が無い" >&2; exit 2; }
done
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
doc="$work/f/query-data-model/valid.md"

fresh() { rm -rf "$work/f"; mkdir -p "$work/f"; cp -R "$fixtures/query-data-model" "$fixtures/command-data-model" "$work/f/"; }
accepts() { local name=$1; shift; python3 "$checker" check "$@" >/dev/null 2>&1 && pass "$name" || fail "$name"; }
rejects() {
  local name=$1 expected=$2; shift 2
  local output status
  output=$(python3 "$checker" check "$@" 2>&1); status=$?
  if [ "$status" -eq 1 ] && rg -F -- "$expected" <<< "$output" >/dev/null; then pass "$name"; else fail "${name}（exit ${status}）"; fi
}
edit() { perl -0pi -e "$1" "$doc"; }

fresh; accepts "読み取り元が未決でも取得仕様と例は書ける" "$work/f/query-data-model/pending-source.md"
fresh; accepts "正例" "$doc"
fresh; edit 's/\| reservation_id \| room_code \| use_on \| status \|/| reservation_id | room_name | use_on | status |/'; rejects "持ち主の列の表に無い列を拒否" "持ち主の列の表に無い列を読んでいる" "$doc"
fresh; edit 's/\n\| `reservations` \| \[[^\n]*//'; rejects "読むテーブルの表に無いテーブルを拒否" "読むテーブルの表に無い" "$doc"
fresh; edit 's/\*\*`reservations`\*\*/**`entries`**/; s/\| `reservations` \|/| `entries` |/'; rejects "持ち主が分類していないテーブルを拒否" "持ち主の資料がこのテーブルを分類していない" "$doc"
fresh; edit 's#\.\./command-data-model/valid\.md#../command-data-model/none.md#'
output=$(python3 "$checker" check "$doc" 2>&1); status=$?
[ "$status" -eq 0 ] && rg -F '"unverified"' <<< "$output" >/dev/null && pass "まだ無い持ち主は未確認として報告し、合否に数えない" || fail "まだ無い持ち主の扱い（exit ${status}）"
fresh; edit 's/\*\*取得結果\*\*\n\n\| 会議室 \| 予約 \|\n\|---\|---\|\n\| A \| R-2 \|\n\| B \| R-1 \|\n//'; rejects "取得結果の無い BDD を拒否" "「**取得結果**」の行が0個ある" "$doc"
fresh; edit 's/(\*\*取得結果\*\*\n)/$1\n| 会議室 |\n|---|\n| A |\n\n$1/'; rejects "取得結果が二つある BDD を拒否" "「**取得結果**」の行が2個ある" "$doc"
fresh; edit 's/\[BDD-002\]/[BDD-001]/'; rejects "BDD 番号の重複を拒否" "BDD の番号が" "$doc"
fresh; printf '\n| 系列 | 性質 | 論理テーブル | 保存表現 | 根拠 |\n|---|---|---|---|---|\n' >> "$doc"; rejects "分類の表を持つ資料を拒否" "クエリデータモデルが分類の表を持っている" "$doc"
fresh; printf '\n| 列 | 型 | キー | 意味 |\n|---|---|---|---|\n| `room_code` | text |  | 会議室 |\n' >> "$doc"; rejects "列の表を持つ資料を拒否" "クエリデータモデルが列の表を持っている" "$doc"
fresh; printf '\n```mermaid\nflowchart TD\n  A --> B\n```\n' >> "$doc"; rejects "Mermaid のブロックを持つ資料を拒否" "Mermaid のブロックがある" "$doc"
fresh; edit 's/^## 読むテーブル$/## 予約のテーブルだけを読む/m'; accepts "見出しの文言に依らず目印で読む" "$doc"
fresh; edit 's/\| \[担当者の確認\]\(journey\.md#担当者の確認\) \| 対象外 \|/| [担当者の確認](journey.md#担当者の確認) | クエリデータモデル |/'; rejects "許されない対応の欄を拒否" "この資料のBDDの欄が許された形ではない" "$doc"
fresh; edit 's/\| \[予約の確認\]\(journey\.md#予約の確認\) \| BDD-002 \|/| [予約の確認](journey.md#予約の確認) | BDD-002、BDD-007 |/'; rejects "この資料に無い BDD を指す対応を拒否" "この資料に BDD-007 が無い" "$doc"
fresh; edit 's/\[指定日の予約\]\(calculation\.md#指定日の予約\)/指定日の予約/'; rejects "リンクでない根拠を拒否" "根拠への Markdown リンク" "$doc"
fresh; edit 's/\[予約の確認\]\(journey\.md#予約の確認\)/[別名](calculation.md#指定日の予約)/'; rejects "同じリンク先の重複を拒否" "根拠のリンク先" "$doc"
fresh; edit 's/\| 読み取りの根拠 \| この資料のBDD \|/| 根拠 | 対応 |/'; rejects "対応表の欠けを拒否" "対応の表が0個ある" "$doc"
fresh; edit 's/\| BDD-001 \|/| BDD-001、BDD-002 |/'; accepts "一つの計算から複数BDDへの対応" "$doc"
fresh; edit 's/^\| \[指定日の予約\][^\n]*\n//m'; accepts "場面だけを根拠にする対応" "$doc"
fresh; edit 's/^\| \[(?:予約の確認|担当者の確認)\][^\n]*\n//mg'; accepts "計算だけを根拠にする対応" "$doc"
fresh; python3 "$checker" check-set "$doc" >/dev/null 2>&1 && pass "複数資料の検査の正例" || fail "複数資料の検査の正例"
fresh; edit 's#\.\./command-data-model/valid\.md#../command-data-model/none.md#'
output=$(python3 "$checker" check-set "$doc" 2>&1); status=$?
[ "$status" -eq 0 ] && rg -F '"unverified"' <<< "$output" >/dev/null && pass "複数資料の検査でも持ち主の欠けは未確認にとどめる" || fail "複数資料の未確認（exit ${status}）"
fresh; edit 's/(## BDD\n)/## 所与の読み取り元\n\n| 所与の読み取り元 | 読む事実 | 持ち主 |\n|---|---|---|\n| 会議室の案内 | 会議室ごとの名前 | 範囲の外: [案内の要件](..\/要件.md) |\n\n$1/; s/(\*\*取得結果\*\*\n\n\| 会議室 \| 予約 \|\n\|---\|---\|\n\| A)/**所与: 会議室の案内**\n\n| 会議室 | 名前 |\n|---|---|\n| A | 大会議室 |\n\n$1/'; accepts "所与の読み取り元を読む BDD の正例" "$doc"
fresh; edit 's/(\*\*取得結果\*\*\n\n\| 会議室 \| 予約 \|\n\|---\|---\|\n\| A)/**所与: 会議室の案内**\n\n| 会議室 | 名前 |\n|---|---|\n| A | 大会議室 |\n\n$1/'; rejects "所与の読み取り元の表に無い読み取り元を拒否" "所与の読み取り元の表に無い" "$doc"
fresh; edit 's/(## BDD\n)/## 所与の読み取り元\n\n| 所与の読み取り元 | 読む事実 | 持ち主 |\n|---|---|---|\n| 会議室の案内 | 会議室ごとの名前 | [案内の要件](..\/要件.md) |\n\n$1/'; rejects "範囲の外と宣言していない所与の読み取り元を拒否" "所与の読み取り元の行が" "$doc"
python3 "$checker" check >/dev/null 2>&1; [ $? -eq 2 ] && pass "引数の無い呼び出しは exit 2" || fail "引数の無い呼び出しの終了code"

printf '\nquery_model.py: %d passed, %d failed\n' "$passed" "$failed"
[ "$failed" -eq 0 ]

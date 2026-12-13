#!/usr/bin/env bash
# business_knowledge.py（write-business-knowledge が保存した業務知識に一回かける検査）を、正例・反例・境界例で確かめる。
# fixture は scripts/fixtures/business-knowledge/ にあり、反例は一時ディレクトリへ写した fixture を一か所だけ変えて作る。
# 反例の合格述語は「検査が違反として exit 1 を返し、診断に決まった文言が出る」だけにする。
set -uo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
checker="$ROOT/plugins/bdd-discovery-and-formulation/skills/write-business-knowledge/scripts/business_knowledge.py"
fixtures="$ROOT/scripts/fixtures/business-knowledge"
passed=0 failed=0
pass() { printf 'PASS: %s\n' "$1"; passed=$((passed + 1)); }
fail() { printf 'FAIL: %s\n' "$1"; failed=$((failed + 1)); }
for cmd in python3 perl rg find; do
  command -v "$cmd" >/dev/null 2>&1 || { echo "[error] command $cmd が無い" >&2; exit 2; }
done
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
owner="$work/k/予約/business-knowledge.md"
user="$work/k/入室/business-knowledge.md"
named="$work/k/入場券/business-knowledge.md"

fresh() { rm -rf "$work/k"; mkdir -p "$work/k"; cp -R "$fixtures"/. "$work/k/"; }
accepts() { local name=$1; shift; python3 "$checker" "$@" >/dev/null 2>&1 && pass "$name" || fail "$name"; }
rejects() {
  local name=$1 expected=$2; shift 2
  local output status
  output=$(python3 "$checker" "$@" 2>&1); status=$?
  if [ "$status" -eq 1 ] && rg -F -- "$expected" <<< "$output" >/dev/null; then pass "$name"; else fail "${name}（exit ${status}）"; fi
}
unverified() {
  local name=$1; shift
  local output status
  output=$(python3 "$checker" "$@" 2>&1); status=$?
  if [ "$status" -eq 0 ] && rg -F '"unverified"' <<< "$output" >/dev/null; then pass "$name"; else fail "${name}（exit ${status}）"; fi
}
edit() { perl -0pi -e "$2" "$1"; }

# 正例
fresh; accepts "持ち主の資料の正例" check "$owner"
fresh; accepts "前提で持ち主を指す資料の正例" check "$user"
fresh; accepts "前提のリンク先がある資料の組の正例" check-set "$owner" "$user"

examples="${checker%/scripts/*}/assets/examples"
example_count=0
while IFS= read -r -d '' example; do
  example_count=$((example_count + 1))
  output=$(python3 "$checker" check "$example")
  if [ "$?" -eq 0 ]; then
    pass "同梱見本 $example"
  else
    fail "同梱見本 $example"
    printf '%s\n' "$output"
  fi
done < <(find "$examples" -type f -name '*.md' -print0)
[ "$example_count" -gt 0 ] || fail "同梱見本が見つからない"

# 境界例
fresh; accepts "名前付きの行い、決まりへの参照、短い比較表を通す" check "$named"
fresh; edit "$named" 's/^どの決まりによるか：[^\n]*\n\n//m; s/^\| 条件 \|[^\n]*\n(?:\|[^\n]*\n)*\n//m'; accepts "文章だけの行いを通す" check "$named"
fresh; edit "$owner" 's/^### 利用者\n\n[^\n]+/該当なし。この判断で外部の保証を使わない。/m; s/利用者、一部屋一日一件/一部屋一日一件/'; accepts "該当なしの小見出しを理由つきで残せる" check "$owner"
fresh; accepts "状態を持たない資料のいつでもを通す" check "$user"
fresh; edit "$owner" 's/^\| 予約している、取り消した \| 利用者 \| 予約する \|[^\n]*\n/| 予約している | 利用者 | 予約する | できない。何も変わらない | 予約している |\n| 取り消した | 利用者 | 予約する | できない。何も変わらない | 取り消した |\n/m'; accepts "状態を一つずつに分けた行も通す" check "$owner"
fresh; edit "$owner" 's/^### 予約している（Active）$/### 予約している/m'; accepts "英名を添えない状態の名前でも表から引ける" check "$owner"
fresh; edit "$user" 's#\.\./予約/business-knowledge\.md#../無い/business-knowledge.md#g'; unverified "前提のリンク先が無ければ未確認として通す" check-set "$user"
fresh; edit "$owner" 's/^### 利用者$/### 予約/m; s/利用者、一部屋一日一件/予約、一部屋一日一件/'; accepts "前提の同じ名前は二つの資料の照合に数えない" check-set "$owner"
fresh; accepts "check は前提のリンク先を照合しない" check "$user"

# 目的・各章の内容と見出し
fresh; edit "$owner" 's/^(# 業務の目的 — 誰のために何を守るか？\n\n)[^\n]+/$1/m'; rejects "空の目的を拒否" "「業務の目的」の本文がない" check "$owner"
fresh; edit "$owner" 's/^(# 業務の目的 — 誰のために何を守るか？\n\n)([^\n]+)/$1<!-- $2 -->/m'; rejects "コメントだけの目的を拒否" "「業務の目的」の本文がない" check-set "$owner" "$user"
fresh; edit "$owner" 's/^(# 業務の目的 — 誰のために何を守るか？\n\n)([^\n]+)/$1```markdown\n$2\n```/m'; rejects "コードブロックだけの目的を拒否" "「業務の目的」の本文がない" check "$owner"
fresh; edit "$owner" 's/^(## 将来の義務\n\n)[^\n]+/$1該当なし。この業務には義務が生じない。/m'; accepts "該当なしの項目を通す" check "$owner"
fresh; edit "$owner" 's/^(## 判定時点\n\n)[^\n]+/$1未確定。時刻の境界で取り消せるかを確定できない。/m'; accepts "未確定を明示した項目を通す" check "$owner"
fresh; edit "$owner" 's/^(## 役割\n\n)[^\n]+/$1/m'; rejects "空の役割を拒否" "「役割」の本文がない" check "$owner"
fresh; edit "$owner" 's/^# 業務の責任 — 何を決め、何を委ねるか？\n\n[^\n]+\n\n//m'; rejects "章の欠けを拒否" "章の見出しが指定の順序と一致しない" check "$owner"
fresh; edit "$owner" 's/^# 外部との約束 — 何を前提に何を保証するか？$/# 状態不変条件 — どの状態でも何が成り立つか？/m'; rejects "章の順の崩れを拒否" "章の見出しが指定の順序と一致しない" check "$owner"
fresh; edit "$owner" 's/^# 業務の目的 — 誰のために何を守るか？/# 会議室の予約\n\n# 業務の目的 — 誰のために何を守るか？/m'; rejects "表題がある資料を拒否" "章の見出しが指定の順序と一致しない" check "$owner"
fresh; edit "$owner" 's/^# 業務の目的 — 誰のために何を守るか？/会議室の予約\n\n# 業務の目的 — 誰のために何を守るか？/m'; rejects "最初の問いより前の本文を拒否" "最初の章の前に本文がある" check "$owner"
fresh; edit "$owner" 's/^## 取り消す日$/## 本人だけが取り消す/m; s/、取り消す日//g'; rejects "制約と導出をまたぐ同じ名前を拒否" "同じ名前が状態不変条件の節にもある" check "$owner"
fresh; edit "$owner" 's/^### 取り消した（Cancelled）$/### 予約している（Done）/m'; rejects "英名を外すと同じになる状態の名前を拒否" "同じ名前が状態の節にもある" check "$owner"

fresh; edit "$owner" 's/^## 先後関係\n//m'; rejects "必須小見出しの欠けを拒否" "必須項目の見出しが指定と一致しない" check "$owner"
fresh; edit "$owner" 's/^### 同一性\n//m'; rejects "概念の小見出しの欠けを拒否" "必須項目の見出しが指定と一致しない" check "$owner"
fresh; edit "$owner" 's/^(### 定義\n\n)[^\n]+/$1<!-- 未記入 -->/m'; rejects "空の概念の定義を拒否" "「定義」の本文がない" check "$owner"
fresh; edit "$named" 's/^\*\*フレーム条件\*\*[^\n]+\n//m'; rejects "行為のフレーム条件の欠けを拒否" "必須項目の見出しが指定と一致しない" check "$named"
fresh; edit "$named" 's/^(\*\*事前条件\*\*)[^\n]+/$1/m'; rejects "行為の空の事前条件を拒否" "「事前条件」の本文がない" check "$named"
fresh; edit "$owner" 's/^(## 状態遷移図)$/\1 — 予約の状態/m'; accepts "固定の小見出しに説明を添えられる" check "$owner"
fresh; edit "$owner" 's/^(## 業務シナリオ1[^\n]*\n)/$1\n式：日時 = 日付 + 時刻\n/m'; rejects "シナリオ内の式による定義を拒否" "業務シナリオに値の定義がある" check "$owner"
fresh; edit "$owner" 's/^(## 業務シナリオ1[^\n]*\n)/$1\n列挙：状態 = 未成立 | 成立\n/m'; rejects "シナリオ内の列挙による定義を拒否" "業務シナリオに値の定義がある" check "$owner"
fresh; edit "$owner" 's/^(## 業務シナリオ1[^\n]*\n)/$1\n| 条件 | 答え |\n|---|---|\n| 成立 | 承認 |\n/m'; rejects "シナリオ内の決定表による定義を拒否" "業務シナリオに値の定義がある" check "$owner"

# 反例: 状態不変条件の番号
fresh; edit "$owner" 's/^## 状態不変条件2　本人だけが取り消す$/## 本人だけが取り消す/m'; rejects "番号の無い制約を拒否" "状態不変条件の見出しが" check "$owner"
fresh; edit "$owner" 's/^## 状態不変条件2　/## 状態不変条件1　/m'; rejects "状態不変条件の番号の重複を拒否" "状態不変条件の番号が" check "$owner"
fresh; edit "$owner" 's/^## 状態不変条件2　/## 状態不変条件001　/m'; rejects "桁の違う同じ状態不変条件の番号を拒否" "状態不変条件の番号が" check "$owner"
fresh; edit "$owner" 's/^## 状態不変条件2　/## 状態不変条件0　/m'; rejects "状態不変条件番号の 0 を拒否" "状態不変条件の番号が 0 である" check "$owner"
fresh; edit "$owner" 's/^## 状態不変条件2　/## 状態不変条件2 /m'; rejects "番号の後が半角空白の状態不変条件を拒否" "状態不変条件の見出しが" check "$owner"
fresh; edit "$owner" 's/^## 取り消す日$/## 状態不変条件9　取り消す日/m'; rejects "状態不変条件の節の外の状態不変条件の番号を拒否" "状態不変条件の章の外にある" check "$owner"
fresh; edit "$owner" 's/^## 状態不変条件3　/## 状態不変条件7　/m'; accepts "飛び番の状態不変条件の番号を通す" check "$owner"

# 反例: 名前付きの行い
fresh; edit "$named" 's/^## 受付を締め切る時刻になる$/## 受付を始める時刻になる/m'; rejects "同じ名前の行いを拒否" "同じ名前の行いが二つある" check "$named"
fresh; edit "$named" 's/^(どの決まりによるか：[^\n]*),?$/$1、故障した券/m'; rejects "未定義の決まりを指す行いを拒否" "行いが参照する決まりが前提、状態不変条件、状態、導出のどれにも無い: 故障した券" check "$named"
fresh; edit "$named" 's/^どの決まりによるか：[^\n]*$/どの決まりによるか：/m'; rejects "空の決まりの参照を拒否" "どの決まりによるかに空の名前がある" check "$named"
fresh; edit "$named" 's/^(# 行為と反応 — 何をきっかけに何が起きるか？\n)/$1\nどの決まりによるか：公演の受付時間\n/m'; rejects "行いの見出しの外の参照を拒否" "どの決まりによるかが行いの見出しの下に無い" check "$named"

# 反例: 判断の表
fresh; edit "$owner" 's/\| いつ \| 誰が \| 何をすると \| 何が起きる \| どの決まりによるか \|/| いつ | 誰が | 何をすると | 根拠 |/'; rejects "見出し行の違う表を拒否" "ではない表がある" check "$owner"
fresh; edit "$owner" 's/^(\| 予約している \| 利用者 \| 取り消す（取り消す人が本人、取り消しの時期が期限後） [^\n]*\n)/$1\n| いつ | 誰が | 何をすると | 何が起きる | どの決まりによるか |\n|---|---|---|---|---|\n| 取り消した | 利用者 | 取り消す | できない。何も変わらない | 本人だけが取り消す |\n\n/m'; rejects "二つ目の判断の表を拒否" "判断の表が二つ目である" check "$owner"
fresh; edit "$owner" 's/^# 時間に関する決まり — 時点や順序が結果をどう変えるか？\n\n[^\n]+/# 時間に関する決まり — 時点や順序が結果をどう変えるか？\n\n| いつ | 誰が | 何をすると | 何が起きる | どの決まりによるか |\n|---|---|---|---|---|\n| 取り消した | 利用者 | 取り消す | できない。何も変わらない | 本人だけが取り消す |/m'; rejects "節の外の判断の表を拒否" "節の外にある" check "$owner"
fresh; edit "$owner" 's/\| できない。何も変わらない \| 一部屋一日一件、部屋の空き \|/| 一部屋一日一件 |/'; rejects "列数の違う行を拒否" "列数が判断の表の見出しと一致しない" check "$owner"
fresh; edit "$owner" 's/^\| 予約している \| 利用者 \| 取り消す（取り消す人が本人ではない）/| 予約中 | 利用者 | 取り消す（取り消す人が本人ではない）/m'; rejects "「業務上の事実」の「状態」に無いいつを拒否" "いつの欄の名前が「業務上の事実」の「状態」に無い: 予約中" check "$owner"
fresh; edit "$owner" 's/^\| 予約が無い \|/| — |/m'; rejects "いつの欄の「—」を拒否" "いつの欄の名前が「業務上の事実」の「状態」に無い: —" check "$owner"
fresh; edit "$owner" 's/^\| 予約が無い \|/| いつでも |/m'; rejects "状態を持つ資料のいつでもを拒否" "状態を持つ資料のいつの欄が「いつでも」である" check "$owner"
fresh; edit "$owner" 's/\| できない。何も変わらない \| 本人だけが取り消す、取り消す人 \|/| できない。何も変わらない | 本人だけが取り消す、他人の予約 |/'; rejects "どの項目にも無い決まりを拒否" "どの決まりによるかの名前が前提、状態不変条件、状態、導出のどれにも無い: 他人の予約" check "$owner"
fresh; edit "$owner" 's/\| できない。何も変わらない \| 取り消しは利用日まで、取り消す日、取り消しの時期 \|/| できない。何も変わらない | 取り消す日 |/'; rejects "導出だけによるできない行を拒否" "できない行のどの決まりによるかに、状態不変条件、前提、状態の名前が無い" check "$owner"
fresh; edit "$owner" 's/\| できない。何も変わらない \| 本人だけが取り消す、取り消す人 \|/| できない。何も変わらない | — |/'; rejects "できない行の「—」を拒否" "できない行のどの決まりによるかが「—」である" check "$owner"
fresh; edit "$owner" 's/\| 本人だけが取り消す、取り消しは利用日まで、取り消す日 \|/| — |/'; accepts "できない行でない行の「—」を通す" check "$owner"
fresh; edit "$owner" 's/^## 取り消す日$/## 取り消す日、時刻/m'; rejects "「、」を含む項目の名前を拒否" "項目の名前が「、」を含む" check "$owner"

# 反例と正例: 決定表
fresh; edit "$owner" 's/取り消しの時期が期限後）/取り消しの時期が期限切れ）/'; rejects "列挙に無い答えを指す分かれ目を拒否" "決定表を持つ導出の答えの形ではない: 取り消しの時期が期限切れ" check "$owner"
fresh; edit "$user" 's/^\| 無い \| どれでも \| 予約の無い人 \|/| 無い | 予約をした利用者 | 予約の無い人 |/m'; rejects "決定表の網羅の欠けを拒否" "決定表に当てはまる行が無い組み合わせ: その会議室と入室する日の予約しているの予約=無い、入る利用者=予約をした利用者ではない" check "$user"
fresh; edit "$user" 's/^\| ある \| 予約をした利用者ではない \| 予約の無い人 \|/| どれでも | 予約をした利用者ではない | 予約の無い人 |/m'; rejects "決定表の重なる行を拒否" "決定表で二つ以上の行が当てはまる組み合わせ" check "$user"
fresh; edit "$user" 's/^\| 無い \| どれでも \| 予約の無い人 \|/| 無い | どれでも | 起こらない（予約した本人だけが入る） |/m'; accepts "起こらないを制約の名前で書いた行を通す" check "$user"
fresh; edit "$user" 's/^\| 無い \| どれでも \| 予約の無い人 \|/| 無い | どれでも | 起こらない（入室する日） |/m'; rejects "状態不変条件でも前提でもない起こらないを拒否" "起こらないの名前が状態不変条件にも前提にも無い: 入室する日" check "$user"
fresh; edit "$user" 's/^\| 無い \| どれでも \| 予約の無い人 \|/| 無い |  | 予約の無い人 |/m'; rejects "決定表の空の欄を拒否" "決定表に空の欄がある" check "$user"
fresh; edit "$owner" 's/^(## 取り消す人\n)/$1\n| 取り消す利用者 | 答え |\n|---|---|\n| どれでも | 本人 |\n/m'; rejects "導出の二つ目の決定表を拒否" "導出の一項目に決定表が二つある" check "$owner"

# 反例と正例: 式
formula='s/^(## 取り消す日\n\n[^\n]*\n)/$1\n## 取り消すまでの日数\n\n式：取り消すまでの日数 = 利用日 − 取り消す日\n\n単位：日\n\n丸め：丸めない（日付の差なので整数になる）\n/m'
fresh; edit "$owner" "$formula"; accepts "単位と丸めを添えた式を通す" check "$owner"
fresh; edit "$owner" "$formula"; edit "$owner" 's/^式：取り消すまでの日数 =/式：日数 =/m'; rejects "左辺が導出の名前でない式を拒否" "の形ではない" check "$owner"
fresh; edit "$owner" "$formula"; edit "$owner" 's/^単位：日\n//m'; rejects "単位の無い式を拒否" "「単位：」の行が無い" check "$owner"
fresh; edit "$owner" "$formula"; edit "$owner" 's/^丸め：[^\n]*\n//m'; rejects "丸めの無い式を拒否" "「丸め：」の行が無い" check "$owner"

# 反例と正例: 判断の表の網羅と分かれ目
fresh; edit "$owner" 's/^\| 取り消した \| 利用者 \| 取り消す \|[^\n]*\n//m'; rejects "状態と行いの組み合わせの欠けを拒否" "判断の表に無い組み合わせ: 取り消した × 利用者が取り消す" check "$owner"
fresh; edit "$owner" 's/取り消す（取り消す人が本人ではない）/取り消す/'; rejects "分かれ目の無い同じ組の行を拒否" "分かれ目が無い" check "$owner"
fresh; edit "$owner" 's/取り消す（取り消す人が本人ではない）/取り消す（他人が取り消す）/'; rejects "導出の答えでない分かれ目を拒否" "決定表を持つ導出の答えの形ではない: 他人が取り消す" check "$owner"
fresh; edit "$owner" 's/取り消す（取り消す人が本人ではない）/取り消す（取り消す人が本人ではない、取り消しの時期が期限後）/'; rejects "分かれ目の答えの組の欠けを拒否" "当てはまる行が無い分かれ目: 取り消す人=本人ではない、取り消しの時期=期限内" check "$owner"
fresh; edit "$owner" 's/取り消す（取り消す人が本人、取り消しの時期が期限後）/取り消す（取り消しの時期が期限後）/'; rejects "分かれ目の重なりを拒否" "二つ以上の行が当てはまる分かれ目" check "$owner"

# 反例と正例: 拒む理由の示し方と判定の前提
fresh; edit "$owner" 's/\| できない。何も変わらない \| 本人だけが取り消す、取り消す人 \|/| できない。何も変わらない | 本人だけが取り消す、取り消しは利用日まで |/'; rejects "示し方の無い複数の理由を拒否" "拒む理由の示し方が無い" check "$owner"
fresh; edit "$owner" 's/\| できない。何も変わらない \| 本人だけが取り消す、取り消す人 \|/| できない。何も変わらない | 本人だけが取り消す、取り消しは利用日まで |/; s/^(\| いつ \| 誰が)/拒む理由の示し方：欄の順で最初の一つ\n\n$1/m'; accepts "示し方を宣言した複数の理由を通す" check "$owner"
fresh; edit "$owner" 's/^(予約を取り消せるのは[^\n]*\n)/$1\n判定の前提：一部屋一日一件\n/m'; accepts "制約を指す判定の前提を通す" check "$owner"
fresh; edit "$owner" 's/^(予約を取り消せるのは[^\n]*\n)/$1\n判定の前提：取り消す日\n/m'; rejects "状態不変条件でも前提でもない判定の前提を拒否" "判定の前提の名前が状態不変条件にも前提にも無い: 取り消す日" check "$owner"
fresh; edit "$owner" 's/^(予約を取り消せるのは[^\n]*\n)/$1\n判定の前提：取り消しは利用日まで\n/m; s/^(取り消せる予約は[^\n]*\n)/$1\n判定の前提：本人だけが取り消す\n/m'; rejects "循環する判定の前提を拒否" "同じ状態不変条件へ戻る" check "$owner"

# 反例と正例: 列挙
fresh; edit "$owner" 's/^(## 状態\n)/$1\n列挙：予約の状態 = 予約が無い | 予約している | 取り消した\n/m'; accepts "業務上の事実の状態の列挙を通す" check "$owner"
fresh; edit "$user" 's/^\| ある \| 予約をした利用者ではない \| 予約の無い人 \|/| ある | 他人 | 予約の無い人 |/m'; rejects "列挙に無い条件の値を拒否" "列挙「入る利用者」に無い値: 他人" check "$user"
fresh; edit "$owner" 's/^\| 無い \| 空いている \|/| 無い | 空き |/m'; rejects "列挙に無い答えを拒否" "列挙「部屋の空き」に無い答え: 空き" check "$owner"
fresh; edit "$user" 's/^(列挙：入る利用者 = [^\n]*)$/$1 | 代理人/m'; rejects "書き忘れた列挙の値による網羅の欠けを拒否" "入る利用者=代理人" check "$user"
fresh; edit "$owner" 's/^(列挙：取り消しの時期 = [^\n]*)$/$1 | 当日/m'; rejects "列挙の値の分かれ目の欠けを拒否" "取り消しの時期=当日" check "$owner"
fresh; edit "$owner" 's/^列挙：取り消す人 = /列挙：部屋の空き = /m'; rejects "同じ名前の列挙を拒否" "同じ名前の列挙が二つある" check "$owner"
fresh; edit "$owner" 's/^(一部屋一日一件\n\n[^\n]*\n)/$1\n列挙：会議室 = 大 | 小\n/m; s/^(## 状態不変条件1　一部屋一日一件\n\n[^\n]*\n)/$1\n列挙：会議室 = 大 | 小\n/m'; rejects "制約の中の列挙を拒否" "列挙が導出の項目の中にも「業務上の事実」の「状態」にも無い" check "$owner"
fresh; edit "$owner" 's/^列挙：取り消す人 = 本人 \| 本人ではない/列挙：取り消す人 = 本人 | 本人/m'; rejects "重なる列挙の値を拒否" "列挙の値に空か重なりがある" check "$owner"

# 業務シナリオ
fresh; edit "$owner" 's/^(When: [^\n]*\n)/$1Then: 取り消される\nWhen: もう一度予約する\n/m'; rejects "二つの When を持つシナリオを拒否" "When が二つ以上ある" check "$owner"
fresh; edit "$owner" 's/業務シナリオ2　/業務シナリオ1　/'; rejects "シナリオ番号の重複を拒否" "業務シナリオの番号が" check "$owner"
fresh; edit "$owner" 's/業務シナリオ2　/業務シナリオ2 /'; rejects "番号の後が半角空白のシナリオを拒否" "業務シナリオの見出しが" check "$owner"
fresh; edit "$owner" 's/^## 取り消す日$/## 業務シナリオ9　取り消す日/m; s/、取り消す日//g'; rejects "章の外のシナリオ番号を拒否" "業務シナリオの章の外にある" check "$owner"
fresh; edit "$owner" 's/^# 業務シナリオ — どんな例で答えが分かるか？\n/# 業務シナリオ — どんな例で答えが分かるか？\n\n## 取り消しの例\n/m'; rejects "番号の無いシナリオ見出しを拒否" "の形ではない" check "$owner"
fresh; edit "$owner" 's/Rule: 本人だけが取り消す/Rule: 取り消す日/'; rejects "導出の名前を指す Rule を拒否" "状態不変条件、前提、状態、行為のいずれにも無い" check "$owner"
fresh; edit "$user" 's/Rule: 予約した本人だけが入る/Rule: 本人ではない/'; rejects "どの項目にも無い Rule を拒否" "状態不変条件、前提、状態、行為のいずれにも無い" check "$user"

fresh; edit "$owner" 's/業務シナリオ2　/業務シナリオ01　/'; rejects "桁の違う同じシナリオ番号を拒否" "業務シナリオの番号が" check "$owner"
fresh; edit "$owner" 's/業務シナリオ2　/業務シナリオ0　/'; rejects "シナリオ番号の 0 を拒否" "業務シナリオの番号が 0 である" check "$owner"
fresh; edit "$owner" 's/Rule: 本人だけが取り消す/Rule: 取り消す/'; accepts "拒否の根拠として行為を指せる" check "$owner"

# 反例: 資料の組
fresh; edit "$user" 's/^## 状態不変条件1　予約した本人だけが入る$/## 状態不変条件1　一部屋一日一件/m; s/予約した本人だけが入る/一部屋一日一件/g'; rejects "二つの資料が定義する同じ制約を拒否" "も状態不変条件として定義している" check-set "$owner" "$user"
fresh; edit "$user" 's/^## 入室する日$/## 予約している/m; s/入室する日/予約している/g'; rejects "ほかの資料の状態と同じ名前の導出を拒否" "も状態として定義している" check-set "$owner" "$user"

# 引数
python3 "$checker" check >/dev/null 2>&1; [ $? -eq 2 ] && pass "引数の無い呼び出しは exit 2" || fail "引数の無い呼び出しの終了code"
fresh; python3 "$checker" check "$owner" "$user" >/dev/null 2>&1; [ $? -eq 2 ] && pass "check に二本渡すと exit 2" || fail "check に二本渡したときの終了code"
python3 "$checker" check "$work/無い.md" >/dev/null 2>&1; [ $? -eq 2 ] && pass "読めない資料は exit 2" || fail "読めない資料の終了code"

printf '\nbusiness_knowledge.py: %d passed, %d failed\n' "$passed" "$failed"
[ "$failed" -eq 0 ]

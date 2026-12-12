# BDD Discovery and Formulation

業務で守りたい結果を問い、合意した内容を具体例（BDD）で確かめられる形にする、Claude Code と Codex 向けのパッケージです。発見は `discover`、定式化は書きたい資料に対応する五つの入口から始められます。

## 六つの入口

| 入口 | 独立して頼める仕事 | 答えが得られること |
| --- | --- | --- |
| `discover` | 自然な問答で問題を掘り下げ、設計案を具体例と反例で確かめる | 誰が何に困り、何を守る必要があるか。どの条件で案が変わるか |
| `write-business-knowledge` | 業務の決まりを資料にする | 用語、制約、状態、判断、計算にどんな決まりがあるか |
| `write-business-collaboration` | 複数の業務が協力する約束を資料にする | どの業務が何を担い、何を受け渡し、どこで結果を確かめるか |
| `write-use-case` | 利用者が目的を達成する場面を資料にする | 誰が何を行い、どんな結果を見れば達成できたと分かるか |
| `write-persistence` | 保存する事実と整合性を資料にする | 後も確かめる必要がある事実は何か。何を一緒に成立させるか |
| `write-query-model` | 読み取りで答える問いとその根拠を資料にする | 何が分かる必要があり、どんな事実からその答えを得られるか |

## 発見と定式化

発見では、困った具体例と条件を一つ変えた反例から、守るべき結果を確かめます。設計案は、その結果を満たすか、案を変える条件は何かで比べます。DDD などの手法や書籍は、問題を理解するために必要な箇所を参考にできます。

定式化には、会話、既存の要件、合意済みの資料など、判断の根拠をそのまま渡せます。入口はそれぞれ単独で使え、順序と中間形式は自由です。資料は型ごとの固定見出しを使い、該当する内容がない箇所と結論が未決の箇所を区別して明示します。保存先と利用側の検査への組み込みは利用側が決めます。業務知識は冒頭で目的を示し、制約に守る結果の番号を付けます。業務知識の定式化では、同梱の検査で保存した資料の構造を確認します。答えが確定したモデルの反例も、業務の場面として業務知識に記録できます。

## 決まりの持ち主

決まりは、その意味や成否を決める当事者の資料が一か所で定義します。たとえば、取消期限は予約の業務知識が定義し、予約と空き枠管理の受け渡しは業務連携に書きます。利用場面、保存、読み取りで同じ決まりが必要なら、その定義を参照します。

資料を組み合わせると、業務で約束した結果を利用者が確かめられない、引き渡すはずの事実が次の業務に届かない、読み取りの答えを出すための事実が残らない、といったずれが見つかります。ずれを見つけたら、例と影響を添えて、定義や設計の持ち主に戻します。

## LINE予約の受入例

各行は、依頼文と手元の事実だけを渡して試せます。未提示の決まりには、答えによって結果が変わる条件を明示します。

| 単独の依頼 | 期待する結果 |
| --- | --- |
| `discover` で「来店できない人が LINE から予約を取り消せるようにしたい」と相談する | 店と客が困る場面を聞き、締切ちょうどなど結果が分かれる例で設計案を確かめる |
| `write-business-knowledge` で「締切時刻より前だけ、予約した本人が取り消せる」という合意を資料にする | 期限前の本人は成立し、締切ちょうどと他人は拒否される。空いた枠の再公開時期は未決と分かる |
| `write-business-collaboration` で「取消成立後、空き枠管理がその枠を再公開できる」という合意を資料にする | 予約が渡す取消の事実と、空き枠管理が引き受ける再公開の判断が分かる |
| `write-use-case` で「客が LINE で取消の成否を確認する」場面を資料にする | 客の操作と、成立した場合・締切を過ぎて拒否された場合に客が見て分かる結果が対応する |
| `write-persistence` で「取り消した事実と取消日時を後から確認したい」という合意を資料にする | 成立後に残す事実と一緒に成立させる条件が分かる |
| `write-query-model` で「予約詳細から、取り消されたかと取消日時を知りたい」という合意を資料にする | 取消済みと未取消で返す値が例になり、答えに必要な事実が分かる |

組み合わせの例では、予約詳細に取消日時を出す約束があり、保存の資料には取消済みかどうかしか残らないとします。読み取りを具体例で確かめると、取消日時の根拠が欠けていると分かります。日時を残す必要を保存の持ち主に戻します。また、利用場面が締切ちょうどでも取消成功としていれば、予約の業務知識に照らして成否を確認できます。

## インストールと更新

配布対象は `bdd-discovery-and-formulation@bdd-discovery-and-formulation` です。

| 環境 | 初回 | 更新 |
| --- | --- | --- |
| Codex | `codex plugin marketplace add nakamori-naoya/bdd-discovery-and-formulation-plugins` → `codex plugin add bdd-discovery-and-formulation@bdd-discovery-and-formulation` | `codex plugin marketplace upgrade bdd-discovery-and-formulation` → `codex plugin add bdd-discovery-and-formulation@bdd-discovery-and-formulation` |
| Claude Code | `claude plugin marketplace add nakamori-naoya/bdd-discovery-and-formulation-plugins` → `claude plugin install bdd-discovery-and-formulation@bdd-discovery-and-formulation` | `claude plugin marketplace update bdd-discovery-and-formulation` → `claude plugin update bdd-discovery-and-formulation@bdd-discovery-and-formulation` |

初回は marketplace を追加してパッケージを導入します。更新時は marketplace の取得とパッケージの更新を順に行い、新しい会話で確認します。

## リポジトリの検証

配布設定と同梱の検査スクリプトは、[検証手順](VALIDATION.md) に従って確認できます。

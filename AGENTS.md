> 共通の規約は /Users/naoya-nakamoriq/Documents/Github/harness-pluginsv2/AGENTS.md にある。ここには、この repository だけの規則を置く。

# bdd-discovery-and-formulation

この repository は、BDD を含む業務の資料を作って深める skill を配布する。インストール対象は package `bdd-discovery-and-formulation` 一つで、公開入口は資料の種類ごとに一つずつ、`write-business-knowledge`（業務知識、business-knowledge）、`model-command-data`（コマンドデータモデル、command-data-model）、`model-query-data`（クエリデータモデル、query-data-model）、`map-user-journey`（ユーザー目的達成BDD、user-journey-bdd）の四つである。データモデルは CQRS の考えで書き込みと読み取りの二つに分け、コマンドデータモデルは作成・更新・削除で残す事実を、クエリデータモデルはその事実から、業務知識の計算とユーザー目的達成の場面で見るものが実現できるかを書く。作ることと深めることは同じ入口で行い、深さはどの論点を立てるかで決める。内部 skill は置かない。

- 資料の節構成、記法、検査が読む目印は、その資料を書く入口の `assets/templates/<型>.md` が持ち、判断の違いを見せる見本は `assets/examples/` が持つ。入口は、テンプレートに従って資料を自分で書いて保存する。
- どの入口も、ほかの plugin とその skill の名前を書かず、ほかの plugin を呼ぶことを前提にしない。答えで結論が変わる論点は、利用者に直接問わず、論点、具体の場面、選択肢、推奨と理由を未決として返して止まる。対話でも、対話の無いワークフローの中でも、同じ形で終わるためである。
- 業務知識の制約には守る結果の番号（`INV-01`）を付け、一度付けた番号は振り直さない。下流の資料、モデル、テストがこの番号で同じ結果を指す。
- 業務知識の一つの事実をどの節（前提、制約、状況、計算、行動・出来事と判断）に書くか、業務をまたぐ決まりと名前の持ち主は、`write-business-knowledge` の `references/judgment.md` が一か所で持つ。
- User Journey は、1 人の主たるユーザーの 1 つの目的について、開始から観測可能な完了までに複数の場面が状態を受け渡す場合だけ扱う。
- 誰が起こすかは、業務知識の「行動・出来事と判断」に書く。業務知識は読み取りを書かない。事実から業務の値を導くことは計算として書く。境界の判断は `write-business-knowledge` が持つ。
- テーブルを定義するのは、そのテーブルへ書く業務のコマンドデータモデル一本だけである。ほかの資料は参照の表とリンクで指す。
- 物理設計、対象 RDB の製品と版、index、分離レベル、速さ、キャッシュ、投影、運用は、この repository の責務外とする。

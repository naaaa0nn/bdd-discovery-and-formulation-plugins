#!/usr/bin/env python3
"""コマンドデータモデルの資料（command-data-model）が、イミュータブルデータモデルの型とテーブルの持ち主の決まりに構造上合うかを検査する。

基準資料: この入口の references/immutable-data-model.md が定める任意の基底イベント規約と
  テーブルの持ち主の決まり。技術処理でどの出来事が要るかは意味評価に残す。
  記法はこの入口の assets/templates/command-data-model.md の「検査が読む目印」。見出しの文言は読まない。
入力: check は、引数に並べたコマンドデータモデルのパス。最初の一本が判定する資料（保存した資料）で、残りは重複の照合に読むだけである。
  check-set は、明示されたコマンドデータモデルのパス。それぞれを順に判定する資料にし、残りを照合の相手にして同じ判定をする。
  参照の表の持ち主のリンクは、判定する資料のディレクトリから解決して読む。
正規化: コードブロックの外で見出し行が「系列 | 性質 | 論理テーブル | 保存表現 | 根拠」の表を分類として、
  見出し行が「参照するテーブル | 読む列 | 持ち主の資料」の表を参照として、見出し行が「列 | 型 | キー | 意味」の表を、
  直前の「### `<テーブル名>`」の見出し（定義）のテーブルの列として、見出し行が「関係元 | 関係先 | 多重度 | 意味」の表を関係として読む。
  参照したテーブルの列は、参照の表の読む列とする。backtick は外して比べる。図（.drawio.svg）の中身は読まない。
合格述語: 分類の表が資料に一つだけあり、参照の表と関係の表は無いか一つだけある。Mermaid のブロックを置かず、資料の中の画像の参照先はファイルとして実在する。
  分類と定義の見出しが同じテーブルの集合で、分類は一度ずつ。分類したテーブルは、定義の見出しの下に列の表を一つだけ持つ。列の表は定義の見出しの下にだけある。
  参照したテーブルは定義の見出しを持たない。関係の表のテーブルは、分類か、読む列が「未定」でない参照にある。系列・性質・保存表現が許可値で、根拠が空でない。
  性質は 業務 か 技術 で、リソース系はイベント列を選ばない。イベント系の保存表現はイベント列とする。
  資料が `<!-- 保存規約: 基底イベント -->` を宣言したときだけ、イベント系の名前が _events で終わることと、次の基底イベント規約を検査する。
  業務の基底イベント（_base_events）と技術イベントは occurred_at の列を持つ。業務の詳細イベントは occurred_at の列を持たない。業務の基底イベントは version の列を持ち、関係の表で
  リソース系・業務のテーブルと結ばれる。業務の詳細イベントがあれば基底イベントもある。
  参照したテーブルは、持ち主の資料があれば、持ち主がそのテーブルを分類し、読む列が持ち主の列の表に含まれる。
  持ち主の資料が無いことは、どちらのモードでも未確認として報告し、合否に数えない。持ち主の資料の欄が「範囲の外: [持ち主の資料の名前](パスかURL)」の参照は、
  置かれない持ち主の宣言なので照合せず、未確認にも数えない。テーブル名が「未定」なら読む列も「未定」である。
  持ち主の資料があるのに「未定」が残っていれば違反である。判定する資料が分類したテーブルを、残りの引数の資料が分類していない。
  基底イベント規約を宣言した資料では、同じ基底イベントに結ばれた業務リソースと詳細イベントに、キーでない同名の列があれば警告を出す。
  残りの引数の資料そのものの違反は判定しない。
  分類表で性質「業務」のテーブルがあれば対応の表は一つ、全テーブルが技術なら任意。
  対応の表を置いた場合、その見出し行が「業務知識のBDD | この資料のBDD」で、各行の左は 業務シナリオ<正整数> または BDD-<3桁以上の数字>。
  業務シナリオは先頭のゼロを除いた番号で、BDD は識別子で重複を調べる。右は BDD-<番号> を「、」で区切ったもの・対象外・クエリデータモデル
  のどれかで、右に書いた BDD はこの資料の「### [BDD-<番号>]」の見出しにある。
  いずれも宣言（表の値、テーブルと列の名前）から一意に決まることだけを見る。列の名前の語尾（_at など）から、
  その列が時点かどうかは判定しない。列の型は製品の型を物理設計が決めるので、判定しない。
失敗時の診断: {"path", "detail", "howto"} のJSONを1行ずつ標準出力へ。未確認は {"unverified", "detail"}、警告は {"warning", "detail", "howto"} で出し、最後に
  {"status", "subject", "problems", "unverified"} を一行出す。違反があれば終了code 1、未確認だけなら 0。引数が無いかファイルを読めなければ {"error"} と終了code 2。
正例: repository の scripts/fixtures/command-data-model/ の valid.md と、それを持ち主として参照する reader.md。
反例: scripts/test-immutable-model.sh の、旧列名、性質が派生のテーブル、未分類のテーブル、_events で終わらないイベント表、
  occurred_at の無い技術イベント、occurred_at を持つ詳細イベント、version の無い基底イベント、
  リソースと結ばれていない基底イベント、持ち主の資料があるのに残った未定、未定の参照を載せた関係の表、列の表の無いテーブル、
  定義の見出しの外の列の表、分類の表が無いか二つある資料、持ち主の列の表に無い読む列、残りの引数の資料も同じテーブルを分類する組、
  許されない対応の欄、先頭のゼロの個数だけが違う業務シナリオの重複、この資料に無い BDD を指す対応、Mermaid のブロック、実在しない図の参照。
境界例: 見出しに結論を入れた資料や、見出しの名前を変えた資料は通る。持ち主の資料がまだ無い参照は未確認として通る。状態・完了日時・削除フラグ・条件付きNULLを含むだけでは拒まない。
  名前が _at で終わる列（詳細イベントの cancelled_at、基底イベントの recorded_at など）も、名前だけでは拒まない。
意味評価として残す範囲: 列が事実か業務が与えた値か後から導けない技術上の判断か加工した情報か、発生時点と記録時点の区別が復元に十分か、
  status と current_version が必要か、持つなら本当に状態とバージョンを表すか、保存の単位と保存表現の選択、どの業務がテーブルを書くべきか、
  技術処理にどの出来事が要るか、図の中身が列の表と関係の表に食い違わないか、資料間の意味の整合。対応の表で指した
  業務知識側の番号が実在するか、業務シナリオと BDD の識別子が同じ場面を指すかは、この検査では照合しない。
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path


REQUIRED_HEADERS = ["系列", "性質", "論理テーブル", "保存表現", "根拠"]
REFERENCE_HEADERS = ["参照するテーブル", "読む列", "持ち主の資料"]
ALLOWED_SERIES = {"リソース系", "イベント系"}
ALLOWED_NATURES = {"業務", "技術"}
ALLOWED_SOURCES = {"現在状態", "有効期間履歴", "イベント列", "派生"}
TABLE_HEADING = re.compile(r"^###\s+`([^`|]+)`")
TABLE_CELL = re.compile(r"^`([^`|]+)`$")
COLUMN_LIST = re.compile(r"^`[^`]+`(?:\s*、\s*`[^`]+`)*$")
LINK = re.compile(r"^\[[^\]]*\]\(([^)\s]+)\)$")
OUTSIDE = re.compile(r"^範囲の外:\s*\[[^\]]*\]\(([^)\s]+)\)$")
OCCURRED_AT = "occurred_at"
PENDING = "未定"
COLUMN_HEADERS = ["列", "型", "キー", "意味"]
KEYS = re.compile(r"^(?:(?:PK|FK|UK)(?:\s*、\s*(?:PK|FK|UK))*)?$")
RELATION_HEADERS = ["関係元", "関係先", "多重度", "意味"]
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")


@dataclass
class Problem:
    path: str
    detail: str
    howto: str

    def emit(self) -> str:
        return json.dumps(self.__dict__, ensure_ascii=False)


@dataclass
class Model:
    classification: dict[str, dict[str, str]] = field(default_factory=dict)
    references: dict[str, tuple[list[str], str]] = field(default_factory=dict)
    columns: dict[str, list[dict]] = field(default_factory=dict)
    relations: list[tuple[str, str]] = field(default_factory=list)
    headings: list[str] = field(default_factory=list)


def split_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def prose_lines(lines: list[str]) -> list[tuple[int, str]]:
    """コードブロックの外の行を (行番号, 行) で返す。"""
    result: list[tuple[int, str]] = []
    in_code = False
    for number, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if not in_code:
            result.append((number, line))
    return result


def table_rows(prose: list[tuple[int, str]], headers: list[str]) -> list[list[tuple[int, list[str]]]]:
    """見出し行が headers の表を探し、表ごとに (行番号, セル) の列を返す。"""
    tables: list[list[tuple[int, list[str]]]] = []
    starts = [i for i, (_, line) in enumerate(prose) if line.lstrip().startswith("|") and split_cells(line) == headers]
    for start in starts:
        rows: list[tuple[int, list[str]]] = []
        for number, line in prose[start + 2:]:
            if not line.lstrip().startswith("|"):
                break
            rows.append((number, split_cells(line)))
        tables.append(rows)
    return tables


def parse_classification(label: str, prose: list[tuple[int, str]], problems: list[Problem]) -> dict[str, dict[str, str]]:
    tables = table_rows(prose, REQUIRED_HEADERS)
    if len(tables) != 1:
        problems.append(Problem(f"{label}.classification", f"見出し行が『| {' | '.join(REQUIRED_HEADERS)} |』の分類表が{len(tables)}個ある", "分類表を資料に一つだけ置く"))
        return {}
    rows: dict[str, dict[str, str]] = {}
    for line_number, cells in tables[0]:
        if len(cells) != len(REQUIRED_HEADERS):
            problems.append(Problem(f"{label}.classification.line[{line_number + 1}]", "列数が分類表headerと一致しない", "各行を5列にする"))
            continue
        row = dict(zip(REQUIRED_HEADERS, cells))
        match = TABLE_CELL.fullmatch(row["論理テーブル"])
        if not match:
            problems.append(Problem(f"{label}.classification.line[{line_number + 1}].論理テーブル", "単一のテーブル名をbacktickで囲んでいない", "1行に1テーブルを書く"))
            continue
        name = match.group(1)
        if name in rows:
            problems.append(Problem(f"{label}.classification.{name}", "分類が重複している", "各テーブルを一度だけ分類する"))
            continue
        rows[name] = row
    return rows


def parse_references(label: str, prose: list[tuple[int, str]], problems: list[Problem]) -> dict[str, tuple[list[str], str]]:
    tables = table_rows(prose, REFERENCE_HEADERS)
    if len(tables) > 1:
        problems.append(Problem(f"{label}.references", f"見出し行が『| {' | '.join(REFERENCE_HEADERS)} |』の参照の表が{len(tables)}個ある", "参照の表は資料に一つだけ置く"))
    references: dict[str, tuple[list[str], str]] = {}
    for line_number, cells in (tables[0] if tables else []):
        where = f"{label}.references.line[{line_number + 1}]"
        if len(cells) != len(REFERENCE_HEADERS):
            problems.append(Problem(where, "列数が参照の表の見出しと一致しない", "各行を3列にする"))
            continue
        table, columns, owner = cells
        pending_table = table.strip("`") == PENDING
        match = TABLE_CELL.fullmatch(table)
        if not (match or pending_table) or not (COLUMN_LIST.fullmatch(columns) or columns == PENDING) or not (LINK.fullmatch(owner) or OUTSIDE.fullmatch(owner)):
            problems.append(Problem(where, "参照の行が、backtick のテーブル名か「未定」、backtick の列名を「、」で区切った並びか「未定」、持ち主の資料への相対 Markdown リンクか「範囲の外: [持ち主の資料の名前](パスかURL)」になっていない", "参照するテーブル、読む列、持ち主の資料をこの形で書く"))
            continue
        if pending_table and columns != PENDING:
            problems.append(Problem(where, f"テーブル名が「{PENDING}」なのに読む列が書かれている", f"持ち主が決めるテーブル名が分からないなら、読む列も「{PENDING}」にする"))
            continue
        name = f"{PENDING}@line{line_number + 1}" if pending_table else match.group(1)
        if name in references:
            problems.append(Problem(where, "同じテーブルの参照が二行ある", "一つのテーブルは一行で参照する"))
            continue
        link = LINK.fullmatch(owner)
        references[name] = ([PENDING] if columns == PENDING else re.findall(r"`([^`]+)`", columns), link.group(1) if link else "")
    return references


def parse_columns(label: str, prose: list[tuple[int, str]], problems: list[Problem]) -> dict[str, list[dict]]:
    """見出し行が COLUMN_HEADERS の表を、直前の ### `テーブル名` の見出しのテーブルの列として読む。"""
    columns: dict[str, list[dict]] = {}
    owner: str | None = None
    for index, (number, line) in enumerate(prose):
        if re.match(r"^#{1,3}\s", line):
            heading = TABLE_HEADING.match(line)
            owner = heading.group(1) if heading else None
            continue
        if not (line.lstrip().startswith("|") and split_cells(line) == COLUMN_HEADERS):
            continue
        where = f"{label}.columns.line[{number + 1}]"
        if owner is None:
            problems.append(Problem(where, "列の表がテーブルの定義の見出しの下に無い", "列の表は、そのテーブルの ### `名前` の見出しの下に置く"))
            continue
        if owner in columns:
            problems.append(Problem(f"{label}.columns.{owner}", "一つのテーブルに列の表が二つある", "テーブルの全列を一つの列の表に書く"))
            continue
        rows: list[dict] = []
        for row_number, row_line in prose[index + 2:]:
            if not row_line.lstrip().startswith("|"):
                break
            row = split_cells(row_line)
            name = TABLE_CELL.fullmatch(row[0]) if len(row) == len(COLUMN_HEADERS) else None
            if not name or not row[1] or not KEYS.fullmatch(row[2]):
                problems.append(Problem(f"{label}.columns.line[{row_number + 1}]", "列の行が、backtick の列名、型、空か PK・FK・UK を「、」で区切ったキー、意味の4列になっていない", "列の表の行をこの形で書く"))
                continue
            if any(r["name"] == name.group(1) for r in rows):
                problems.append(Problem(f"{label}.columns.{owner}.{name.group(1)}", "同じ列が二行ある", "一つの列は一行で書く"))
                continue
            rows.append({"name": name.group(1), "type": row[1], "key": bool(row[2]), "comment": row[3]})
        columns[owner] = rows
    return columns


def parse_relations(label: str, prose: list[tuple[int, str]], problems: list[Problem]) -> list[tuple[str, str]]:
    tables = table_rows(prose, RELATION_HEADERS)
    if len(tables) > 1:
        problems.append(Problem(f"{label}.relations", f"見出し行が『| {' | '.join(RELATION_HEADERS)} |』の関係の表が{len(tables)}個ある", "関係の表は資料に一つだけ置く"))
    relations: list[tuple[str, str]] = []
    for line_number, cells in (tables[0] if tables else []):
        left = TABLE_CELL.fullmatch(cells[0]) if len(cells) == len(RELATION_HEADERS) else None
        right = TABLE_CELL.fullmatch(cells[1]) if left else None
        if not left or not right or not cells[2]:
            problems.append(Problem(f"{label}.relations.line[{line_number + 1}]", "関係の行が、backtick の関係元と関係先のテーブル名、多重度、意味の4列になっていない", "関係の表の行をこの形で書く"))
            continue
        relations.append((left.group(1), right.group(1)))
    return relations


def check_figures(label: str, path: Path, lines: list[str], problems: list[Problem]) -> None:
    """Mermaid のブロックを置かず、資料の中の画像の参照先がファイルとして実在するかを見る。"""
    for number, line in enumerate(lines):
        if line.strip().startswith("```mermaid"):
            problems.append(Problem(f"{label}.line[{number + 1}]", "Mermaid のブロックがある", "図は draw.io の .drawio.svg にして資料の隣の .assets/ に置き、テーブル・列・関係は表に書く"))
    prose = [line for _, line in prose_lines(lines)]
    for target in (t for line in prose for t in IMAGE.findall(line)):
        if "://" in target or target.startswith("#"):
            continue
        if not (path.parent / target).is_file():
            problems.append(Problem(f"{label}.figure.{target}", "図の参照先のファイルが無い", "書き出した .drawio.svg を参照したパスに置く"))


def read_model(label: str, markdown: str, problems: list[Problem]) -> Model:
    lines = markdown.splitlines()
    prose = prose_lines(lines)
    model = Model()
    model.classification = parse_classification(label, prose, problems)
    model.references = parse_references(label, prose, problems)
    model.columns = parse_columns(label, prose, problems)
    model.relations = parse_relations(label, prose, problems)
    model.headings = [m.group(1) for m in (TABLE_HEADING.match(line) for _, line in prose) if m]
    return model


def columns_of(model: Model, name: str) -> list[str]:
    """分類したテーブルは列の表の列、参照したテーブルは読む列を返す。"""
    if name in model.references:
        return model.references[name][0]
    return [a["name"] for a in model.columns.get(name, [])]


def check_model(label: str, model: Model, problems: list[Problem], *, base_events: bool) -> None:
    classification = model.classification
    classified, referenced = set(classification), set(model.references)
    defined, listed = set(model.headings), {n for n, rows in model.columns.items() if rows}
    for name in sorted(classified & referenced):
        problems.append(Problem(f"{label}.references.{name}", "同じテーブルを分類と参照の両方に載せている", "書くテーブルは分類に、ほかの資料が書くテーブルは参照にだけ載せる"))
    for name in sorted(defined - classified - referenced):
        problems.append(Problem(f"{label}.classification.{name}", "定義したテーブルが分類表にも参照の表にも無い", "書くテーブルは分類に、ほかの資料が書くテーブルは参照に載せる"))
    for name in sorted(classified - defined):
        problems.append(Problem(f"{label}.definitions.{name}", "分類したテーブルの ### `名前` の見出しが無い", "何を一つの行にまとめるかを書く節を置く"))
    for name in sorted((classified & defined) - listed):
        problems.append(Problem(f"{label}.columns.{name}", "分類したテーブルに列の表が無い", f"定義の見出しの下に、見出し行が『| {' | '.join(COLUMN_HEADERS)} |』の表で全列を書く"))
    for name in sorted(referenced & defined):
        problems.append(Problem(f"{label}.definitions.{name}", "参照したテーブルに ### `名前` の定義の見出しがある", "定義は持ち主の資料にだけ置く"))
    pending = {n for n, (read, _) in model.references.items() if read == [PENDING]}
    for name in sorted({n for pair in model.relations for n in pair}):
        if name in pending:
            problems.append(Problem(f"{label}.relations.{name}", f"読む列が「{PENDING}」の参照を関係の表に載せている", "持ち主の資料ができるまで、そのテーブルは関係の表にも図にもBDDの行にも載せない"))
        elif name not in classified and name not in referenced:
            problems.append(Problem(f"{label}.relations.{name}", "関係の表のテーブルが分類表にも参照の表にも無い", "関係の表には、分類か参照に載せたテーブルだけを書く"))

    related: dict[str, set[str]] = {}
    for left, right in model.relations:
        related.setdefault(left, set()).add(right)
        related.setdefault(right, set()).add(left)

    for name in sorted(classified & listed):
        row = classification[name]
        prefix = f"{label}.{name}"
        if row["系列"] not in ALLOWED_SERIES:
            problems.append(Problem(f"{prefix}.系列", f"許可値ではない: {row['系列']}", "リソース系またはイベント系にする"))
        if row["性質"] not in ALLOWED_NATURES:
            problems.append(Problem(f"{prefix}.性質", f"許可値ではない: {row['性質']}", "業務か技術にする"))
        if row["保存表現"] not in ALLOWED_SOURCES:
            problems.append(Problem(f"{prefix}.保存表現", f"許可値ではない: {row['保存表現']}", "分類表の「保存表現」列を現在状態・有効期間履歴・イベント列・派生のいずれかにする"))
        if not row["根拠"] or row["根拠"] in {"-", "なし"}:
            problems.append(Problem(f"{prefix}.根拠", "分類表の根拠の欄が空か「-」「なし」である", "対応する業務知識または技術要件の参照を記載する"))
        if row["系列"] == "リソース系" and row["保存表現"] == "イベント列":
            problems.append(Problem(f"{prefix}.保存表現", "リソース系の論理テーブルに対し、分類表の「保存表現」列でイベント列を選択している", "「保存表現」列を現在状態・有効期間履歴・派生のいずれかにする"))
        if row["系列"] != "イベント系":
            continue
        if row["保存表現"] != "イベント列":
            problems.append(Problem(f"{prefix}.保存表現", "イベント系の論理テーブルで「保存表現」列がイベント列ではない", "「保存表現」列をイベント列にする"))
        if not base_events:
            continue
        column_names = columns_of(model, name)
        is_business_base = row["系列"] == "イベント系" and row["性質"] == "業務" and name.endswith("_base_events")
        if is_business_base:
            if "version" not in column_names:
                problems.append(Problem(f"{prefix}.version", "基底イベントに適用後のバージョン version が無い", "基底イベントに、そのイベントを適用した後のバージョンを version として置く"))
            resources = sorted(r for r in related.get(name, set()) if classification.get(r, {}).get("系列") == "リソース系" and classification.get(r, {}).get("性質") == "業務")
            if not resources:
                problems.append(Problem(f"{prefix}.resource", "基底イベントが関係の行でリソース系・業務のテーブルと結ばれていない", "関係の表に、関係元をリソース、関係先を <対象>_base_events とする行を置く"))
        if not name.endswith("_events"):
            problems.append(Problem(f"{prefix}.name", "イベント系のテーブル名が過去分詞の_eventsで終わらない", "<対象>_base_events、<対象>_<過去分詞>_events、<処理>_<過去分詞>_eventsのどれかにする"))
            continue
        occurred = [a for a in model.columns.get(name, []) if a["name"] == OCCURRED_AT]
        if row["性質"] == "業務" and not name.endswith("_base_events"):
            if occurred:
                problems.append(Problem(f"{prefix}.時刻", f"詳細イベントが {OCCURRED_AT} の列を持つ", f"出来事の時点は基底イベントの {OCCURRED_AT} にだけ置く"))
            continue
        if not occurred:
            problems.append(Problem(f"{prefix}.{OCCURRED_AT}", f"{OCCURRED_AT} の列が無い", f"出来事が起きた時点を {OCCURRED_AT} として置く"))

    business_details = [n for n, r in classification.items() if r["系列"] == "イベント系" and r["性質"] == "業務" and n.endswith("_events") and not n.endswith("_base_events")]
    business_bases = [n for n, r in classification.items() if r["系列"] == "イベント系" and r["性質"] == "業務" and n.endswith("_base_events")]
    if base_events and business_details and not business_bases:
        problems.append(Problem(f"{label}.base_events", f"詳細イベント {business_details} に対応する基底イベントが無い", "<対象>_base_events を置き、詳細イベントの主キーを基底イベントの識別子にする"))


MAPPING_HEADERS = ["業務知識のBDD", "この資料のBDD"]
BDD_ID = re.compile(r"^BDD-\d{3,}$")
BUSINESS_SCENARIO = re.compile(r"業務シナリオ0*([1-9][0-9]*)")
BDD_LIST = re.compile(r"^BDD-\d{3,}(?:\s*、\s*BDD-\d{3,})*$")
OWN_BDD = re.compile(r"^###\s+\[(BDD-\d{3,})\]\s+\S")


def find_copies(model: Model) -> list[dict]:
    """リソースとその詳細イベントの両方にある、キーでない同じ名前の列を警告として返す。"""
    classification = model.classification
    related: dict[str, set[str]] = {}
    for left, right in model.relations:
        related.setdefault(left, set()).add(right)
        related.setdefault(right, set()).add(left)
    warnings: list[dict] = []
    for base in sorted(n for n, r in classification.items() if r["系列"] == "イベント系" and r["性質"] == "業務" and n.endswith("_base_events")):
        resources = [r for r in related.get(base, set()) if classification.get(r, {}).get("系列") == "リソース系"]
        details = [d for d in related.get(base, set()) if d != base and d.endswith("_events") and classification.get(d, {}).get("性質") == "業務"]
        for resource in resources:
            names = {a["name"] for a in model.columns.get(resource, []) if not a["key"]}
            for detail in details:
                for column in sorted(names & {a["name"] for a in model.columns.get(detail, []) if not a["key"]}):
                    warnings.append({"warning": f"{resource}.{column}", "detail": f"同じ名前の列がリソースと詳細イベント {detail} の両方にある", "howto": "今の業務知識の行いに要る写しかを読み直す。先回りした写しなら片方だけにする"})
    return warnings


def check_mapping(label: str, prose: list[tuple[int, str]], words: set[str], problems: list[Problem]) -> None:
    """業務知識のBDDとの対応の表があれば、欄の形と、指したこの資料のBDDが実在するかを見る。"""
    starts = [i for i, (_, line) in enumerate(prose) if line.lstrip().startswith("|") and [c.strip() for c in line.strip().strip("|").split("|")] == MAPPING_HEADERS]
    if not starts:
        return
    if len(starts) != 1:
        problems.append(Problem(f"{label}.mapping", f"見出し行が『| {' | '.join(MAPPING_HEADERS)} |』の対応の表が{len(starts)}個ある", "業務知識のBDDとの対応の表は置くなら一つだけにする"))
        return
    own = {m.group(1) for m in (OWN_BDD.match(line) for _, line in prose) if m}
    seen: set[str] = set()
    for number, line in prose[starts[0] + 2:]:
        if not line.lstrip().startswith("|"):
            break
        row = [c.strip() for c in line.strip().strip("|").split("|")]
        where = f"{label}.mapping.line[{number + 1}]"
        if len(row) != 2:
            problems.append(Problem(where, "対応の行が2列になっていない", "業務知識の参照と、この資料のBDDの欄を置く"))
            continue
        scenario = BUSINESS_SCENARIO.fullmatch(row[0])
        if scenario is None and not BDD_ID.fullmatch(row[0]):
            problems.append(Problem(where, "対応の行の業務知識の参照が許された形ではない", "業務シナリオ<正整数> か BDD-<3桁以上の数字> を書く"))
            continue
        source = f"業務シナリオ{scenario.group(1)}" if scenario else row[0]
        if source in seen:
            problems.append(Problem(where, f"業務知識の {source} が二行ある", "同じ参照は一行だけに置く"))
        seen.add(source)
        if row[1] in words:
            continue
        if not BDD_LIST.fullmatch(row[1]):
            problems.append(Problem(where, f"この資料のBDDの欄が許された形ではない: {row[1]}", f"BDD-<番号> を「、」で区切ったものか、{'・'.join(sorted(words))} のどれかにする。理由は表の後の本文に書く"))
            continue
        for target in re.findall(r"BDD-\d{3,}", row[1]):
            if target not in own:
                problems.append(Problem(where, f"この資料に {target} が無い", "この資料にある BDD の番号を書く"))


def check_references(path: Path, model: Model, models: dict[Path, Model | None], problems: list[Problem], unverified: list[dict]) -> None:
    for name, (read, link) in sorted(model.references.items()):
        if not link:
            continue
        target = (path.parent / link).resolve()
        if target not in models:
            try:
                models[target] = read_model(str(target), target.read_text(encoding="utf-8"), [])
            except OSError:
                models[target] = None
        owner = models[target]
        where = f"{path}.references.{name}"
        if owner is None:
            unverified.append({"unverified": str(target), "detail": f"持ち主の資料がまだ無いので、`{name}` の読む列を照合していない"})
            continue
        if read == [PENDING]:
            problems.append(Problem(where, f"持ち主の資料があるのに「{PENDING}」のまま残っている: {target}", "同じ入口で深めて、持ち主の列に替える"))
            continue
        if name not in owner.classification:
            problems.append(Problem(where, f"持ち主の資料がこのテーブルを分類していない: {target}", "リンクを、このテーブルへ書く業務のコマンドデータモデルに直す"))
            continue
        missing = [c for c in read if c not in columns_of(owner, name)]
        if missing:
            problems.append(Problem(where, f"読む列が持ち主の列の表に無い: {missing}", "持ち主の列の表にある列名を使う。列が足りなければ持ち主の資料への変更案として返す"))


def judge(subject: Path, others: list[Path], texts: dict[Path, str]) -> tuple[list[Problem], list[dict], list[dict]]:
    """subject だけを判定し、others は重複の照合に読む。"""
    label = str(subject)
    problems: list[Problem] = []
    unverified: list[dict] = []
    models: dict[Path, Model | None] = {}
    model = read_model(label, texts[subject], problems)
    models[subject] = model
    prose = prose_lines(texts[subject].splitlines())
    if any(row["性質"] == "業務" for row in model.classification.values()) and not any(line.strip() == "| 業務知識のBDD | この資料のBDD |" for _, line in prose):
        problems.append(Problem(f"{label}.mapping", "業務の資料にBDD対応表が無い", "業務知識のBDDとの対応の表を置く"))
    check_mapping(label, prose, {"対象外", "クエリデータモデル"}, problems)
    base_events = any(line.strip() == "<!-- 保存規約: 基底イベント -->" for _, line in prose)
    check_model(label, model, problems, base_events=base_events)
    check_figures(label, subject, texts[subject].splitlines(), problems)
    for path in others:
        if path == subject:
            continue
        other = read_model(str(path), texts[path], [])
        models[path] = other
        for name in sorted(set(model.classification) & set(other.classification)):
            problems.append(Problem(f"{label}.classification.{name}", f"同じテーブルをほかの資料も分類している: {path}", "テーブルは、そこへ書く業務の資料一本だけが分類する。分け方の一覧で自分が持ち主なら相手への変更案として返し、そうでなければ参照の表に移す"))
    check_references(subject, model, models, problems, unverified)
    return problems, unverified, find_copies(model) if base_events else []


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in {"check", "check-set"}:
        print(json.dumps({"error": "usage: immutable_model.py check <保存した資料のパス> [<ほかのコマンドデータモデルのパス>...] | check-set <照合するコマンドデータモデルのパス>..."}, ensure_ascii=False))
        return 2
    paths = [Path(arg).resolve() for arg in sys.argv[2:]]
    texts: dict[Path, str] = {}
    for path in paths:
        try:
            texts[path] = path.read_text(encoding="utf-8")
        except OSError as error:
            print(json.dumps({"error": f"読めない: {path}: {error}"}, ensure_ascii=False))
            return 2
        if not texts[path].strip():
            print(json.dumps({"error": f"資料が空である: {path}"}, ensure_ascii=False))
            return 2
    if sys.argv[1] == "check":
        problems, unverified, warnings = judge(paths[0], paths[1:], texts)
        for problem in problems:
            print(problem.emit())
        for item in unverified + warnings:
            print(json.dumps(item, ensure_ascii=False))
        print(json.dumps({"status": "ng" if problems else "ok", "subject": str(paths[0]), "problems": len(problems), "unverified": len(unverified), "warnings": len(warnings)}, ensure_ascii=False))
        return 1 if problems else 0
    total = 0
    for subject in paths:
        problems, unverified, warnings = judge(subject, paths, texts)
        for problem in problems:
            print(problem.emit())
        for item in unverified:
            print(json.dumps(item, ensure_ascii=False))
        for item in warnings:
            print(json.dumps(item, ensure_ascii=False))
        total += len(problems)
    print(json.dumps({"status": "ng" if total else "ok", "documents": len(paths), "problems": total}, ensure_ascii=False))
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
